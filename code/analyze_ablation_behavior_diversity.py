#!/usr/bin/env python3
from __future__ import annotations

import csv
import json
from itertools import combinations
from pathlib import Path

import numpy as np
from sklearn.metrics import accuracy_score, f1_score


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "ablation" / "metadata"
CONDITIONS = ["full", "minus_explicit_status", "minus_alternative_enumeration", "minus_gricean_cues"]
DISPLAY = {
    "full": "Full CRIBLE",
    "minus_explicit_status": "- Explicit Status",
    "minus_alternative_enumeration": "- Alternative Enumeration",
    "minus_gricean_cues": "- Gricean Cues",
}
LABELS = ["PC", "II", "NUI"]
PRED_LABELS = LABELS + ["NONE", "OTHER"]


def paths(generator: str) -> dict[str, Path]:
    return {
        "full": ROOT / "alta" / "generations" / f"generator_{generator}__condition_crible.json",
        "minus_explicit_status": ROOT / "ablation" / "results" / f"generator_{generator}__condition_minus_explicit_status.json",
        "minus_alternative_enumeration": ROOT / "ablation" / "results" / f"generator_{generator}__condition_minus_alternative_enumeration.json",
        "minus_gricean_cues": ROOT / "ablation" / "results" / f"generator_{generator}__condition_minus_gricean_cues.json",
    }


def normalize(value) -> str:
    text = str(value or "").strip().lower()
    if "premise" in text:
        return "PC"
    if "insufficient" in text:
        return "II"
    if "non-unique" in text or "non-identical" in text:
        return "NUI"
    if "none" in text:
        return "NONE"
    return "OTHER"


def key(row) -> tuple:
    return str(row.get("sample_id")), str(row.get("qa_index", 0)), str(row.get("original_index"))


def load_generator(generator: str):
    indexed = {}
    for condition, path in paths(generator).items():
        rows = json.loads(path.read_text(encoding="utf-8"))
        if len(rows) != 238:
            raise ValueError(f"{path}: expected 238 rows, found {len(rows)}")
        mapping = {key(row): row for row in rows}
        if len(mapping) != 238:
            raise ValueError(f"{path}: duplicate item keys")
        indexed[condition] = mapping
    keys = sorted(indexed["full"])
    if any(set(indexed[condition]) != set(keys) for condition in CONDITIONS):
        raise ValueError(f"{generator}: condition item-key sets differ")
    gold = np.asarray([normalize(indexed["full"][item]["gold_category"]) for item in keys])
    if any(label not in LABELS for label in gold):
        raise ValueError(f"{generator}: unexpected gold label")
    for condition in CONDITIONS:
        current = [normalize(indexed[condition][item]["gold_category"]) for item in keys]
        if current != list(gold):
            raise ValueError(f"{generator}/{condition}: gold labels differ")
    predictions = {
        condition: np.asarray([normalize(indexed[condition][item].get("failure_type_label")) for item in keys])
        for condition in CONDITIONS
    }
    return keys, gold, predictions


def correlation(a: np.ndarray, b: np.ndarray) -> float | None:
    if np.std(a) == 0 or np.std(b) == 0:
        return None
    return float(np.corrcoef(a, b)[0, 1])


def transition(gold, source, target):
    overall = [[int(np.sum((source == row) & (target == col))) for col in PRED_LABELS] for row in PRED_LABELS]
    by_gold = {
        label: [[int(np.sum((gold == label) & (source == row) & (target == col))) for col in PRED_LABELS] for row in PRED_LABELS]
        for label in LABELS
    }
    return {"labels": PRED_LABELS, "overall": overall, "by_gold": by_gold}


