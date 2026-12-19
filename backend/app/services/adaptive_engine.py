"""
Module 6: Documented Adaptive Difficulty Engine & Question Selection Controller.

Difficulty Levels:
    1 -> "basic"
    2 -> "intermediate"
    3 -> "advanced"

Algorithm:
    - Mastery M_t in [0.0, 1.0] updates via exponential moving average:
        M_{t+1} = clip(0.6 * M_t + 0.4 * (score / 100.0), 0.0, 1.0)
    - Difficulty step rules:
        * Correct (score >= 75) OR 2 consecutive partial-high (score >= 68):
            D_{t+1} = min(3, D_t + 1)
        * Partial (45 <= score < 75):
            Hold current difficulty D_{t+1} = D_t
        * Incorrect (score < 45):
            D_{t+1} = max(1, D_t - 1)
    - Anti-repetition:
        Checks new question candidates against previously asked questions in the session
        using BERT cosine similarity (< 0.80 threshold) with Jaccard token fallback.
"""

from __future__ import annotations

import time
from typing import Dict, List, Tuple

from backend.app.services.llm_service import LLMService
from backend.app.services.question_bank import CURATED_QUESTIONS
from ml_models.bert.skill_extractor import get_bert_extractor

DIFFICULTY_INT_TO_LABEL = {1: "basic", 2: "intermediate", 3: "advanced"}
EXPERIENCE_TO_INIT = {
    "beginner": (1, 0.25),
    "intermediate": (2, 0.50),
    "advanced": (3, 0.75),
}
QUESTION_TYPES = ["conceptual", "coding", "scenario"]


def initial_difficulty_and_mastery(experience_level: str) -> Tuple[int, float]:
    return EXPERIENCE_TO_INIT.get(experience_level.lower(), (2, 0.50))


def compute_next_state(
    current_difficulty: int,
    current_mastery: float,
    latest_score: float,
    recent_scores: List[float],
) -> Tuple[int, float, str]:
    """Compute updated mastery, next difficulty tier (1..3), and correctness label."""
    new_mastery = round(
        max(0.0, min(1.0, 0.6 * current_mastery + 0.4 * (latest_score / 100.0))), 4
    )

    if latest_score >= 75.0:
        correctness = "correct"
        next_diff = min(3, current_difficulty + 1)
    elif latest_score >= 45.0:
        correctness = "partial"
        if len(recent_scores) >= 2 and recent_scores[-1] >= 68.0 and recent_scores[-2] >= 68.0:
            next_diff = min(3, current_difficulty + 1)
        else:
            next_diff = current_difficulty
    else:
        correctness = "incorrect"
        next_diff = max(1, current_difficulty - 1)

    return next_diff, new_mastery, correctness


def _is_too_similar(candidate_text: str, previous_questions: List[str]) -> bool:
    if not previous_questions:
        return False
    extractor = get_bert_extractor()
    for prev in previous_questions:
        sim = extractor.cosine_similarity(candidate_text, prev)
        if sim is not None:
            if sim >= 0.80:
                return True
        else:
            a_tokens = set(candidate_text.lower().split())
            b_tokens = set(prev.lower().split())
            if a_tokens and b_tokens:
                jaccard = len(a_tokens & b_tokens) / len(a_tokens | b_tokens)
                if jaccard >= 0.65:
                    return True
    return False


def select_or_generate_question(
    domain: str,
    programming_language: str,
    target_skills: List[str],
    difficulty_int: int,
    sequence_order: int,
    previous_questions: List[str],
) -> Dict:
    """
    Select target skill + question type for `sequence_order`, generate via LLM if configured
    (with anti-repetition check), or pick a non-duplicate question from the curated bank.
    """
    difficulty_label = DIFFICULTY_INT_TO_LABEL.get(difficulty_int, "intermediate")
    skills_pool = target_skills or [programming_language, domain]
    skill = skills_pool[(sequence_order - 1) % len(skills_pool)]
    q_type = QUESTION_TYPES[(sequence_order - 1) % len(QUESTION_TYPES)]

    llm = LLMService()
    if llm.is_available:
        for _ in range(2):
            gen = llm.generate_question(
                domain=domain,
                language=programming_language,
                skill=skill,
                difficulty_label=difficulty_label,
                question_type=q_type,
                previous_questions=previous_questions,
            )
            if gen is not None:
                payload, latency_ms = gen
                if not _is_too_similar(payload.question_text, previous_questions):
                    return {
                        "skill_tag": skill,
                        "difficulty_level": difficulty_label,
                        "question_type": payload.question_type,
                        "question_text": payload.question_text,
                        "expected_concepts": payload.expected_concepts,
                        "generation_mode": "llm",
                        "latency_ms": latency_ms,
                    }

    # Curated bank fallback (prioritize skill + difficulty + non-duplicate)
    t0 = time.perf_counter()
    scored_candidates = []
    for item in CURATED_QUESTIONS:
        if _is_too_similar(item["question_text"], previous_questions):
            continue
        match_score = 0
        if item["skill"].lower() == skill.lower():
            match_score += 5
        if item["skill"].lower() == programming_language.lower():
            match_score += 3
        if item["domain"].lower() == domain.lower():
            match_score += 2
        if item["difficulty_level"] == difficulty_label:
            match_score += 3
        if item["question_type"] == q_type:
            match_score += 1
        scored_candidates.append((match_score, item))

    scored_candidates.sort(key=lambda x: x[0], reverse=True)
    if scored_candidates:
        chosen = scored_candidates[0][1]
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return {
            "skill_tag": chosen["skill"] if scored_candidates[0][0] >= 5 else skill,
            "difficulty_level": difficulty_label,
            "question_type": chosen["question_type"],
            "question_text": chosen["question_text"],
            "expected_concepts": chosen["expected_concepts"],
            "generation_mode": "fallback_bank",
            "latency_ms": latency_ms,
        }

    # Ultimate dynamic synthesis if all curated bank entries were exhausted in a long session
    latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        "skill_tag": skill,
        "difficulty_level": difficulty_label,
        "question_type": q_type,
        "question_text": (
            f"[{difficulty_label.title()} {q_type.title()}] Explain a core architectural trade-off, "
            f"common failure mode, and testing strategy when applying {skill} with {programming_language} "
            f"in a {domain} production system (Prompt #{sequence_order})."
        ),
        "expected_concepts": [
            f"{skill} core fundamentals",
            "architectural trade-offs",
            "failure mode handling",
            "verification and testing",
        ],
        "generation_mode": "fallback_bank",
        "latency_ms": latency_ms,
    }

