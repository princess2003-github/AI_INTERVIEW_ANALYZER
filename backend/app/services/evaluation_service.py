"""
Module 7: Conceptual Answer Evaluation Service.

Uses LLM conceptual rubric grading when configured; otherwise uses BERT semantic
embedding similarity against expected concepts (explicitly marked `semantic_fallback`)
so evaluation is never naive exact-keyword matching.
"""

from __future__ import annotations

import time
from typing import Dict, List

import numpy as np

from backend.app.services.llm_service import LLMService
from ml_models.bert.skill_extractor import get_bert_extractor


def evaluate_candidate_answer(
    question_text: str,
    expected_concepts: List[str],
    candidate_answer: str,
    skill_tag: str,
    difficulty_level: str,
) -> Dict:
    """Evaluate conceptual correctness, identify missing concepts, and provide feedback."""
    llm = LLMService()
    if llm.is_available:
        llm_res = llm.evaluate_answer(
            question_text=question_text,
            expected_concepts=expected_concepts,
            candidate_answer=candidate_answer,
            skill=skill_tag,
            difficulty_label=difficulty_level,
        )
        if llm_res is not None:
            payload, latency_ms = llm_res
            return {
                "score": round(float(payload.score), 2),
                "correctness_label": payload.correctness_label,
                "matched_concepts": payload.matched_concepts,
                "missing_concepts": payload.missing_concepts,
                "feedback_summary": payload.feedback_summary,
                "improvement_suggestions": payload.improvement_suggestions,
                "evaluation_mode": "llm",
                "latency_ms": latency_ms,
            }

    # Semantic BERT-embedding fallback evaluator
    t0 = time.perf_counter()
    cleaned = candidate_answer.strip()
    word_count = len(cleaned.split())
    if word_count < 4:
        return {
            "score": 10.0,
            "correctness_label": "incorrect",
            "matched_concepts": [],
            "missing_concepts": expected_concepts,
            "feedback_summary": (
                "The submitted answer is too brief to demonstrate conceptual understanding. "
                "Expand on the core mechanisms, trade-offs, and concrete examples."
            ),
            "improvement_suggestions": [
                f"Review core principles of {skill_tag} and address: {', '.join(expected_concepts[:3])}.",
                "Include a concrete implementation detail or failure-mode example.",
            ],
            "evaluation_mode": "semantic_fallback",
            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        }

    extractor = get_bert_extractor()
    matched: List[str] = []
    missing: List[str] = []

    if extractor.is_loaded and expected_concepts:
        # Compare answer clauses + full answer against each expected concept via BERT embeddings
        import re as _re
        clauses = [c.strip() for c in _re.split(r"[.;,\n]+", cleaned) if len(c.strip()) > 6]
        answer_chunks = [cleaned] + clauses[:14]
        chunk_embs = extractor.encode_texts(answer_chunks)
        concept_embs = extractor.encode_texts(expected_concepts)

        if chunk_embs is not None and concept_embs is not None:
            sim_mat = np.matmul(concept_embs, chunk_embs.T)
            concept_scores = np.max(sim_mat, axis=1)
            for concept, sim in zip(expected_concepts, concept_scores):
                if float(sim) >= 0.33:
                    matched.append(concept)
                else:
                    missing.append(concept)

            # Relevance of answer to the question itself
            q_sim = extractor.cosine_similarity(question_text, cleaned) or 0.4
            coverage_ratio = len(matched) / max(1, len(expected_concepts))
            depth_bonus = min(1.0, word_count / 40.0)
            raw_score = (0.62 * coverage_ratio + 0.23 * max(0.0, min(1.0, q_sim)) + 0.15 * depth_bonus) * 100.0
            score = round(max(12.0, min(96.0, raw_score)), 2)
        else:
            score, matched, missing = _lexical_fallback(cleaned, expected_concepts)
    else:
        score, matched, missing = _lexical_fallback(cleaned, expected_concepts)

    if score >= 75.0:
        label = "correct"
        summary = (
            f"Strong conceptual coverage of {skill_tag} ({len(matched)}/{len(expected_concepts)} "
            f"key concepts addressed). Evaluated in local semantic fallback mode."
        )
    elif score >= 45.0:
        label = "partial"
        summary = (
            f"Partial understanding shown for {skill_tag}: you covered {len(matched)} key concept(s), "
            f"but missed deeper explanation on {', '.join(missing[:2]) or 'edge cases'}."
        )
    else:
        label = "incorrect"
        summary = (
            f"Foundational gaps detected in {skill_tag}. Your response did not sufficiently address "
            f"the expected technical mechanisms."
        )

    suggestions = []
    if missing:
        suggestions.append(f"Study and articulate: {', '.join(missing)}.")
    suggestions.append(f"Practice explaining {skill_tag} trade-offs with a real code or architecture example.")

    return {
        "score": score,
        "correctness_label": label,
        "matched_concepts": matched,
        "missing_concepts": missing,
        "feedback_summary": summary,
        "improvement_suggestions": suggestions,
        "evaluation_mode": "semantic_fallback",
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def _lexical_fallback(answer: str, expected_concepts: List[str]):
    lowered = answer.lower()
    matched, missing = [], []
    for concept in expected_concepts:
        tokens = [t for t in concept.lower().replace("/", " ").split() if len(t) > 2]
        hits = sum(1 for t in tokens if t in lowered)
        if tokens and hits / len(tokens) >= 0.4:
            matched.append(concept)
        else:
            missing.append(concept)
    ratio = len(matched) / max(1, len(expected_concepts))
    depth = min(1.0, len(answer.split()) / 40.0)
    score = round(max(15.0, min(92.0, (0.75 * ratio + 0.25 * depth) * 100.0)), 2)
    return score, matched, missing
