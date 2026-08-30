#!/usr/bin/env python3
import json
import warnings
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    precision_recall_fscore_support,
)


ROOT = Path(__file__).resolve().parents[1]
REPORT_PATH = ROOT / "CRIBLE_v2_experiment_summary.md"
DETAIL_PATH = ROOT / "data" / "crible_experiment_summary.json"
BOOTSTRAPS = 5000
SEED = 20260821

warnings.filterwarnings(
    "ignore",
    message="y_pred contains classes not in y_true",
    category=UserWarning,
)

LABELS = ["PC", "II", "NUI"]
PRED_LABELS = ["PC", "II", "NUI", "No Problem"]

CLASSIFICATION_FILES = {
    "Qwen": {
        "Baseline": "res/ans1-qwen.json",
        "BDI": "res/ans2-qwen.json",
        "CRIBLE v2": "res/test.json",
    },
    "GPT": {
        "Baseline": "res/ans1-gpt.json",
        "BDI": "res/ans2-gpt.json",
        "CRIBLE v2": "res/ans3-gpt-v2-final.json",
    },
}

JUDGE_FILES = {
    "Qwen": {
        "Qwen": {
            "Baseline": "res/judge1-qwen-qwen.json",
            "BDI": "res/judge2-qwen-qwen.json",
            "CRIBLE v2": "res/judge3-crible-qwen-gold.json",
        },
        "GPT-5.4": {
            "Baseline": "res/judge1-gpt-qwen.json",
            "BDI": "res/judge2-gpt-qwen.json",
            "CRIBLE v2": "res/judge3-crible-gpt-gold.json",
        },
        "Gemma": {
            "Baseline": "res/judge1-gemma-qwen.json",
            "BDI": "res/judge2-gemma-qwen.json",
            "CRIBLE v2": "res/judge3-crible-gemma-local-gold.json",
        },
    },
    "GPT": {
        "Qwen": {
            "Baseline": "res/judge1-qwen-gpt.json",
            "BDI": "res/judge2-qwen-gpt.json",
            "CRIBLE v2": "res/judge3-crible-qwen-gpt-local-gold.json",
        },
        "GPT-5.4": {
            "Baseline": "res/judge1-gpt-gpt.json",
            "BDI": "res/judge2-gpt-gpt.json",
            "CRIBLE v2": "res/judge3-crible-gpt-gpt-gold.json",
        },
        "Gemma": {
            "Baseline": "res/judge1-gemma-gpt.json",
            "BDI": "res/judge2-gemma-gpt.json",
            "CRIBLE v2": "res/judge3-crible-gemma-gpt-local-gold.json",
        },
    },
}


def load_json(relative_path):
    with (ROOT / relative_path).open(encoding="utf-8") as handle:
        return json.load(handle)


def normalize_label(value):
    text = str(value or "").strip().lower().replace("_", " ")
    if "premise" in text and ("conflict" in text or "inconsisten" in text):
        return "PC"
    if "insufficient" in text:
        return "II"
    if "non-unique" in text or "non-unique" in text or "non-identical" in text:
        return "NUI"
    if text in {"none", "none of the above", "no problem", ""}:
        return "No Problem"
    return "Other"


def item_key(item):
    return json.dumps(
        [item.get("context"), item.get("question"), item.get("myuserspeech")],
        ensure_ascii=False,
        separators=(",", ":"),
    )


def percentile_ci(values):
    low, high = np.percentile(np.asarray(values, dtype=float), [2.5, 97.5])
    return [float(low), float(high)]


def cluster_bootstrap(items, statistic, rng):
    groups = defaultdict(list)
    for item in items:
        groups[str(item["original_index"])].append(item)
    cluster_ids = sorted(groups)
    values = []
    for _ in range(BOOTSTRAPS):
        sampled = rng.choice(cluster_ids, size=len(cluster_ids), replace=True)
        replicate = [item for cluster in sampled for item in groups[cluster]]
        values.append(statistic(replicate))
    return percentile_ci(values)