def main() -> None:
    result = {
        "analysis": "post-hoc ablation-condition behavioral diversity and oracle headroom",
        "oracle_definition": "An item is covered when at least one of Full or the three ablations predicts its gold label. The optimistic oracle predicts gold for covered items and NONE for uncovered items; it is not a deployable method.",
        "generators": {},
    }
    correlation_rows, overlap_rows, oracle_rows, transition_rows = [], [], [], []
    for generator in ["qwen", "gpt"]:
        keys, gold, predictions = load_generator(generator)
        correct = {condition: (predictions[condition] == gold) for condition in CONDITIONS}
        generator_result = {"n_items": len(keys), "correctness_correlations": {}, "full_vs_ablation_overlap": {}, "oracle": {}, "transitions": {}}

        for left, right in combinations(CONDITIONS, 2):
            phi = correlation(correct[left].astype(int), correct[right].astype(int))
            name = f"{left}__vs__{right}"
            generator_result["correctness_correlations"][name] = phi
            correlation_rows.append({"generator": generator, "condition_a": left, "condition_b": right, "phi_pearson_correctness": phi})

        for condition in CONDITIONS[1:]:
            full_correct, ablation_correct = correct["full"], correct[condition]
            counts = {
                "both_correct": int(np.sum(full_correct & ablation_correct)),
                "full_only_correct": int(np.sum(full_correct & ~ablation_correct)),
                "ablation_only_correct": int(np.sum(~full_correct & ablation_correct)),
                "both_wrong": int(np.sum(~full_correct & ~ablation_correct)),
            }
            generator_result["full_vs_ablation_overlap"][condition] = counts
            overlap_rows.append({"generator": generator, "ablation": condition, **counts})

            matrices = transition(gold, predictions["full"], predictions[condition])
            generator_result["transitions"][condition] = matrices
            for stratum, matrix in [("all", matrices["overall"]), *matrices["by_gold"].items()]:
                for i, source_label in enumerate(PRED_LABELS):
                    for j, target_label in enumerate(PRED_LABELS):
                        transition_rows.append({"generator": generator, "ablation": condition, "gold_stratum": stratum, "full_prediction": source_label, "ablation_prediction": target_label, "count": matrix[i][j]})

        covered = np.logical_or.reduce([correct[condition] for condition in CONDITIONS])
        oracle_prediction = np.where(covered, gold, "NONE")
        oracle = {
            "full_accuracy": float(accuracy_score(gold, predictions["full"])),
            "full_macro_f1": float(f1_score(gold, predictions["full"], labels=LABELS, average="macro", zero_division=0)),
            "oracle_coverage_accuracy": float(np.mean(covered)),
            "oracle_abstention_macro_f1": float(f1_score(gold, oracle_prediction, labels=LABELS, average="macro", zero_division=0)),
            "covered_items": int(np.sum(covered)),
            "uncovered_items": int(np.sum(~covered)),
            "incremental_items_over_full": int(np.sum(covered) - np.sum(correct["full"])),
            "coverage_by_gold": {label: float(np.mean(covered[gold == label])) for label in LABELS},
        }
        generator_result["oracle"] = oracle
        oracle_rows.append({"generator": generator, **{k: v for k, v in oracle.items() if k != "coverage_by_gold"}, **{f"oracle_coverage_{label.lower()}": value for label, value in oracle["coverage_by_gold"].items()}})
        result["generators"][generator] = generator_result

    def write_csv(name, rows):
        with (OUT / name).open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)

    write_csv("ablation_correctness_correlations.csv", correlation_rows)
    write_csv("ablation_correctness_overlap.csv", overlap_rows)
    write_csv("ablation_oracle_headroom.csv", oracle_rows)
    write_csv("ablation_prediction_transitions.csv", transition_rows)
    (OUT / "ablation_behavior_diversity_analysis.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    lines = ["# ALTA Matched-Ablation Behavioral Diversity", "", "This is a post-hoc alignment and headroom analysis over saved predictions. It does not rerun models, tune prompts, or constitute a deployable oracle method.", "", "## Correctness Correlation", "", "Phi is Pearson correlation over binary item-level correctness.", "", "| Generator | Condition A | Condition B | Phi |", "|---|---|---|---:|"]
    for row in correlation_rows:
        value = "NA" if row["phi_pearson_correctness"] is None else f'{row["phi_pearson_correctness"]:.3f}'
        lines.append(f'| {row["generator"].upper()} | {DISPLAY[row["condition_a"]]} | {DISPLAY[row["condition_b"]]} | {value} |')
    lines += ["", "## Full-versus-Ablation Correctness Overlap", "", "| Generator | Ablation | Both correct | Full only | Ablation only | Both wrong |", "|---|---|---:|---:|---:|---:|"]
    for row in overlap_rows:
        lines.append(f'| {row["generator"].upper()} | {DISPLAY[row["ablation"]]} | {row["both_correct"]} | {row["full_only_correct"]} | {row["ablation_only_correct"]} | {row["both_wrong"]} |')
    lines += ["", "## Oracle Headroom", "", "The oracle marks an item correct if any of the four configurations predicts gold. For optimistic Macro-F1, uncovered items abstain as `NONE`. This quantifies complementary headroom only.", "", "| Generator | Full Acc. | Full Macro-F1 | Oracle coverage/Acc. | Oracle abstention Macro-F1 | Added covered items |", "|---|---:|---:|---:|---:|---:|"]
    for row in oracle_rows:
        lines.append(f'| {row["generator"].upper()} | {row["full_accuracy"]:.3f} | {row["full_macro_f1"]:.3f} | {row["oracle_coverage_accuracy"]:.3f} | {row["oracle_abstention_macro_f1"]:.3f} | {row["incremental_items_over_full"]} |')
    lines += ["", "## Prediction Transitions", "", "Rows are Full predictions and columns are ablation predictions. `OTHER` contains malformed or unrecognized outputs. Gold-stratified versions are in `ablation_prediction_transitions.csv` and the JSON companion."]
    for generator in ["qwen", "gpt"]:
        for condition in CONDITIONS[1:]:
            matrix = result["generators"][generator]["transitions"][condition]["overall"]
            lines += ["", f"### {generator.upper()}: Full to {DISPLAY[condition]}", "", "| Full \\ Ablation | " + " | ".join(PRED_LABELS) + " |", "|---|" + "---:|" * len(PRED_LABELS)]
            for index, label in enumerate(PRED_LABELS):
                lines.append(f"| {label} | " + " | ".join(str(value) for value in matrix[index]) + " |")
    lines += ["", "## Interpretation Guardrail", "", "Low overlap or substantial oracle headroom indicates complementary condition behavior, not that a practical selector can recover those gains. High positive correctness correlation indicates shared successes and failures. A confidence interval is not calculated for this descriptive oracle analysis, and no component is treated as independently causal."]
    (OUT / "ablation_behavior_diversity_analysis.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
