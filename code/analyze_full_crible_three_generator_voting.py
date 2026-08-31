#!/usr/bin/env python3
from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.metrics import accuracy_score, cohen_kappa_score, confusion_matrix, f1_score, precision_recall_fscore_support


ROOT = Path(__file__).resolve().parents[1]
OUT_JSON = ROOT / "alta/metadata/full_crible_three_generator_voting.json"
OUT_MD = ROOT / "alta/metadata/full_crible_three_generator_voting.md"
OUT_ROWS = ROOT / "alta/metadata/full_crible_three_generator_voting_rows.csv"
FILES = {
    "Qwen": ROOT / "alta/generations/generator_qwen__condition_crible.json",
    "GPT": ROOT / "alta/generations/generator_gpt__condition_crible.json",
    "Gemini": ROOT / "alta/generations/generator_gemini__condition_crible.json",
}
LABELS = ["PC", "II", "NUI"]
ALL_LABELS = LABELS + ["NONE"]
PRIORITY = ["NUI", "PC", "II", "NONE"]
BOOTSTRAPS = 5_000
SEED = 42


def normalize(value):
    text = str(value or "").strip().lower()
    if "premise" in text:
        return "PC"
    if "insufficient" in text:
        return "II"
    if "non-unique" in text or "non-identical" in text:
        return "NUI"
    if "none" in text:
        return "NONE"
    raise ValueError(f"Unknown label: {value!r}")


def item_key(row):
    return str(row.get("sample_id")), str(row.get("qa_index", 0)), str(row.get("original_index"))


def metrics(gold, pred):
    precision, recall, class_f1, support = precision_recall_fscore_support(gold, pred, labels=LABELS, zero_division=0)
    return {
        "accuracy": float(accuracy_score(gold, pred)),
        "macro_f1": float(f1_score(gold, pred, labels=LABELS, average="macro", zero_division=0)),
        "balanced_accuracy": float(np.mean(recall)),
        "per_class": {label: {"precision": float(precision[i]), "recall": float(recall[i]), "f1": float(class_f1[i]), "support": int(support[i])} for i, label in enumerate(LABELS)},
        "prediction_distribution": dict(Counter(str(x) for x in pred)),
        "confusion_matrix": confusion_matrix(gold, pred, labels=ALL_LABELS)[:3].tolist(),
    }


def percentile(values):
    return [float(x) for x in np.percentile(values, [2.5, 97.5])]


