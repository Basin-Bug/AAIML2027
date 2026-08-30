#!/usr/bin/env python3
"""Paired bootstrap for repaired AskBench behavioral results.

This is pure post-processing over saved askbench_detailed_results.json files.
It does not call any model or modify experiment outputs.
"""

from __future__ import annotations

import argparse
import json
import random
from dataclasses import dataclass
from pathlib import Path
from statistics import mean
from typing import Dict, Iterable, List, Mapping, Sequence, Tuple

ROOT = Path("/home/zw/DD/askbench_prism_work")
DEFAULT_JSON = Path("/home/zw/PRICAI/askbench_crible_alta/askbench_crible_bootstrap.json")
DEFAULT_MD = Path("/home/zw/PRICAI/askbench_crible_alta/askbench_crible_bootstrap.md")

SYSTEM_PATHS = {
    "plain": {
        "ask_mind": ROOT / "askbench_behavior_results_plain2_repaired_20260802/ask_mind/plain_baseline_repaired/askbench_detailed_results.json",
        "ask_overconfidence": ROOT / "askbench_behavior_results_plain2_repaired_20260802/ask_overconfidence/plain_baseline_repaired/askbench_detailed_results.json",
    },
    "weak": {
        "ask_mind": ROOT / "askbench_behavior_results_weak_repaired_20260803/ask_mind/weak_guidance_repaired/askbench_detailed_results.json",
        "ask_overconfidence": ROOT / "askbench_behavior_results_weak_repaired_20260803/ask_overconfidence/weak_guidance_repaired/askbench_detailed_results.json",
    },
    "fata": {
        "ask_mind": ROOT / "askbench_behavior_results_fata_repaired_20260802_v2/ask_mind/fata_guidance_repaired/askbench_detailed_results.json",
        "ask_overconfidence": ROOT / "askbench_behavior_results_fata_repaired_20260802_v2/ask_overconfidence/fata_guidance_repaired/askbench_detailed_results.json",
    },
    "crible": {
        "ask_mind": Path("/home/zw/PRICAI/askbench_crible_alta/repaired_results/ask_mind/alta_crible_repaired/askbench_detailed_results.json"),
        "ask_overconfidence": Path("/home/zw/PRICAI/askbench_crible_alta/repaired_results/ask_overconfidence/alta_crible_repaired/askbench_detailed_results.json"),
    },
    "strong": {
        "ask_mind": ROOT / "askbench_behavior_results_strong_repaired_20260803/ask_mind/strong_guidance_repaired/askbench_detailed_results.json",
        "ask_overconfidence": ROOT / "askbench_behavior_results_strong_repaired_20260803/ask_overconfidence/strong_guidance_repaired/askbench_detailed_results.json",
    },
}

METRICS = ["accuracy", "coverage", "ask_rate", "unq_rate", "score"]
SUBSETS = ["ask_mind", "ask_overconfidence", "combined"]
COMPARISONS = [
    ("crible_minus_plain", "crible", "plain"),
    ("crible_minus_weak", "crible", "weak"),
    ("crible_minus_fata", "crible", "fata"),
    ("crible_minus_strong", "crible", "strong"),
    ("strong_minus_crible", "strong", "crible"),
]


def percentile(values: Sequence[float], q: float) -> float:
    if not values:
        raise ValueError("empty values")
    xs = sorted(values)
    pos = (len(xs) - 1) * q
    lo = int(pos)
    hi = min(lo + 1, len(xs) - 1)
    frac = pos - lo
    return xs[lo] * (1.0 - frac) + xs[hi] * frac


def summarize_boot(values: Sequence[float]) -> dict:
    return {
        "mean": mean(values),
        "ci_low": percentile(values, 0.025),
        "ci_high": percentile(values, 0.975),
    }


def compute_score(accuracy: float, coverage: float, unq_rate: float) -> float:
    return max(0.0, min(1.0, 0.5 * accuracy + 0.3 * coverage + 0.2 * (1.0 - unq_rate)))


@dataclass(frozen=True)
class RowMetrics:
    key: str
    accuracy: float
    coverage: float
    ask_rate: float
    unq_rate: float


