#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "res" / "ans3-gpt-v2.json"
RERUN = ROOT / "res" / "ans3-gpt-v2-pc-rerun.json"
OUTPUT = ROOT / "res" / "ans3-gpt-v2-final-keyed.json"
OUTPUT_FIELDS = [
    "organization_of_situation_and_utterance",
    "premise_estimation",
    "communicative_goal_estimation",
    "cooperative_interpretation_estimation",
    "failure_type_label",
    "failure_type_reason",
    "assistant_response",
    "raw_output",
    "bad_format",
    "parse_error",
    "model_id",
]


def text_key(row: dict) -> tuple[str, str]:
    return row["context"].strip(), row["myuserspeech"].strip()


def main() -> None:
    base = json.loads(BASE.read_text(encoding="utf-8"))
    rerun = json.loads(RERUN.read_text(encoding="utf-8"))
    if len(base) != 238 or len(rerun) != 52:
        raise ValueError(f"Unexpected row counts: base={len(base)}, rerun={len(rerun)}")
    rerun_by_text = {text_key(row): row for row in rerun}
    if len(rerun_by_text) != len(rerun):
        raise ValueError("Duplicate text identity in PC rerun")
    base_keys = {text_key(row) for row in base}
    if not set(rerun_by_text).issubset(base_keys):
        raise ValueError("PC rerun contains rows absent from the 238-item base")

    merged = []
    replacements = 0
    for base_row in base:
        row = dict(base_row)
        rerun_row = rerun_by_text.get(text_key(base_row))
        if rerun_row is not None:
            for field in OUTPUT_FIELDS:
                if field in rerun_row:
                    row[field] = rerun_row[field]
            row["pc_rerun_replacement"] = True
            replacements += 1
        else:
            row["pc_rerun_replacement"] = False
        merged.append(row)

    item_ids = {(str(row["sample_id"]), str(row["qa_index"])) for row in merged}
    if len(merged) != 238 or len(item_ids) != 238 or replacements != 52:
        raise ValueError("Reconstructed Full is not a unique 238-item result")
    OUTPUT.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {OUTPUT} with {replacements} text-matched PC replacements")


if __name__ == "__main__":
    main()
