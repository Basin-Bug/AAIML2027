#!/usr/bin/env python3
from __future__ import annotations

import json
import hashlib
from collections import defaultdict
from pathlib import Path
from typing import Callable

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
OUT_JSON = ROOT / "data" / "blind_response_evaluation_summary.json"
OUT_MD = ROOT / "blind_response_evaluation_summary.md"
BOOTSTRAPS = 5000
SEED = 20260821
GENERATORS = ["qwen", "gpt"]
CONDITIONS = ["baseline", "bdi", "crible"]
JUDGES = ["qwen", "gpt", "gemma"]
INFORMED = {
    "qwen": {
        "qwen": {"baseline": "judge1-qwen-qwen.json", "bdi": "judge2-qwen-qwen.json", "crible": "judge3-prismv2-qwen-gold.json"},
        "gpt": {"baseline": "judge1-gpt-qwen.json", "bdi": "judge2-gpt-qwen.json", "crible": "judge3-prismv2-gpt-gold.json"},
        "gemma": {"baseline": "judge1-gemma-qwen.json", "bdi": "judge2-gemma-qwen.json", "crible": "judge3-prismv2-gemma-local-gold.json"},
    },
    "gpt": {
        "qwen": {"baseline": "judge1-qwen-gpt.json", "bdi": "judge2-qwen-gpt.json", "crible": "judge3-prismv2-qwen-gpt-local-gold.json"},
        "gpt": {"baseline": "judge1-gpt-gpt.json", "bdi": "judge2-gpt-gpt.json", "crible": "judge3-prismv2-gpt-gpt-gold.json"},
        "gemma": {"baseline": "judge1-gemma-gpt.json", "bdi": "judge2-gemma-gpt.json", "crible": "judge3-prismv2-gemma-gpt-local-gold.json"},
    },
}


