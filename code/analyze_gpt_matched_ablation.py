#!/usr/bin/env python3
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from sklearn.metrics import accuracy_score, f1_score, precision_recall_fscore_support


ROOT = Path(__file__).resolve().parents[1]
OUT_JSON = ROOT / "data" / "gpt_matched_ablation_summary.json"
OUT_MD = ROOT / "GPT_MATCHED_ABLATION_SUMMARY.md"
FILES = {
    "Full CRIBLE": ROOT / "res" / "ans3-gpt-v2-final-keyed.json",
    "- Explicit Status": ROOT / "res" / "ablation_gpt_minus_explicit_status.json",
    "- Alternative Enumeration": ROOT / "res" / "ablation_gpt_minus_alternative_enumeration.json",
    "- Gricean Cues": ROOT / "res" / "ablation_gpt_minus_gricean_cues.json",
}
LABELS = ["PC", "II", "NUI"]
VALID_RAW_LABELS = [
    "Premise Conflict",
    "Insufficient Information",
    "Non-unique Intention",
    "None of the Above",
]
LABEL_PATTERN = re.compile(
    r"(?im)^\s*Label:\s*(" + "|".join(re.escape(x) for x in VALID_RAW_LABELS) + r")\s*[.。]?\s*$"
)
BOOTSTRAPS = 5_000
SEED = 20260821


def key(row: dict) -> tuple[str, str]:
    return str(row["sample_id"]), str(row["qa_index"])


def normalize(value: object) -> str:
    text = str(value or "").strip().lower()
    if "premise" in text and "conflict" in text:
        return "PC"
    if "insufficient" in text:
        return "II"
    if "non-unique" in text or "non-identical" in text:
        return "NUI"
    if text in {"none", "none of the above", "no problem"}:
        return "No Problem"
    return "Other"


def load_rows(name: str, path: Path) -> dict[tuple[str, str], dict]:
    rows = json.loads(path.read_text(encoding="utf-8"))
    if len(rows) != 238:
        raise ValueError(f"{name}: expected 238 rows, found {len(rows)}")
    indexed = {key(row): dict(row) for row in rows}
    if len(indexed) != 238:
        raise ValueError(f"{name}: duplicate item keys")
    for row in indexed.values():
        if normalize(row.get("failure_type_label")) == "Other":
            matches = LABEL_PATTERN.findall(row.get("raw_output") or "")
            if matches:
                row["failure_type_label"] = matches[-1]
                row["analysis_recovery"] = "explicit_valid_label_in_raw_output"
            else:
                row["analysis_recovery"] = "unrecovered_invalid_prediction"
        else:
            row["analysis_recovery"] = "not_needed"
    return indexed


def metric_values(rows: list[dict]) -> dict:
    gold = [normalize(row["gold_category"]) for row in rows]
    pred = [normalize(row.get("failure_type_label")) for row in rows]
    precision, recall, class_f1, support = precision_recall_fscore_support(
        gold, pred, labels=LABELS, zero_division=0
    )
    return {
        "accuracy": float(accuracy_score(gold, pred)),
        "balanced_accuracy": float(np.mean(recall)),
        "macro_f1": float(np.mean(class_f1)),
        "per_class": {
            label: {
                "precision": float(precision[i]),
                "recall": float(recall[i]),
                "f1": float(class_f1[i]),
                "support": int(support[i]),
            }
            for i, label in enumerate(LABELS)
        },
    }


def flatten_metric(metrics: dict, field: str) -> float:
    if field in {"accuracy", "balanced_accuracy", "macro_f1"}:
        return metrics[field]
    return metrics["per_class"][field.removesuffix("_f1")]["f1"]


def percentile(values: list[float]) -> list[float]:
    return [float(x) for x in np.percentile(values, [2.5, 97.5])]


def analyze(indexed: dict[str, dict[tuple[str, str], dict]], selected_keys: list[tuple[str, str]]) -> dict:
    cluster_to_keys: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for item_key in selected_keys:
        cluster_to_keys[str(indexed["Full CRIBLE"][item_key]["original_index"])].append(item_key)
    clusters = sorted(cluster_to_keys)
    if len(clusters) != 47:
        raise ValueError(f"Expected 47 source-passage clusters, found {len(clusters)}")

    point = {
        name: metric_values([rows[item_key] for item_key in selected_keys])
        for name, rows in indexed.items()
    }
    fields = ["accuracy", "balanced_accuracy", "macro_f1", "PC_f1", "II_f1", "NUI_f1"]
    condition_draws = {name: {field: [] for field in fields} for name in indexed}
    rng = np.random.default_rng(SEED)
    for _ in range(BOOTSTRAPS):
        sampled = rng.choice(clusters, size=len(clusters), replace=True)
        draw_keys = [item_key for cluster in sampled for item_key in cluster_to_keys[cluster]]
        for name, rows in indexed.items():
            metrics = metric_values([rows[item_key] for item_key in draw_keys])
            for field in fields:
                condition_draws[name][field].append(flatten_metric(metrics, field))

    conditions = {}
    for name, metrics in point.items():
        conditions[name] = {
            **metrics,
            "ci95": {
                field: percentile(condition_draws[name][field])
                for field in ["accuracy", "balanced_accuracy", "macro_f1"]
            },
        }
    deltas = {}
    for name in indexed:
        if name == "Full CRIBLE":
            continue
        deltas[name + " minus Full CRIBLE"] = {
            field: {
                "difference": flatten_metric(point[name], field) - flatten_metric(point["Full CRIBLE"], field),
                "ci95": percentile([
                    a - b
                    for a, b in zip(condition_draws[name][field], condition_draws["Full CRIBLE"][field])
                ]),
            }
            for field in fields
        }
    return {
        "n_items": len(selected_keys),
        "n_source_clusters": len(clusters),
        "conditions": conditions,
        "paired_deltas": deltas,
    }


