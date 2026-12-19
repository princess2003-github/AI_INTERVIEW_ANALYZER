"""
Reusable, provider-agnostic LLM integration service with rate-limit retries,
strict Pydantic JSON validation, latency measurement, and explicit fallback handling.
"""

from __future__ import annotations

import json
import logging
import re
import time
from typing import Any, Dict, List, Optional, Tuple

import httpx
from pydantic import BaseModel, Field, ValidationError

from backend.app.core.config import get_settings

logger = logging.getLogger(__name__)


class LLMQuestionPayload(BaseModel):
    question_text: str = Field(..., min_length=15)
    expected_concepts: List[str] = Field(..., min_length=2)
    question_type: str = Field(default="conceptual")


class LLMEvaluationPayload(BaseModel):
    score: float = Field(..., ge=0.0, le=100.0)
    correctness_label: str = Field(default="partial")
    matched_concepts: List[str] = Field(default_factory=list)
    missing_concepts: List[str] = Field(default_factory=list)
    feedback_summary: str = Field(..., min_length=10)
    improvement_suggestions: List[str] = Field(default_factory=list)


def _extract_json_object(raw_text: str) -> Dict[str, Any]:
    """Strip markdown code fences if present and parse the first JSON object."""
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)
    else:
        brace_match = re.search(r"(\{.*\})", cleaned, re.DOTALL)
        if brace_match:
            cleaned = brace_match.group(1)
    return json.loads(cleaned)


