"""
Benchmark answer evaluation consistency (strong vs. partial vs. weak responses)
and API/ML component latency for the final-year research report.
"""

from __future__ import annotations

import json
import statistics
import time

from backend.app.core.config import PROJECT_ROOT
from backend.app.services.evaluation_service import evaluate_candidate_answer

OUTPUT_PATH = PROJECT_ROOT / "trained_models" / "system_benchmarks.json"


def run_benchmarks():
    question = (
        "Explain the difference between a list and a tuple in Python, including mutability, "
        "memory overhead, and when you would choose one over the other."
    )
    concepts = [
        "mutability vs immutability",
        "hashability for dictionary keys",
        "memory efficiency",
        "use cases",
    ]

    strong_ans = (
        "Lists in Python are mutable dynamic arrays that support append and pop, whereas tuples "
        "are immutable fixed-size sequences. Tuples consume slightly less memory than lists and, "
        "when containing hashable items, are hashable so they can serve as dictionary keys or set "
        "elements. Choose lists for homogeneous collections that change and tuples for fixed records."
    )
    partial_ans = "A list can be modified after creation while a tuple cannot be changed."
    weak_ans = "They are both data types in Python."

    strong_scores, partial_scores, weak_scores = [], [], []
    latencies = []

    # Measure cold-start model load + first evaluation, then steady-state latencies
    t_cold = time.perf_counter()
    evaluate_candidate_answer(question, concepts, strong_ans, "Python", "basic")
    cold_start_ms = round((time.perf_counter() - t_cold) * 1000.0, 2)

    for _ in range(3):
        t0 = time.perf_counter()
        s_res = evaluate_candidate_answer(question, concepts, strong_ans, "Python", "basic")
        latencies.append((time.perf_counter() - t0) * 1000.0)
        strong_scores.append(s_res["score"])

        p_res = evaluate_candidate_answer(question, concepts, partial_ans, "Python", "basic")
        partial_scores.append(p_res["score"])

        w_res = evaluate_candidate_answer(question, concepts, weak_ans, "Python", "basic")
        weak_scores.append(w_res["score"])

    report = {
        "evaluation_mode": "semantic_fallback (all-MiniLM-L6-v2)",
        "consistency_check": {
            "strong_answer_scores": strong_scores,
            "strong_std_dev": round(statistics.pstdev(strong_scores), 4),
            "partial_answer_scores": partial_scores,
            "weak_answer_scores": weak_scores,
            "monotonic_ordering_preserved": (
                min(strong_scores) > max(partial_scores) > max(weak_scores)
            ),
        },
        "latency_ms": {
            "cold_start_first_eval_ms": cold_start_ms,
            "steady_state_mean_eval_ms": round(statistics.mean(latencies), 2),
            "steady_state_max_eval_ms": round(max(latencies), 2),
        },
    }
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    run_benchmarks()