def fmt(value: float) -> str:
    return f"{value:.3f}"


def est(value: float, ci: list[float]) -> str:
    return f"{fmt(value)} [{fmt(ci[0])}, {fmt(ci[1])}]"


def write_markdown(result: dict) -> None:
    primary = result["primary_penalized"]
    lines = [
        "# GPT Matched Component Ablation", "",
        "Diagnosis-only matched ablation on 238 items from 47 source-passage clusters. Full CRIBLE is the frozen GPT control. Each ablation retains the six-section schema and changes only its prespecified reasoning scaffold. Intervals are 95% percentile intervals from 5,000 paired passage-cluster bootstrap replicates (seed 20260821).", "",
        "For format handling, an invalid parse is recovered only when the raw output contains an explicit valid `Label:` line. Outputs truncated before a formal label remain invalid and count as errors in the primary analysis.", "",
        "## Primary Results", "",
        "| Condition | Acc. | Bal. Acc. | Macro-F1 | PC F1 | II F1 | NUI F1 | Delta Macro-F1 vs Full (95% CI) |", "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name, metrics in primary["conditions"].items():
        delta = "-"
        if name != "Full CRIBLE":
            item = primary["paired_deltas"][name + " minus Full CRIBLE"]["macro_f1"]
            delta = est(item["difference"], item["ci95"])
        lines.append(
            f"| {name} | {fmt(metrics['accuracy'])} | {fmt(metrics['balanced_accuracy'])} | {fmt(metrics['macro_f1'])} | "
            f"{fmt(metrics['per_class']['PC']['f1'])} | {fmt(metrics['per_class']['II']['f1'])} | {fmt(metrics['per_class']['NUI']['f1'])} | {delta} |"
        )
    lines += ["", "## Paired Component Deltas", "",
              "All differences are ablation minus Full CRIBLE.", "",
              "| Ablation | Accuracy delta | Balanced-accuracy delta | Macro-F1 delta | PC F1 delta | II F1 delta | NUI F1 delta |", "|---|---:|---:|---:|---:|---:|---:|"]
    for name, values in primary["paired_deltas"].items():
        lines.append("| " + name.replace(" minus Full CRIBLE", "") + " | " + " | ".join(
            est(values[field]["difference"], values[field]["ci95"])
            for field in ["accuracy", "balanced_accuracy", "macro_f1", "PC_f1", "II_f1", "NUI_f1"]
        ) + " |")
    lines += ["", "## Format Audit", "", "| Condition | Parsed directly | Explicit-label recovery | Unrecovered truncation |", "|---|---:|---:|---:|"]
    for name, audit in result["format_audit"].items():
        lines.append(
            f"| {name} | {audit.get('not_needed', 0)} | "
            f"{audit.get('explicit_valid_label_in_raw_output', 0)} | "
            f"{audit.get('unrecovered_invalid_prediction', 0)} |"
        )
    sensitivity = result["complete_case_sensitivity"]
    lines += ["", "## Complete-Case Sensitivity", "",
              f"This sensitivity analysis uses the {sensitivity['n_items']} items with a valid or explicitly recoverable label in all four conditions; all 47 clusters remain represented.", "",
              "| Condition | Acc. | Bal. Acc. | Macro-F1 | Delta Macro-F1 vs Full (95% CI) |", "|---|---:|---:|---:|---:|"]
    for name, metrics in sensitivity["conditions"].items():
        delta = "-"
        if name != "Full CRIBLE":
            item = sensitivity["paired_deltas"][name + " minus Full CRIBLE"]["macro_f1"]
            delta = est(item["difference"], item["ci95"])
        lines.append(f"| {name} | {fmt(metrics['accuracy'])} | {fmt(metrics['balanced_accuracy'])} | {fmt(metrics['macro_f1'])} | {delta} |")
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    indexed = {name: load_rows(name, path) for name, path in FILES.items()}
    all_keys = sorted(indexed["Full CRIBLE"])
    if any(set(rows) != set(all_keys) for rows in indexed.values()):
        raise ValueError("Condition item sets are not identical")
    for item_key in all_keys:
        gold = {normalize(rows[item_key]["gold_category"]) for rows in indexed.values()}
        if len(gold) != 1:
            raise ValueError(f"Gold mismatch: {item_key}")
    complete_keys = [
        item_key for item_key in all_keys
        if all(rows[item_key]["analysis_recovery"] != "unrecovered_invalid_prediction" for rows in indexed.values())
    ]
    result = {
        "method": "paired source-passage cluster bootstrap; no model rerun",
        "n_bootstrap": BOOTSTRAPS,
        "seed": SEED,
        "delta_direction": "ablation minus Full CRIBLE",
        "files": {name: str(path) for name, path in FILES.items()},
        "format_audit": {
            name: dict(Counter(row["analysis_recovery"] for row in rows.values()))
            for name, rows in indexed.items()
        },
        "primary_penalized": analyze(indexed, all_keys),
        "complete_case_sensitivity": analyze(indexed, complete_keys),
    }
    OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    write_markdown(result)
    print(f"Wrote {OUT_JSON}\nWrote {OUT_MD}")


if __name__ == "__main__":
    main()