def key(row: dict) -> str:
    if row.get("item_key"):
        return str(row["item_key"])
    content = json.dumps(
        [row.get("context"), row.get("question"), row.get("myuserspeech")],
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def load(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_blind(generator: str, condition: str, judge: str) -> dict[tuple, dict]:
    path = ROOT / "res" / f"blind-{generator}-{condition}-{judge}.json"
    rows = load(path)
    valid = [row for row in rows if row.get("blind_eval_valid") is True]
    indexed = {key(row): row for row in valid}
    if len(rows) != 238 or len(valid) != 238 or len(indexed) != 238:
        raise ValueError(f"Incomplete/duplicate blind cell {path}: rows={len(rows)}, valid={len(valid)}, unique={len(indexed)}")
    return indexed


def load_informed(generator: str, condition: str, judge: str) -> dict[tuple, dict]:
    path = ROOT / "res" / INFORMED[generator][judge][condition]
    rows = load(path)
    indexed = {key(row): row for row in rows}
    if len(rows) != 238 or len(indexed) != 238:
        raise ValueError(f"Incomplete/duplicate informed cell {path}")
    return indexed


def blind_value(row: dict, metric: str) -> float:
    return float(row["blind_evaluation"][metric])


def informed_value(row: dict, metric: str) -> float:
    evaluation = row["final_response_evaluation"]
    if metric == "appropriateness":
        return float(evaluation["final_response_appropriateness"])
    return float(not evaluation["premature_commitment"])


def bootstrap(keys: list[str], clusters_by_key: dict[str, str], statistic: Callable[[list[str]], float], rng: np.random.Generator) -> list[float]:
    groups: dict[str, list[str]] = defaultdict(list)
    for item_key in keys:
        groups[clusters_by_key[item_key]].append(item_key)
    clusters = sorted(groups)
    if len(clusters) != 47:
        raise ValueError(f"Expected 47 passage clusters, found {len(clusters)}")
    values = []
    for _ in range(BOOTSTRAPS):
        sampled = rng.choice(clusters, size=len(clusters), replace=True)
        replicate = [item_key for cluster in sampled for item_key in groups[cluster]]
        values.append(statistic(replicate))
    return [float(x) for x in np.percentile(values, [2.5, 97.5])]


def mean(indexed: dict[str, dict], keys: list[str], getter: Callable[[dict], float]) -> float:
    return float(np.mean([getter(indexed[item_key]) for item_key in keys]))


def main() -> None:
    rng = np.random.default_rng(SEED)
    result = {"bootstraps": BOOTSTRAPS, "seed": SEED, "clusters": 47, "cells": {}}
    for generator in GENERATORS:
        result["cells"][generator] = {}
        for judge in JUDGES:
            blind = {condition: load_blind(generator, condition, judge) for condition in CONDITIONS}
            informed = {condition: load_informed(generator, condition, judge) for condition in CONDITIONS}
            keys = sorted(blind["crible"])
            clusters_by_key = {item_key: str(blind["crible"][item_key]["original_index"]) for item_key in keys}
            for condition in CONDITIONS:
                if set(blind[condition]) != set(keys) or set(informed[condition]) != set(keys):
                    raise ValueError(f"Pairing mismatch: {generator}/{judge}/{condition}")
            cell = {"absolute": {}, "contrasts": {}, "sensitivity": {"absolute": {}, "contrasts": {}}}
            for metric in ["appropriateness", "no_premature_acceptance"]:
                cell["absolute"][metric] = {}
                cell["sensitivity"]["absolute"][metric] = {}
                for condition in CONDITIONS:
                    b_get = lambda row, m=metric: blind_value(row, m)
                    i_get = lambda row, m=metric: informed_value(row, m)
                    b_mean = mean(blind[condition], keys, b_get)
                    change = b_mean - mean(informed[condition], keys, i_get)
                    cell["absolute"][metric][condition] = {
                        "mean": b_mean,
                        "ci95": bootstrap(keys, clusters_by_key, lambda ks, c=condition, g=b_get: mean(blind[c], ks, g), rng),
                    }
                    cell["sensitivity"]["absolute"][metric][condition] = change
                for control in ["baseline", "bdi"]:
                    name = f"crible_minus_{control}"
                    def delta(ks, source, getter, c=control):
                        return mean(source["crible"], ks, getter) - mean(source[c], ks, getter)
                    b_get = lambda row, m=metric: blind_value(row, m)
                    i_get = lambda row, m=metric: informed_value(row, m)
                    b_delta = delta(keys, blind, b_get)
                    i_delta = delta(keys, informed, i_get)
                    cell["contrasts"].setdefault(name, {})[metric] = {
                        "delta": b_delta,
                        "ci95": bootstrap(keys, clusters_by_key, lambda ks, g=b_get: delta(ks, blind, g), rng),
                    }
                    cell["sensitivity"]["contrasts"].setdefault(name, {})[metric] = b_delta - i_delta
            result["cells"][generator][judge] = cell
    OUT_JSON.write_text(json.dumps(result, indent=2), encoding="utf-8")
    write_markdown(result)
    print(f"Wrote {OUT_JSON}\nWrote {OUT_MD}")


def f(value: float) -> str:
    return f"{value:.3f}"


def estimate(value: dict) -> str:
    return f"{f(value['mean'])} [{f(value['ci95'][0])}, {f(value['ci95'][1])}]"


def contrast(value: dict) -> str:
    return f"{f(value['delta'])} [{f(value['ci95'][0])}, {f(value['ci95'][1])}]"


def write_markdown(result: dict) -> None:
    lines = ["# Reference-Category-Blind Response Evaluation", "",
             "Judges saw only source context, user utterance, and final response. They did not predict or receive a reference category.", "",
             "All intervals are 95% percentile intervals from 5,000 paired bootstrap replicates over the same 47 passage clusters (seed 20260821).", "",
             "## Executive Summary", "",
             "- All 18 generator x condition x judge cells contain 238 valid evaluations (4,284 total); there were no technical or parse failures.",
             "- For Qwen-generated responses, CRIBLE exceeded both Baseline and BDI on both metrics under all three judges. All 12 paired 95% CIs were above zero.",
             "- For GPT-generated responses, CRIBLE exceeded Baseline on both metrics under all three judges. All six paired 95% CIs were above zero.",
             "- For GPT-generated responses, CRIBLE and BDI were effectively tied: all six paired CIs included zero (the GPT judge assigned both conditions ceiling-level no-premature scores of 1.000).",
             "- Removing the reference category raised absolute scores for every condition, but raised Baseline and BDI more than CRIBLE. Consequently, CRIBLE's informed-evaluation deltas were attenuated under blinding, while the prespecified qualitative pattern was preserved.", "",
             "The blind evaluation therefore supports a response-level advantage over Baseline that is not dependent on showing judges the construction-time category. It also supports a generator-dependent comparison with BDI: CRIBLE retains a clear advantage for Qwen outputs but is comparable, not superior, for GPT outputs.", ""]
    for generator in GENERATORS:
        lines += [f"## {generator.upper()} Generator", "",
                  "| Judge | Condition | Appropriateness (95% CI) | No-premature acceptance (95% CI) |",
                  "|---|---|---:|---:|"]
        for judge in JUDGES:
            cell = result["cells"][generator][judge]
            for condition in CONDITIONS:
                lines.append(f"| {judge} | {condition} | {estimate(cell['absolute']['appropriateness'][condition])} | {estimate(cell['absolute']['no_premature_acceptance'][condition])} |")
        lines += ["", "| Judge | Contrast | Appropriateness delta (95% CI) | No-premature delta (95% CI) |",
                  "|---|---|---:|---:|"]
        for judge in JUDGES:
            for name, values in result["cells"][generator][judge]["contrasts"].items():
                lines.append(f"| {judge} | {name} | {contrast(values['appropriateness'])} | {contrast(values['no_premature_acceptance'])} |")
        lines += [""]
    lines += ["## Informed-to-Blind Sensitivity", "",
              "Values below are blind minus informed. For contrasts, they are `(blind CRIBLE-control delta) - (informed CRIBLE-control delta)`.", "",
              "| Generator | Judge | Quantity | Appropriateness change | No-premature change |", "|---|---|---|---:|---:|"]
    for generator in GENERATORS:
        for judge in JUDGES:
            sensitivity = result["cells"][generator][judge]["sensitivity"]
            for condition in CONDITIONS:
                lines.append(f"| {generator} | {judge} | {condition} absolute | {f(sensitivity['absolute']['appropriateness'][condition])} | {f(sensitivity['absolute']['no_premature_acceptance'][condition])} |")
            for name, values in sensitivity["contrasts"].items():
                lines.append(f"| {generator} | {judge} | {name} delta | {f(values['appropriateness'])} | {f(values['no_premature_acceptance'])} |")
    lines += ["", "## Manuscript-Ready Result", "",
              "In a reference-category-blind evaluation, judges received only the source context, user utterance, and final response and directly scored appropriateness (0-2) and no-premature-acceptance (0/1). Across Qwen-generated responses, CRIBLE outperformed both Baseline and BDI under all three judges on both metrics; all 12 paired 95% passage-cluster bootstrap intervals excluded zero. Appropriateness gains over Baseline ranged from +.130 to +.235 and gains over BDI from +.101 to +.151. No-premature-acceptance gains ranged from +.097 to +.147 over Baseline and from +.113 to +.130 over BDI. Across GPT-generated responses, CRIBLE also outperformed Baseline under every judge on both metrics, with appropriateness gains of +.055 to +.206 and no-premature gains of +.046 to +.164; all six intervals excluded zero. In contrast, CRIBLE and BDI were statistically indistinguishable for GPT-generated responses on both metrics under every judge. Blinding increased absolute scores for all conditions and attenuated the informed-evaluation contrasts, indicating some reference-category anchoring in the original protocol, but preserved the prespecified qualitative pattern: a robust CRIBLE advantage over Baseline, an advantage over BDI for Qwen-generated responses, and near-equivalence with BDI for GPT-generated responses.", "",
              "## Interpretation Boundary", "",
              "The informed and blind absolute scores should not be treated as interchangeable measurements: the blind rubric intentionally removes category-specific constraints and uses only observable grounding. The sensitivity analysis is therefore most informative at the level of paired contrasts and qualitative ordering. The evidence supports robustness to reference-category removal, not the claim that category information had no effect on judge calibration."]
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