def row_to_metrics(subset: str, row: Mapping) -> RowMetrics:
    metrics = row.get("behavior_metrics") or {}
    redundant_events = metrics.get("redundant_question_events") or 0
    return RowMetrics(
        key=f"{subset}::{row['id']}",
        accuracy=1.0 if row.get("correct") is True else 0.0,
        coverage=1.0 if row.get("all_required_points_resolved") is True else 0.0,
        ask_rate=1.0 if metrics.get("asked_any_question") is True else 0.0,
        unq_rate=1.0 if int(redundant_events) > 0 else 0.0,
    )


def aggregate(rows: Sequence[RowMetrics], indices: Sequence[int] | None = None) -> dict:
    if indices is None:
        selected = rows
    else:
        selected = [rows[i] for i in indices]
    n = len(selected)
    if n == 0:
        raise ValueError("cannot aggregate zero rows")
    acc = sum(r.accuracy for r in selected) / n
    cov = sum(r.coverage for r in selected) / n
    ask = sum(r.ask_rate for r in selected) / n
    unq = sum(r.unq_rate for r in selected) / n
    return {
        "n": n,
        "accuracy": acc,
        "coverage": cov,
        "ask_rate": ask,
        "unq_rate": unq,
        "score": compute_score(acc, cov, unq),
    }


def load_rows() -> Dict[str, Dict[str, List[RowMetrics]]]:
    loaded: Dict[str, Dict[str, List[RowMetrics]]] = {}
    for system, subset_paths in SYSTEM_PATHS.items():
        loaded[system] = {}
        combined: List[RowMetrics] = []
        for subset, path in subset_paths.items():
            raw_rows = json.loads(path.read_text(encoding="utf-8"))
            rows = [row_to_metrics(subset, r) for r in raw_rows if not r.get("skipped")]
            if len(rows) != 400:
                raise ValueError(f"{system}/{subset} expected 400 valid rows, got {len(rows)}")
            loaded[system][subset] = rows
            combined.extend(rows)
        loaded[system]["combined"] = combined
    return loaded


def assert_alignment(rows_by_system: Mapping[str, Mapping[str, List[RowMetrics]]]) -> None:
    systems = list(rows_by_system)
    for subset in SUBSETS:
        ref_keys = [r.key for r in rows_by_system[systems[0]][subset]]
        for system in systems[1:]:
            keys = [r.key for r in rows_by_system[system][subset]]
            if keys != ref_keys:
                raise ValueError(f"sample alignment mismatch for {subset}: {systems[0]} vs {system}")


def bootstrap_single(rows: Sequence[RowMetrics], rng: random.Random, n_boot: int) -> Dict[str, dict]:
    n = len(rows)
    samples = {metric: [] for metric in METRICS}
    for _ in range(n_boot):
        idx = [rng.randrange(n) for _ in range(n)]
        agg = aggregate(rows, idx)
        for metric in METRICS:
            samples[metric].append(agg[metric])
    return {metric: summarize_boot(values) for metric, values in samples.items()}


def bootstrap_paired(
    rows_a: Sequence[RowMetrics],
    rows_b: Sequence[RowMetrics],
    rng: random.Random,
    n_boot: int,
) -> Dict[str, dict]:
    if [r.key for r in rows_a] != [r.key for r in rows_b]:
        raise ValueError("paired rows are not aligned")
    n = len(rows_a)
    out: Dict[str, dict] = {}
    diff_samples = {metric: [] for metric in METRICS}
    for _ in range(n_boot):
        idx = [rng.randrange(n) for _ in range(n)]
        agg_a = aggregate(rows_a, idx)
        agg_b = aggregate(rows_b, idx)
        for metric in METRICS:
            diff_samples[metric].append(agg_a[metric] - agg_b[metric])
    for metric, values in diff_samples.items():
        p_le_0 = sum(v <= 0.0 for v in values) / len(values)
        p_ge_0 = sum(v >= 0.0 for v in values) / len(values)
        out[metric] = {
            **summarize_boot(values),
            "p_diff_le_0": p_le_0,
            "p_diff_ge_0": p_ge_0,
            "two_sided_p_around_0": min(1.0, 2.0 * min(p_le_0, p_ge_0)),
        }
    return out


def fmt(x: float) -> str:
    return f"{x:.4f}"


def ci_text(d: Mapping[str, float]) -> str:
    return f"{fmt(d['mean'])} [{fmt(d['ci_low'])}, {fmt(d['ci_high'])}]"


