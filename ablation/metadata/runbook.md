# Qwen Matched Ablation Runbook

This appendix experiment uses the frozen English 238-item dataset and the same
Qwen configuration as Full CRIBLE. It evaluates diagnosis only; it does not add
response judging.

## Conditions

| CLI condition | Prompt | Single de-specialization |
|---|---|---|
| `minus_explicit_status` | `prompt/3PRISM_v2_minus_explicit_status.txt` | Removes explicit Supported / Unconfirmed / Incompatible assignment from Premise Estimation. |
| `minus_alternative_enumeration` | `prompt/3PRISM_v2_minus_alternative_enumeration.txt` | Removes explicit enumeration of competing interpretations from Communicative Goal Estimation. |
| `minus_gricean_cues` | `prompt/3PRISM_v2_minus_gricean_cues.txt` | Removes Quantity / Quality / Relation / Manner cues and uses a neutral cooperative-stance instruction. |

All prompts retain the same six-section output schema, label definitions,
decision order, and final-response rules as `prompt/3PRISM_v2.txt`.

## Run

Activate the existing environment, enter the repository, and run one condition
at a time:

```bash
source /home/zw/DD/.venv/bin/activate
cd /home/zw/PRICAI
CUDA_VISIBLE_DEVICES=0,1 python code/run_qwen_matched_ablation.py minus_explicit_status
CUDA_VISIBLE_DEVICES=0,1 python code/run_qwen_matched_ablation.py minus_alternative_enumeration
CUDA_VISIBLE_DEVICES=0,1 python code/run_qwen_matched_ablation.py minus_gricean_cues
```

Each command resumes from its own output file under `res/`. Do not use
`--force-rerun` for the frozen run. `--max-items N` is reserved for a synthetic
or parser smoke test and must not be used to inspect held-out performance while
editing prompts.

## Frozen Generation Settings

- Model and tokenizer: inherited unchanged from `code/3Qwen.py`
- Decoding: `do_sample=False`
- Thinking: disabled with `/no_think` and `enable_thinking=False`
- Maximum new tokens: 3072
- Input: `data/data4.json` (238 flattened items)
- Gold category: retained as evaluation metadata and never shown to the model

After generation, compare Full against each ablation with 5,000 paired
bootstrap replicates over the 47 source-passage clusters.

## Frozen Prompt Hashes

SHA-256 values recorded before any held-out ablation generation:

| Condition | SHA-256 |
|---|---|
| Full CRIBLE | `71b5ce6ae1c4c7e11664f8c60bb258b681e48829e83c641dcc5513735f09e873` |
| - Explicit Status | `40c0b2c0d77cdaf56aabdba0ff5f0706aee8c275efd83c28841c8c2057b1b61b` |
| - Alternative Enumeration | `2ab2d4e0714f8ea8cdfa75f823296abd64da5f6accc1c84356ec85e1026fde2f` |
| - Gricean Cues | `0d0dcc07c12eb44c527a161161f26fa9d5cf494eeeeb0050fee73735b161c80b` |

## GPT Replication

The GPT replication uses the same three frozen ablation prompts. It inherits
`gpt-5.4-mini`, the Responses API, `max_output_tokens=3072`, service-default
sampling parameters, parsing, and per-item saving from `code/3GPT.py`. The base
runner has no automatic API retry; rerunning the same command resumes and fills
remaining items.

Run from a real interactive terminal so the API key can be entered without
echo:

```bash
source /home/zw/DD/.venv/bin/activate
cd /home/zw/PRICAI
python code/run_gpt_matched_ablation.py minus_explicit_status
python code/run_gpt_matched_ablation.py minus_alternative_enumeration
python code/run_gpt_matched_ablation.py minus_gricean_cues
```

Outputs are written independently to `res/ablation_gpt_*.json` and resume
automatically. Do not use `--force-rerun` for the frozen experiment.