class LLMService:
    """Unified async/sync client for Gemini, OpenAI-compatible APIs, and Ollama."""

    def __init__(self):
        self.settings = get_settings()

    @property
    def is_available(self) -> bool:
        return self.settings.is_llm_configured

    def _call_provider(self, system_prompt: str, user_prompt: str) -> Tuple[str, float]:
        """Invoke configured LLM provider with exponential backoff on 429/5xx."""
        provider = self.settings.LLM_PROVIDER.lower().strip()
        timeout = float(self.settings.LLM_TIMEOUT_SECONDS)
        max_retries = max(1, int(self.settings.LLM_MAX_RETRIES))

        last_err: Optional[Exception] = None
        start = time.perf_counter()

        for attempt in range(max_retries):
            try:
                if provider == "gemini":
                    url = (
                        f"https://generativelanguage.googleapis.com/v1beta/models/"
                        f"{self.settings.LLM_MODEL}:generateContent?key={self.settings.GEMINI_API_KEY}"
                    )
                    payload = {
                        "systemInstruction": {"parts": [{"text": system_prompt}]},
                        "contents": [{"parts": [{"text": user_prompt}]}],
                        "generationConfig": {
                            "temperature": 0.4,
                            "responseMimeType": "application/json",
                        },
                    }
                    with httpx.Client(timeout=timeout) as client:
                        resp = client.post(url, json=payload)
                        if resp.status_code in (429, 500, 502, 503, 504):
                            raise httpx.HTTPStatusError(
                                f"Transient status {resp.status_code}",
                                request=resp.request,
                                response=resp,
                            )
                        resp.raise_for_status()
                        data = resp.json()
                        text = data["candidates"][0]["content"]["parts"][0]["text"]
                        latency = round((time.perf_counter() - start) * 1000.0, 2)
                        return text, latency

                if provider == "openai":
                    base = (self.settings.LLM_BASE_URL or "https://api.openai.com/v1").rstrip("/")
                    url = f"{base}/chat/completions"
                    headers = {
                        "Authorization": f"Bearer {self.settings.OPENAI_API_KEY}",
                        "Content-Type": "application/json",
                    }
                    payload = {
                        "model": self.settings.LLM_MODEL or "gpt-4o-mini",
                        "temperature": 0.4,
                        "response_format": {"type": "json_object"},
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                    }
                    with httpx.Client(timeout=timeout) as client:
                        resp = client.post(url, headers=headers, json=payload)
                        if resp.status_code in (429, 500, 502, 503, 504):
                            raise httpx.HTTPStatusError(
                                f"Transient status {resp.status_code}",
                                request=resp.request,
                                response=resp,
                            )
                        resp.raise_for_status()
                        data = resp.json()
                        text = data["choices"][0]["message"]["content"]
                        latency = round((time.perf_counter() - start) * 1000.0, 2)
                        return text, latency

                if provider == "ollama":
                    base = (self.settings.LLM_BASE_URL or "http://localhost:11434").rstrip("/")
                    url = f"{base}/api/chat"
                    payload = {
                        "model": self.settings.LLM_MODEL or "llama3.1",
                        "stream": False,
                        "format": "json",
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                    }
                    with httpx.Client(timeout=timeout) as client:
                        resp = client.post(url, json=payload)
                        resp.raise_for_status()
                        data = resp.json()
                        text = data["message"]["content"]
                        latency = round((time.perf_counter() - start) * 1000.0, 2)
                        return text, latency

                raise RuntimeError(f"Unsupported LLM_PROVIDER: {provider}")

            except Exception as exc:
                last_err = exc
                if attempt < max_retries - 1:
                    time.sleep(min(4.0, 0.8 * (2**attempt)))

        raise RuntimeError(f"LLM API failed after {max_retries} attempt(s): {last_err}")

    def generate_question(
        self,
        domain: str,
        language: str,
        skill: str,
        difficulty_label: str,
        question_type: str,
        previous_questions: List[str],
    ) -> Optional[Tuple[LLMQuestionPayload, float]]:
        """Generate and validate a technical interview question via LLM, or return None on fallback."""
        if not self.is_available:
            return None

        system_prompt = (
            "You are a senior technical interviewer. Generate ONE clear, unambiguous, non-repetitive "
            "technical interview question in strict JSON with keys: "
            "'question_text' (string), 'expected_concepts' (array of 3 to 5 concise technical concepts "
            "expected in a strong answer), and 'question_type' ('conceptual' | 'coding' | 'scenario')."
        )
        prior_text = "\n".join(f"- {q}" for q in previous_questions[-5:]) or "None"
        user_prompt = (
            f"Domain: {domain}\n"
            f"Programming Language: {language}\n"
            f"Target Skill: {skill}\n"
            f"Difficulty Level: {difficulty_label}\n"
            f"Requested Type: {question_type}\n"
            f"Previously Asked Questions (DO NOT repeat or paraphrase):\n{prior_text}\n"
            "Return ONLY valid JSON."
        )
        try:
            raw_text, latency = self._call_provider(system_prompt, user_prompt)
            parsed = _extract_json_object(raw_text)
            validated = LLMQuestionPayload.model_validate(parsed)
            return validated, latency
        except (ValidationError, json.JSONDecodeError, Exception) as exc:
            logger.warning("LLM question generation fallback triggered: %s", exc)
            return None

    def evaluate_answer(
        self,
        question_text: str,
        expected_concepts: List[str],
        candidate_answer: str,
        skill: str,
        difficulty_label: str,
    ) -> Optional[Tuple[LLMEvaluationPayload, float]]:
        """Evaluate conceptual correctness via LLM rubric, or return None if unavailable."""
        if not self.is_available:
            return None

        system_prompt = (
            "You are an objective technical interview evaluator. Grade the candidate's answer "
            "conceptually (not by naive keyword matching). Return strict JSON with keys: "
            "'score' (float 0-100), 'correctness_label' ('correct' if >=75, 'partial' if 45-74, 'incorrect' if <45), "
            "'matched_concepts' (list of strings), 'missing_concepts' (list of strings), "
            "'feedback_summary' (concise technical critique), and 'improvement_suggestions' (list of 2-3 actionable tips)."
        )
        user_prompt = (
            f"Skill: {skill} | Difficulty: {difficulty_label}\n"
            f"Question: {question_text}\n"
            f"Expected Technical Concepts: {', '.join(expected_concepts)}\n"
            f"Candidate Answer: {candidate_answer}\n"
            "Return ONLY valid JSON."
        )
        try:
            raw_text, latency = self._call_provider(system_prompt, user_prompt)
            parsed = _extract_json_object(raw_text)
            validated = LLMEvaluationPayload.model_validate(parsed)
            return validated, latency
        except (ValidationError, json.JSONDecodeError, Exception) as exc:
            logger.warning("LLM answer evaluation fallback triggered: %s", exc)
            return None