def classification_values(items):
    gold = [normalize_label(item.get("gold_category")) for item in items]
    pred = [normalize_label(item.get("failure_type_label")) for item in items]
    return gold, pred


def classification_metrics(items):
    gold, pred = classification_values(items)
    precision, recall, f1, support = precision_recall_fscore_support(
        gold, pred, labels=LABELS, zero_division=0
    )
    matrix = confusion_matrix(gold, pred, labels=PRED_LABELS)
    return {
        "n": len(items),
        "clusters": len({item["original_index"] for item in items}),
        "accuracy": float(accuracy_score(gold, pred)),
        "balanced_accuracy": float(balanced_accuracy_score(gold, pred)),
        "macro_f1": float(f1_score(gold, pred, labels=LABELS, average="macro", zero_division=0)),
        "weighted_f1": float(
            f1_score(gold, pred, labels=LABELS, average="weighted", zero_division=0)
        ),
        "per_class": {
            label: {
                "precision": float(precision[index]),
                "recall": float(recall[index]),
                "f1": float(f1[index]),
                "support": int(support[index]),
            }
            for index, label in enumerate(LABELS)
        },
        "confusion_matrix": matrix.tolist(),
    }


def add_classification_cis(items, metrics, rng):
    metric_functions = {
        "accuracy": lambda sample: accuracy_score(*classification_values(sample)),
        "balanced_accuracy": lambda sample: balanced_accuracy_score(*classification_values(sample)),
        "macro_f1": lambda sample: f1_score(
            *classification_values(sample), labels=LABELS, average="macro", zero_division=0
        ),
        "weighted_f1": lambda sample: f1_score(
            *classification_values(sample), labels=LABELS, average="weighted", zero_division=0
        ),
    }
    metrics["ci95"] = {
        name: cluster_bootstrap(items, function, rng)
        for name, function in metric_functions.items()
    }
    for label in LABELS:
        metrics["per_class"][label]["f1_ci95"] = cluster_bootstrap(
            items,
            lambda sample, target=label: f1_score(
                *classification_values(sample), labels=[target], average="macro", zero_division=0
            ),
            rng,
        )


def paired_classification_items(control, crible):
    control_by_key = {item_key(item): item for item in control}
    crible_by_key = {item_key(item): item for item in crible}
    common = sorted(set(control_by_key) & set(crible_by_key))
    if len(common) != 238:
        raise ValueError(f"Expected 238 paired classification items, found {len(common)}")
    pairs = []
    for key in common:
        control_item = control_by_key[key]
        crible_item = crible_by_key[key]
        if normalize_label(control_item.get("gold_category")) != normalize_label(crible_item.get("gold_category")):
            raise ValueError(f"Gold-label mismatch for paired item: {key}")
        pairs.append({
            "original_index": crible_item["original_index"],
            "control": control_item,
            "crible": crible_item,
        })
    return pairs


def classification_metric(items, field):
    gold, pred = classification_values(items)
    if field == "macro_f1":
        return float(f1_score(gold, pred, labels=LABELS, average="macro", zero_division=0))
    if field == "balanced_accuracy":
        return float(balanced_accuracy_score(gold, pred))
    raise KeyError(field)


def paired_classification_delta_ci(pairs, field, rng):
    return cluster_bootstrap(
        pairs,
        lambda sample: classification_metric([pair["crible"] for pair in sample], field)
        - classification_metric([pair["control"] for pair in sample], field),
        rng,
    )


def response_metrics(items):
    valid = [item for item in items if item.get("final_response_eval_valid") is True]
    evaluations = [item["final_response_evaluation"] for item in valid]
    appropriateness = np.array(
        [evaluation["final_response_appropriateness"] for evaluation in evaluations], dtype=float
    )
    no_premature = np.array(
        [not evaluation["premature_commitment"] for evaluation in evaluations], dtype=float
    )
    return {
        "n": len(valid),
        "appropriateness": float(appropriateness.mean()),
        "full_score_rate": float((appropriateness == 2).mean()),
        "no_premature_rate": float(no_premature.mean()),
        "by_gold": {
            label: {
                "n": len(group),
                "appropriateness": float(
                    np.mean(
                        [item["final_response_evaluation"]["final_response_appropriateness"] for item in group]
                    )
                ),
            }
            for label, group in group_by_gold(valid).items()
        },
    }


