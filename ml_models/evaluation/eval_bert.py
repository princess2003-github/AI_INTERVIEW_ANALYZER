"""
Evaluate Module 3 BERT semantic skill extractor vs. Keyword/Regex baseline
on the annotated benchmark (`datasets/eval_skill_extraction.json`).

Computes micro and macro Precision, Recall, F1-score, and average latency per document.
Saves reproducible benchmark metrics to `trained_models/bert_eval_metrics.json`.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Dict, List, Set

from backend.app.core.config import PROJECT_ROOT
from backend.app.utils.taxonomy import extract_skills_keyword_baseline
from ml_models.bert.skill_extractor import BertSkillExtractor

EVAL_DATASET_PATH = PROJECT_ROOT / "datasets" / "eval_skill_extraction.json"
OUTPUT_METRICS_PATH = PROJECT_ROOT / "trained_models" / "bert_eval_metrics.json"


def _compute_prf(pred_sets: List[Set[str]], gold_sets: List[Set[str]]) -> Dict[str, float]:
    tp = 0
    fp = 0
    fn = 0
    macro_p, macro_r, macro_f1 = [], [], []

    for pred, gold in zip(pred_sets, gold_sets):
        c_tp = len(pred & gold)
        c_fp = len(pred - gold)
        c_fn = len(gold - pred)
        tp += c_tp
        fp += c_fp
        fn += c_fn

        p = c_tp / (c_tp + c_fp) if (c_tp + c_fp) > 0 else 0.0
        r = c_tp / (c_tp + c_fn) if (c_tp + c_fn) > 0 else 0.0
        f1 = (2 * p * r) / (p + r) if (p + r) > 0 else 0.0
        macro_p.append(p)
        macro_r.append(r)
        macro_f1.append(f1)

    micro_p = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    micro_r = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    micro_f1 = (2 * micro_p * micro_r) / (micro_p + micro_r) if (micro_p + micro_r) > 0 else 0.0

    return {
        "micro_precision": round(micro_p, 4),
        "micro_recall": round(micro_r, 4),
        "micro_f1": round(micro_f1, 4),
        "macro_precision": round(sum(macro_p) / len(macro_p), 4),
        "macro_recall": round(sum(macro_r) / len(macro_r), 4),
        "macro_f1": round(sum(macro_f1) / len(macro_f1), 4),
        "tp": tp,
        "fp": fp,
        "fn": fn,
    }


def run_bert_evaluation() -> Dict:
    with open(EVAL_DATASET_PATH, "r", encoding="utf-8") as f:
        samples = json.load(f)

    gold_sets = [set(s["expected_skills"]) for s in samples]

    # 1. Evaluate Keyword Baseline
    t0 = time.perf_counter()
    baseline_preds = [
        {item["canonical_skill"] for item in extract_skills_keyword_baseline(s["text"])}
        for s in samples
    ]
    baseline_ms = round(((time.perf_counter() - t0) * 1000.0) / len(samples), 2)
    baseline_metrics = _compute_prf(baseline_preds, gold_sets)
    baseline_metrics["avg_latency_ms"] = baseline_ms

    # 2. Evaluate BERT Semantic Extractor
    extractor = BertSkillExtractor()
    # Warm-up load before timing per-document inference
    loaded = extractor.is_loaded
    t1 = time.perf_counter()
    bert_preds = [
        {item["canonical_skill"] for item in extractor.extract(s["text"])}
        for s in samples
    ]
    bert_ms = round(((time.perf_counter() - t1) * 1000.0) / len(samples), 2)
    bert_metrics = _compute_prf(bert_preds, gold_sets)
    bert_metrics["avg_latency_ms"] = bert_ms

    results = {
        "dataset": "datasets/eval_skill_extraction.json",
        "num_samples": len(samples),
        "bert_model": extractor.model_name,
        "bert_loaded": loaded,
        "similarity_threshold": extractor.similarity_threshold,
        "keyword_baseline": baseline_metrics,
        "bert_semantic": bert_metrics,
        "f1_gain": round(bert_metrics["micro_f1"] - baseline_metrics["micro_f1"], 4),
    }

    OUTPUT_METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_METRICS_PATH, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    return results


if __name__ == "__main__":
    report = run_bert_evaluation()
    print(json.dumps(report, indent=2))