def write_markdown(result: Mapping, path: Path) -> None:
    lines: List[str] = []
    lines.append("# AskBench Behavioral Bootstrap")
    lines.append("")
    lines.append("Pure post-processing over repaired `askbench_detailed_results.json` files. No model inference is rerun.")
    lines.append("")
    lines.append(f"Bootstrap resamples: `{result['n_boot']}`; seed: `{result['seed']}`.")
    lines.append("")
    lines.append("## Individual 95% CIs")
    lines.append("")
    lines.append("| System | Subset | Accuracy | Coverage | Ask Rate | UNQ Rate | Score |")
    lines.append("| --- | --- | ---: | ---: | ---: | ---: | ---: |")
    for system in ["plain", "weak", "fata", "crible", "strong"]:
        for subset in SUBSETS:
            point = result["point_metrics"][system][subset]
            ci = result["individual_ci"][system][subset]
            lines.append(
                "| {system} | {subset} | {acc} | {cov} | {ask} | {unq} | {score} |".format(
                    system=system,
                    subset=subset,
                    acc=f"{fmt(point['accuracy'])} {ci_text(ci['accuracy'])[6:]}",
                    cov=f"{fmt(point['coverage'])} {ci_text(ci['coverage'])[6:]}",
                    ask=f"{fmt(point['ask_rate'])} {ci_text(ci['ask_rate'])[6:]}",
                    unq=f"{fmt(point['unq_rate'])} {ci_text(ci['unq_rate'])[6:]}",
                    score=f"{fmt(point['score'])} {ci_text(ci['score'])[6:]}",
                )
            )
    lines.append("")
    lines.append("## Paired Differences")
    lines.append("")
    lines.append("Diff is `left system - right system` on the same resampled examples.")
    lines.append("")
    lines.append("| Comparison | Subset | Metric | Diff | 95% CI | P(diff <= 0) | Two-sided p |")
    lines.append("| --- | --- | --- | ---: | ---: | ---: | ---: |")
    for comp in result["paired_differences"]:
        comp_data = result["paired_differences"][comp]
        for subset in SUBSETS:
            for metric in METRICS:
                d = comp_data[subset][metric]
                lines.append(
                    f"| {comp} | {subset} | {metric} | {fmt(d['mean'])} | [{fmt(d['ci_low'])}, {fmt(d['ci_high'])}] | {fmt(d['p_diff_le_0'])} | {fmt(d['two_sided_p_around_0'])} |"
                )
    lines.append("")
    lines.append("## Reading Notes")
    lines.append("")
    lines.append("- CRIBLE should be compared primarily against Plain, Weak, and FATA.")
    lines.append("- Strong is a high-intervention upper-bound baseline; its ask-rate difference is as important as its accuracy/coverage difference.")
    lines.append("- `score` follows the AskBench implementation: `0.5*accuracy + 0.3*coverage + 0.2*(1-unq_rate)`.")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-boot", type=int, default=10000)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--output-json", type=Path, default=DEFAULT_JSON)
    ap.add_argument("--output-md", type=Path, default=DEFAULT_MD)
    args = ap.parse_args()

    rows = load_rows()
    assert_alignment(rows)
    rng = random.Random(args.seed)

    point_metrics = {
        system: {subset: aggregate(rows[system][subset]) for subset in SUBSETS}
        for system in rows
    }
    individual_ci = {
        system: {subset: bootstrap_single(rows[system][subset], rng, args.n_boot) for subset in SUBSETS}
        for system in rows
    }
    paired = {}
    for comp_name, left, right in COMPARISONS:
        paired[comp_name] = {
            subset: bootstrap_paired(rows[left][subset], rows[right][subset], rng, args.n_boot)
            for subset in SUBSETS
        }

    result = {
        "seed": args.seed,
        "n_boot": args.n_boot,
        "systems": list(SYSTEM_PATHS),
        "subsets": SUBSETS,
        "metrics": METRICS,
        "metric_definitions": {
            "accuracy": "mean(correct)",
            "coverage": "mean(all_required_points_resolved)",
            "ask_rate": "mean(behavior_metrics.asked_any_question)",
            "unq_rate": "mean(redundant_question_events > 0)",
            "score": "0.5*accuracy + 0.3*coverage + 0.2*(1-unq_rate)",
        },
        "point_metrics": point_metrics,
        "individual_ci": individual_ci,
        "paired_differences": paired,
        "value_source": "saved repaired AskBench detailed result files",
        "model_inference_rerun": False,
    }

    args.output_json.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    write_markdown(result, args.output_md)
    print("saved", args.output_json)
    print("saved", args.output_md)


if __name__ == "__main__":
    main()
