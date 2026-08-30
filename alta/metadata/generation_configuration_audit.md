# Main-Experiment Generation Configuration Audit

This audit covers the six final response files used in the main experiment:

| Generator | Baseline | BDI | CRIBLE |
|---|---|---|---|
| Qwen | `res/ans1-qwen.json` | `res/ans2-qwen.json` | `res/test.json` |
| GPT | `res/ans1-gpt.json` | `res/ans2-gpt.json` | `res/ans3-gpt-v2-final.json` |

## Configuration Table

| Item | Qwen Baseline / BDI | Qwen CRIBLE | GPT Baseline / BDI | GPT CRIBLE |
|---|---|---|---|---|
| Exact model ID | Output metadata and scripts: `Qwen/Qwen3.5-9B` | Local HF snapshot: `/home/zw/.cache/huggingface/hub/models--Qwen--Qwen3.5-9B/snapshots/c202236235762e1c871ad0ccb60c8ee5ba337b9a` (repo `Qwen/Qwen3.5-9B`, revision `c202236235762e1c871ad0ccb60c8ee5ba337b9a`) | Output metadata: `gpt-5.4-mini` | Script and output metadata: `gpt-5.4-mini` |
| Temperature | Not used because `do_sample=False` | Not used because `do_sample=False` | Not explicitly set in the API request; service default | Not explicitly set in the API request; service default |
| `top_p` | Not used because `do_sample=False` | Not used because `do_sample=False` | Not explicitly set; service default | Not explicitly set; service default |
| Seed | Not set; greedy decoding | Not set; greedy decoding | Not set | Not set |
| Output cap | `max_new_tokens=1024` | Main/PC runs: `3072`; three targeted long-output repairs: `16184` (`8092*2`) | Original English-run cap is not recoverable with confidence from the current artifact; see provenance warning below | `max_output_tokens=3072` |
| Sampling flag | `do_sample=False` | `do_sample=False` in main and all rerun scripts | Not exposed; Responses API request omitted sampling parameters | Not exposed; Responses API request omitted sampling parameters |
| Reasoning/thinking | System prefix `/no_think`; `apply_chat_template(..., enable_thinking=False)` when supported | Same | No explicit `reasoning` or reasoning-effort parameter found | No explicit `reasoning` or reasoning-effort parameter found |
| System prompt | Condition-specific prompt: `prompt/1baseline.txt` or `prompt/2BDI.txt`; same system/user message wrapper, but not a shared system instruction | Condition-specific `prompt/3PRISM_v2.txt`; same wrapper; `/no_think` prepended | The final files are condition-specific. Exact prompt-file provenance is not recoverable from the now-modified scripts | Condition-specific `prompt/3PRISM_v2.txt` |
| Chat template / endpoint | Hugging Face `tokenizer.apply_chat_template`, then `model.generate` | Same | OpenAI Responses API according to the surviving script family, but the exact original English scripts are no longer present | OpenAI Responses API: `client.responses.create` |
| Stop sequences | No custom stop sequence; tokenizer EOS ID supplied | Same | No custom stop sequence found/recorded | No custom stop sequence |
| `top_k`, `min_p` | Not set | Not set | Not explicitly set | Not explicitly set |
| Repetition penalty | Not set | Not set | Not explicitly set | Not explicitly set |
| Retry policy | No automatic generation retry. Exceptions/parse failures are saved; rerunning skips successful keys | No automatic per-call retry. Technical/format failures were repaired with targeted rerun files and then merged/replaced | Not recoverable with confidence from the original English artifact | No automatic per-call retry; targeted PC reruns were generated separately and merged into the final file |
| Retained generations | One retained response per item-condition in the final file | One retained response per item-condition, but PC and three technical-failure cases had additional generation attempts during targeted reruns | One retained response per item-condition | One retained response per item-condition, but PC cases had a targeted rerun before final assembly |
| Approximate run date | Final files: 2026-06-08 | Final Qwen CRIBLE file: 2026-08-20 | Final files: 2026-06-08 | Final assembled file: 2026-08-21 |