def group_by_gold(items):
    groups = defaultdict(list)
    for item in items:
        groups[normalize_label(item.get("gold_category"))].append(item)
    return groups


def response_value(item, field):
    evaluation = item["final_response_evaluation"]
    if field == "appropriateness":
        return float(evaluation["final_response_appropriateness"])
    if field == "no_premature_rate":
        return float(not evaluation["premature_commitment"])
    raise KeyError(field)


def paired_response_items(control, crible):
    control_by_key = {item_key(item): item for item in control if item.get("final_response_eval_valid") is True}
    crible_by_key = {item_key(item): item for item in crible if item.get("final_response_eval_valid") is True}
    common = sorted(set(control_by_key) & set(crible_by_key))
    if len(common) != 238:
        raise ValueError(f"Expected 238 paired response items, found {len(common)}")
    return [
        {
            "original_index": crible_by_key[key]["original_index"],
            "control": control_by_key[key],
            "crible": crible_by_key[key],
        }
        for key in common
    ]


def response_ci(items, field, rng):
    return cluster_bootstrap(
        [item for item in items if item.get("final_response_eval_valid") is True],
        lambda sample: float(np.mean([response_value(item, field) for item in sample])),
        rng,
    )


def paired_delta_ci(pairs, field, rng):
    return cluster_bootstrap(
        pairs,
        lambda sample: float(
            np.mean(
                [
                    response_value(pair["crible"], field)
                    - response_value(pair["control"], field)
                    for pair in sample
                ]
            )
        ),
        rng,
    )


def fmt(value):
    return f"{value:.3f}"


def fmt_ci(value, ci):
    return f"{value:.3f} [{ci[0]:.3f}, {ci[1]:.3f}]"


def matrix_markdown(matrix):
    lines = ["| Gold \\ Pred | PC | II | NUI | No Problem |", "|---|---:|---:|---:|---:|"]
    for label, row in zip(PRED_LABELS, matrix):
        lines.append(f"| {label} | " + " | ".join(str(value) for value in row) + " |")
    return lines