def main():
    loaded = {name: {item_key(row): row for row in json.loads(path.read_text(encoding="utf-8"))} for name, path in FILES.items()}
    keys = sorted(loaded["Qwen"])
    if len(keys) != 238 or any(set(rows) != set(keys) for rows in loaded.values()):
        raise ValueError("Expected identical 238-item key sets")
    gold = np.asarray([normalize(loaded["Qwen"][key]["gold_category"]) for key in keys])
    preds = {name: np.asarray([normalize(rows[key]["failure_type_label"]) for key in keys]) for name, rows in loaded.items()}
    for name, rows in loaded.items():
        if [normalize(rows[key]["gold_category"]) for key in keys] != list(gold):
            raise ValueError(f"Gold mismatch for {name}")

    majority, priority_vote, has_majority = [], [], []
    for index in range(len(keys)):
        votes = [preds[name][index] for name in FILES]
        counts = Counter(votes)
        top_label, top_count = counts.most_common(1)[0]
        majority.append(top_label if top_count >= 2 else "NONE")
        has_majority.append(top_count >= 2)
        priority_vote.append(top_label if top_count >= 2 else next(label for label in PRIORITY if label in counts))
    majority = np.asarray(majority)
    priority_vote = np.asarray(priority_vote)
    has_majority = np.asarray(has_majority)
    oracle_correct = np.logical_or.reduce([preds[name] == gold for name in FILES])
    oracle_pred = np.where(oracle_correct, gold, "NONE")

    systems = {**preds, "Majority_abstain": majority, "Majority_priority_tiebreak": priority_vote, "Oracle_abstain": oracle_pred}
    result = {
        "n_items": 238,
        "n_clusters": len({key[0] for key in keys}),
        "models": {"Qwen": "Qwen/Qwen3.5-9B", "GPT": "gpt-5.4-mini", "Gemini": "gemini-3-flash-preview (thinkingLevel=minimal)"},
        "vote_definition": "At least two identical predictions form a strict majority. All-different ties either abstain as NONE or use the frozen NUI>PC>II>NONE diagnostic priority as a sensitivity tiebreak.",
        "systems": {name: metrics(gold, pred) for name, pred in systems.items()},
        "strict_majority": {
            "covered_items": int(np.sum(has_majority)),
            "ties_all_different": int(np.sum(~has_majority)),
            "coverage": float(np.mean(has_majority)),
            "accuracy_on_covered": float(np.mean(majority[has_majority] == gold[has_majority])),
        },
        "pairwise_agreement": {},
        "paired_cluster_bootstrap": {},
    }
    for left, right in [("Qwen", "GPT"), ("Qwen", "Gemini"), ("GPT", "Gemini")]:
        result["pairwise_agreement"][f"{left}__{right}"] = {
            "exact_agreement": float(np.mean(preds[left] == preds[right])),
            "cohen_kappa": float(cohen_kappa_score(preds[left], preds[right], labels=ALL_LABELS)),
        }

    clusters = sorted({key[0] for key in keys})
    cluster_indices = {cluster: np.asarray([i for i, key in enumerate(keys) if key[0] == cluster]) for cluster in clusters}
    rng = np.random.default_rng(SEED)
    draws = rng.integers(0, len(clusters), size=(BOOTSTRAPS, len(clusters)))
    samples = [np.concatenate([cluster_indices[clusters[int(i)]] for i in draw]) for draw in draws]
    for control in ["Qwen", "GPT", "Gemini"]:
        comparison = {}
        for metric in ["accuracy", "macro_f1", "balanced_accuracy"]:
            observed = result["systems"]["Majority_priority_tiebreak"][metric] - result["systems"][control][metric]
            values = [metrics(gold[idx], priority_vote[idx])[metric] - metrics(gold[idx], preds[control][idx])[metric] for idx in samples]
            comparison[metric] = {"delta": observed, "ci95": percentile(values)}
        result["paired_cluster_bootstrap"][f"Majority_priority_tiebreak_minus_{control}"] = comparison

    with OUT_ROWS.open("w", encoding="utf-8", newline="") as handle:
        fields = ["sample_id", "qa_index", "original_index", "gold", "qwen", "gpt", "gemini", "strict_majority", "priority_tiebreak_vote", "has_strict_majority", "oracle_correct"]
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for i, key in enumerate(keys):
            writer.writerow({"sample_id": key[0], "qa_index": key[1], "original_index": key[2], "gold": gold[i], "qwen": preds["Qwen"][i], "gpt": preds["GPT"][i], "gemini": preds["Gemini"][i], "strict_majority": majority[i], "priority_tiebreak_vote": priority_vote[i], "has_strict_majority": bool(has_majority[i]), "oracle_correct": bool(oracle_correct[i])})
    OUT_JSON.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    lines = ["# Full CRIBLE Three-Generator Voting", "", "All results use the same 238 items in 47 passage clusters. Gemini uses the clean minimal-thinking run. `Oracle` is descriptive headroom, not a deployable method.", "", "## Main Results", "", "| System | Accuracy | Macro-F1 | Balanced Acc. |", "|---|---:|---:|---:|"]
    for name in ["Qwen", "GPT", "Gemini", "Majority_abstain", "Majority_priority_tiebreak", "Oracle_abstain"]:
        m = result["systems"][name]
        lines.append(f"| {name.replace('_', ' ')} | {m['accuracy']:.3f} | {m['macro_f1']:.3f} | {m['balanced_accuracy']:.3f} |")
    strict = result["strict_majority"]
    lines += ["", "## Vote Coverage", "", f"A strict two-of-three majority exists for **{strict['covered_items']}/238 ({strict['coverage']:.1%})** items and is correct on **{strict['accuracy_on_covered']:.1%}** of covered items. The remaining **{strict['ties_all_different']}** items are all-different ties.", "", "## Pairwise Prediction Agreement", "", "| Pair | Exact agreement | Cohen's kappa |", "|---|---:|---:|"]
    for pair, values in result["pairwise_agreement"].items():
        lines.append(f"| {pair.replace('__', ' vs ')} | {values['exact_agreement']:.3f} | {values['cohen_kappa']:.3f} |")
    lines += ["", "## Paired Cluster-Bootstrap Voting Deltas", "", "Deltas are priority-tiebreak majority vote minus the individual generator. CIs use 5,000 paired resamples of 47 passage clusters (seed 42).", "", "| Comparison | Delta Accuracy (95% CI) | Delta Macro-F1 (95% CI) | Delta Balanced Acc. (95% CI) |", "|---|---:|---:|---:|"]
    for comparison, values in result["paired_cluster_bootstrap"].items():
        cells=[]
        for metric in ["accuracy", "macro_f1", "balanced_accuracy"]:
            v=values[metric]; cells.append(f"{v['delta']:+.3f} [{v['ci95'][0]:+.3f}, {v['ci95'][1]:+.3f}]")
        lines.append(f"| {comparison.replace('_', ' ')} | " + " | ".join(cells) + " |")
    lines += ["", "## Interpretation", "", "The strict-majority result is the cleanest voting statistic. The priority tiebreak is a sensitivity analysis because the priority was designed for diagnosis, not ensemble arbitration. Oracle performance only measures whether generator diversity leaves recoverable headroom."]
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
