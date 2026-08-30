#!/usr/bin/env python3
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from analyze_blind_response_eval import (
    CONDITIONS,
    GENERATORS,
    JUDGES,
    ROOT,
    load_blind,
    load_informed,
)


OUT_JSON = ROOT / "data" / "response_fleiss_kappa.json"
OUT_MD = ROOT / "response_fleiss_kappa.md"
METRICS = {
    "appropriateness": [0, 1, 2],
    "npa": [0, 1],
}


def rating(row: dict, protocol: str, metric: str) -> int:
    if protocol == "blind":
        evaluation = row["blind_evaluation"]
        value = evaluation["appropriateness" if metric == "appropriateness" else "no_premature_acceptance"]
    else:
        evaluation = row["final_response_evaluation"]
        value = evaluation["final_response_appropriateness"] if metric == "appropriateness" else int(not evaluation["premature_commitment"])
    if type(value) is not int:
        raise ValueError(f"Non-integer {protocol}/{metric} rating: {value!r}")
    return value


def build_units(protocol: str, metric: str) -> list[list[int]]:
    categories = set(METRICS[metric])
    units = []
    for generator in GENERATORS:
        for condition in CONDITIONS:
            by_judge = {
                judge: (load_blind(generator, condition, judge) if protocol == "blind"
                        else load_informed(generator, condition, judge))
                for judge in JUDGES
            }
            keys = set(by_judge[JUDGES[0]])
            if any(set(rows) != keys for rows in by_judge.values()):
                raise ValueError(f"Judge pairing mismatch: {protocol}/{generator}/{condition}")
            if len(keys) != 238:
                raise ValueError(f"Expected 238 units: {protocol}/{generator}/{condition}")
            for item_key in sorted(keys):
                ratings = [rating(by_judge[judge][item_key], protocol, metric) for judge in JUDGES]
                if any(value not in categories for value in ratings):
                    raise ValueError(f"Invalid category: {protocol}/{metric}/{ratings}")
                units.append(ratings)
    if len(units) != 1428 or any(len(values) != 3 for values in units):
        raise ValueError(f"Expected a 1428 x 3 matrix for {protocol}/{metric}")
    return units


def fleiss_kappa(units: list[list[int]], categories: list[int]) -> dict:
    n_units = len(units)
    n_raters = len(units[0])
    counts = [Counter(values) for values in units]
    item_agreements = [
        (sum(count[category] ** 2 for category in categories) - n_raters)
        / (n_raters * (n_raters - 1))
        for count in counts
    ]
    observed = sum(item_agreements) / n_units
    marginal_counts = Counter(value for values in units for value in values)
    marginals = {
        str(category): marginal_counts[category] / (n_units * n_raters)
        for category in categories
    }
    expected = sum(value ** 2 for value in marginals.values())
    kappa = (observed - expected) / (1 - expected) if expected != 1 else float("nan")
    unanimous = sum(len(set(values)) == 1 for values in units)
    return {
        "fleiss_kappa": kappa,
        "n_response_units": n_units,
        "n_judges": n_raters,
        "n_ratings": n_units * n_raters,
        "categories": categories,
        "observed_agreement": observed,
        "expected_agreement": expected,
        "category_marginals": marginals,
        "unanimous_units": unanimous,
        "unanimous_rate": unanimous / n_units,
    }


def main() -> None:
    result = {
        "unit_definition": "238 items x 3 conditions x 2 generators",
        "judges": JUDGES,
        "protocols": {},
    }
    for protocol in ["blind", "informed"]:
        result["protocols"][protocol] = {}
        for metric, categories in METRICS.items():
            result["protocols"][protocol][metric] = fleiss_kappa(
                build_units(protocol, metric), categories
            )
    OUT_JSON.write_text(json.dumps(result, indent=2), encoding="utf-8")
    write_markdown(result)
    print(f"Wrote {OUT_JSON}\nWrote {OUT_MD}")


def f(value: float) -> str:
    return f"{value:.4f}"


def write_markdown(result: dict) -> None:
    lines = [
        "# Response-Evaluation Inter-Judge Agreement", "",
        "Fleiss' kappa is computed over the same 1,428 response units in each protocol "
        "(238 items x 3 conditions x 2 generators), with three ratings per unit "
        "(Qwen, GPT-5.4, and Gemma).", "",
        "| Protocol | Metric | Categories | Fleiss' kappa | Observed agreement | Expected agreement | Unanimous units |", 
        "|---|---|---|---:|---:|---:|---:|",
    ]
    labels = {"blind": "Reference-category-blind", "informed": "Reference-informed"}
    for protocol in ["blind", "informed"]:
        for metric in ["appropriateness", "npa"]:
            value = result["protocols"][protocol][metric]
            lines.append(
                f"| {labels[protocol]} | {'Appropriateness' if metric == 'appropriateness' else 'NPA'} "
                f"| {value['categories']} | {f(value['fleiss_kappa'])} | "
                f"{f(value['observed_agreement'])} | {f(value['expected_agreement'])} | "
                f"{value['unanimous_units']}/{value['n_response_units']} ({f(value['unanimous_rate'])}) |"
            )
    lines += ["", "## Category Marginals", "",
              "Marginals are proportions over all 4,284 ratings within each protocol-metric matrix.", "",
              "| Protocol | Metric | Marginals |", "|---|---|---|"]
    for protocol in ["blind", "informed"]:
        for metric in ["appropriateness", "npa"]:
            value = result["protocols"][protocol][metric]
            marginals = ", ".join(f"{category}: {f(rate)}" for category, rate in value["category_marginals"].items())
            lines.append(f"| {labels[protocol]} | {'Appropriateness' if metric == 'appropriateness' else 'NPA'} | {marginals} |")
    lines += ["", "## Reproducibility Checks", "",
              "- Each matrix was validated as exactly 1,428 response units x 3 judges = 4,284 ratings.",
              "- Judge files were paired by the immutable content-derived item key within generator and condition.",
              "- Blind ratings use `appropriateness` and `no_premature_acceptance`.",
              "- Informed ratings use `final_response_appropriateness` and the inverse of `premature_commitment`."]
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