def build_report(classification, responses):
    lines = [
        "# CRIBLE v2 Experiment Summary",
        "",
        "Generated from the frozen result files in `res/`. All confidence intervals are 95% percentile intervals from 5,000 passage-cluster bootstrap replicates over 47 `original_index` clusters (seed 20260821). Classification and response contrasts are paired by item and bootstrapped over the same passage clusters.",
        "",
        "## 核心结论",
        "",
        "- Qwen 生成组的 CRIBLE v2 分类 accuracy 为 0.647，macro-F1 为 0.657；GPT 生成组分别为 0.685 和 0.686。两组的主要分类瓶颈都是 NUI（F1 约 0.55）。",
        "- 相比 Baseline，CRIBLE v2 在六个 generator×judge 单元中的响应适切性提升均有完全高于 0 的 95% cluster-bootstrap CI。",
        "- 相比 BDI，Qwen 生成组在三个 judge 下的适切性提升 CI 均完全高于 0。GPT 生成组的点估计均为正，但 Qwen 与 GPT-5.4 judge 的 CI 跨 0；只有 Gemma judge 的提升较小但 CI 高于 0。",
        "- 因此，最稳妥的论文表述是：v2 对 Baseline 有稳定优势；对 BDI 的优势在 Qwen 生成组稳定，在 GPT 生成组较小且依赖 judge。",
        "- 这些结果属于 reviewer-driven revision 后在复用 238 条材料上的描述性比较，不应表述为 untouched confirmatory test。",
        "",
        "## Classification",
        "",
    ]
    for generator, conditions in classification.items():
        lines.extend(
            [
                f"### {generator} generator",
                "",
                "| Condition | Accuracy (95% CI) | Balanced accuracy (95% CI) | Macro-F1 (95% CI) | Weighted-F1 (95% CI) |",
                "|---|---:|---:|---:|---:|",
            ]
        )
        for condition, result in conditions.items():
            lines.append(
                f"| {condition} | {fmt_ci(result['accuracy'], result['ci95']['accuracy'])} | "
                f"{fmt_ci(result['balanced_accuracy'], result['ci95']['balanced_accuracy'])} | "
                f"{fmt_ci(result['macro_f1'], result['ci95']['macro_f1'])} | "
                f"{fmt_ci(result['weighted_f1'], result['ci95']['weighted_f1'])} |"
            )
        lines.extend(
            [
                "",
                "| Paired classification contrast | Macro-F1 delta (95% CI) | Balanced accuracy delta (95% CI) |",
                "|---|---:|---:|",
            ]
        )
        for control in ["Baseline", "BDI"]:
            delta = conditions["CRIBLE v2"]["paired_delta"][control]
            lines.append(
                f"| CRIBLE v2 - {control} | "
                f"{fmt_ci(delta['macro_f1'], delta['macro_f1_ci95'])} | "
                f"{fmt_ci(delta['balanced_accuracy'], delta['balanced_accuracy_ci95'])} |"
            )
        lines.extend(["", "Per-class CRIBLE v2 performance:", "", "| Class | Precision | Recall | F1 (95% CI) | Support |", "|---|---:|---:|---:|---:|"])
        crible = conditions["CRIBLE v2"]
        for label in LABELS:
            result = crible["per_class"][label]
            lines.append(
                f"| {label} | {fmt(result['precision'])} | {fmt(result['recall'])} | "
                f"{fmt_ci(result['f1'], result['f1_ci95'])} | {result['support']} |"
            )
        for condition, result in conditions.items():
            lines.extend(["", f"{condition} confusion matrix:", ""])
            lines.extend(matrix_markdown(result["confusion_matrix"]))
        lines.append("")

    lines.extend(["## Gold-Aware Response Evaluation", ""])
    for generator, judges in responses.items():
        lines.extend([f"### {generator} generator", ""])
        for judge, conditions in judges.items():
            lines.extend(
                [
                    f"#### {judge} judge",
                    "",
                    "| Condition | Appropriateness | Full-score rate | No-premature rate |",
                    "|---|---:|---:|---:|",
                ]
            )
            for condition in ["Baseline", "BDI", "CRIBLE v2"]:
                result = conditions[condition]
                if condition == "CRIBLE v2":
                    app = fmt_ci(result["appropriateness"], result["ci95"]["appropriateness"])
                    no_pre = fmt_ci(result["no_premature_rate"], result["ci95"]["no_premature_rate"])
                else:
                    app = fmt(result["appropriateness"])
                    no_pre = fmt(result["no_premature_rate"])
                lines.append(
                    f"| {condition} | {app} | {fmt(result['full_score_rate'])} | {no_pre} |"
                )
            lines.extend(
                [
                    "",
                    "| Paired contrast | Appropriateness delta (95% CI) | No-premature delta (95% CI) |",
                    "|---|---:|---:|",
                ]
            )
            for control in ["Baseline", "BDI"]:
                delta = conditions["CRIBLE v2"]["paired_delta"][control]
                lines.append(
                    f"| CRIBLE v2 - {control} | {fmt_ci(delta['appropriateness'], delta['appropriateness_ci95'])} | "
                    f"{fmt_ci(delta['no_premature_rate'], delta['no_premature_rate_ci95'])} |"
                )
            lines.extend(["", "CRIBLE v2 appropriateness by gold class:", "", "| PC | II | NUI |", "|---:|---:|---:|", f"| {fmt(conditions['CRIBLE v2']['by_gold']['PC']['appropriateness'])} | {fmt(conditions['CRIBLE v2']['by_gold']['II']['appropriateness'])} | {fmt(conditions['CRIBLE v2']['by_gold']['NUI']['appropriateness'])} |", ""])

    lines.extend(
        [
            "## Interpretation Notes",
            "",
            "- CRIBLE v2 should be described as a post-revision descriptive comparison on the reused 238-item material, not as an untouched confirmatory test.",
            "- The cluster bootstrap treats the 47 source passages as the independent sampling units; item-level intervals would be anti-conservative because multiple QA items share a passage.",
            "- `No Problem` is retained as a prediction column in confusion matrices. Because the evaluation set has no `No Problem` gold rows, macro-F1 averages PC, II, and NUI only.",
            "- NUI remains the principal boundary case: its classification F1 and response appropriateness should be reported separately rather than hidden by overall averages.",
            "- Judge scores are not independent human annotations. Agreement across Qwen, GPT-5.4, and Gemma is robustness evidence, not a substitute for the planned blind human evaluation.",
            "",
        ]
    )
    return "\n".join(lines)