## Prompt Artifacts

| Prompt | SHA-256 |
|---|---|
| `prompt/1baseline.txt` | `6c024b9cd899a8ef1a84cb95e654515991d11e3a34cf72dca7483d4b83ecdd27` |
| `prompt/2BDI.txt` | `cb7d928f7159abd6142de911c978fceefd6b68b969a9ccd8fb23e306279ebcb8` |
| `prompt/3PRISM_v2.txt` | `71b5ce6ae1c4c7e11664f8c60bb258b681e48829e83c641dcc5513735f09e873` |

The three conditions do **not** share one common system prompt. Each condition's method prompt is supplied as the system message; only the outer two-message structure is shared. For Qwen, `/no_think` is additionally prepended.

## Retry and Rerun Provenance

- Qwen generation scripts do not retry a failed model call automatically. They save errors and support resumption by item key.
- Qwen CRIBLE was initially run with `max_new_tokens=3072`. A 52-item PC-only file was generated with the same cap, and three long/failed cases were generated with `max_new_tokens=16184`. The final file retains one response for each of the 238 units.
- GPT CRIBLE uses `max_output_tokens=3072` and no explicit sampling or reasoning controls. A 52-item PC-only rerun file exists; the final assembled file retains one response per unit.
- Therefore, “one retained generation per item-condition-generator” is accurate for the analyzed matrix, but “every item was generated exactly once” is not accurate for the revised CRIBLE conditions.
- Because local Qwen decoding was greedy (`do_sample=False`), targeted reruns did not intentionally introduce sampling variation. Nevertheless, rerun provenance should be disclosed rather than described as a single untouched pass.

## GPT Baseline/BDI Provenance Warning

The current `code/1GPT.py` and `code/2GPT.py` were modified after the retained main-experiment result files were produced and no longer correspond to those outputs. Their current `max_output_tokens=8192` setting therefore cannot be treated as verified configuration for `res/ans1-gpt.json` and `res/ans2-gpt.json`. No archived script or log referencing those exact output paths was found. The result files do reliably record `model_id=gpt-5.4-mini`, but they do not persist temperature, `top_p`, seed, output cap, reasoning settings, endpoint, or retry metadata.

Recommended reporting: state the confirmed model ID and mark the unrecoverable GPT Baseline/BDI decoding fields as “not recorded in the retained artifact,” rather than inferring them from the later-modified scripts.

## Current Artifact Runtime

These are the versions currently installed in `/home/zw/DD/.venv`; they are **not proven historical run versions** for the June outputs:

| Component | Version |
|---|---|
| Python | `3.12.3` |
| PyTorch | `2.12.1+cu130` |
| Transformers | `5.12.1` |
| OpenAI Python SDK | `3.3.1` |
| CUDA runtime reported by PyTorch | `13.0` |
| GPU | `NVIDIA RTX 6000 Ada Generation` |
| NVIDIA driver | `590.48.01` |

## Manuscript-Safe Summary

For local Qwen generation, we used `Qwen/Qwen3.5-9B` with greedy decoding (`do_sample=False`), no sampling seed, and thinking disabled through both a `/no_think` system prefix and the chat-template flag where supported. Baseline and BDI used `max_new_tokens=1024`; revised CRIBLE used 3072, with three technical long-output repairs using a larger cap. For API generation, the retained outputs identify `gpt-5.4-mini`; revised CRIBLE used the OpenAI Responses API with `max_output_tokens=3072`, while temperature, `top_p`, seed, and reasoning effort were not explicitly set. Each analyzed cell contains one retained response per item, although targeted technical/revision reruns were used when assembling the final CRIBLE files. Exact decoding metadata for the earlier English GPT Baseline and BDI runs were not preserved and are reported as unavailable rather than reconstructed from later-modified scripts.