def main():
    rng = np.random.default_rng(SEED)
    classification = {}
    for generator, files in CLASSIFICATION_FILES.items():
        classification[generator] = {}
        loaded = {condition: load_json(path) for condition, path in files.items()}
        for condition, items in loaded.items():
            metrics = classification_metrics(items)
            add_classification_cis(items, metrics, rng)
            classification[generator][condition] = metrics
        crible_metrics = classification[generator]["CRIBLE v2"]
        crible_metrics["paired_delta"] = {}
        for control in ["Baseline", "BDI"]:
            pairs = paired_classification_items(loaded[control], loaded["CRIBLE v2"])
            crible_metrics["paired_delta"][control] = {}
            for field in ["macro_f1", "balanced_accuracy"]:
                delta = crible_metrics[field] - classification[generator][control][field]
                crible_metrics["paired_delta"][control][field] = delta
                crible_metrics["paired_delta"][control][f"{field}_ci95"] = (
                    paired_classification_delta_ci(pairs, field, rng)
                )

    responses = {}
    for generator, judges in JUDGE_FILES.items():
        responses[generator] = {}
        for judge, files in judges.items():
            loaded = {condition: load_json(path) for condition, path in files.items()}
            conditions = {condition: response_metrics(items) for condition, items in loaded.items()}
            crible_items = loaded["CRIBLE v2"]
            conditions["CRIBLE v2"]["ci95"] = {
                "appropriateness": response_ci(crible_items, "appropriateness", rng),
                "no_premature_rate": response_ci(crible_items, "no_premature_rate", rng),
            }
            conditions["CRIBLE v2"]["paired_delta"] = {}
            for control in ["Baseline", "BDI"]:
                pairs = paired_response_items(loaded[control], crible_items)
                app_delta = conditions["CRIBLE v2"]["appropriateness"] - conditions[control]["appropriateness"]
                no_pre_delta = conditions["CRIBLE v2"]["no_premature_rate"] - conditions[control]["no_premature_rate"]
                conditions["CRIBLE v2"]["paired_delta"][control] = {
                    "appropriateness": app_delta,
                    "appropriateness_ci95": paired_delta_ci(pairs, "appropriateness", rng),
                    "no_premature_rate": no_pre_delta,
                    "no_premature_rate_ci95": paired_delta_ci(pairs, "no_premature_rate", rng),
                }
            responses[generator][judge] = conditions

    details = {
        "bootstrap": {"replicates": BOOTSTRAPS, "seed": SEED, "cluster": "original_index"},
        "classification": classification,
        "response_evaluation": responses,
    }
    DETAIL_PATH.parent.mkdir(parents=True, exist_ok=True)
    DETAIL_PATH.write_text(json.dumps(details, ensure_ascii=False, indent=2), encoding="utf-8")
    REPORT_PATH.write_text(build_report(classification, responses), encoding="utf-8")
    print(f"Wrote {REPORT_PATH}")
    print(f"Wrote {DETAIL_PATH}")


if __name__ == "__main__":
    main()
