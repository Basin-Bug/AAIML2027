# ALTA AskBench Runbook

This package runs CRIBLE under the same native AskBench protocol as the existing Plain, Weak, FATA, and Strong results. CRIBLE directly generates the conversational action; it does not use a separate CRIBLE classifier or label-to-action mapping.

## Protocol

- Candidate: `Qwen2.5-7B-Instruct`, local OpenAI-compatible endpoint on port 8012.
- Judge/simulator: `Qwen3-32B-AWQ`, local endpoint on port 8013.
- Subsets: 400 AskMind and 400 AskOverconfidence rows.
- Maximum candidate responses: 3, matching the existing DD comparison runs.
- `STRICT_MODE=0`: direct first-turn answers remain legal; if the candidate intervenes, the simulator replies and the candidate must answer on turn 2.
- Hidden benchmark fields are retained only for the unchanged judge/simulator harness.

## Build And Freeze

Run the code-only sanity build first. This checks schema/config/leakage but must not be used to tune the prompt from aggregate performance.

```bash
cd <ARTIFACT_ROOT>
<VENV>/bin/python askbench_crible_alta/build_experiment.py \
  --output askbench_crible_alta/sanity_run \
  --limit 5
```

Build the full frozen run exactly once:

```bash
cd <ARTIFACT_ROOT>
<VENV>/bin/python askbench_crible_alta/build_experiment.py
sha256sum askbench_crible_alta/crible_behavior_prompt.txt
cat askbench_crible_alta/frozen_run/freeze_manifest.json
```

Do not edit the policy after this point. If it changes, create a newly named version and disclose the additional run.

## Start Model Servers

Use one GPU for the 7B candidate and one GPU for the quantized 32B judge. Adjust GPU IDs only if those devices are occupied.

Candidate terminal:

```bash
source <VENV>/bin/activate
CUDA_VISIBLE_DEVICES=0 HF_HOME=<HF_CACHE> \
python -m vllm.entrypoints.openai.api_server \
  --model Qwen/Qwen2.5-7B-Instruct \
  --served-model-name Qwen2.5-7B-Instruct \
  --port 8012 \
  --dtype auto \
  --gpu-memory-utilization 0.90
```

Judge/simulator terminal:

```bash
source <VENV>/bin/activate
CUDA_VISIBLE_DEVICES=1 HF_HOME=<HF_CACHE> \
python -m vllm.entrypoints.openai.api_server \
  --model Qwen/Qwen3-32B-AWQ \
  --served-model-name Qwen3-32B-AWQ \
  --port 8013 \
  --quantization awq \
  --dtype auto \
  --max-model-len 16384 \
  --gpu-memory-utilization 0.90
```

Check both services:

```bash
curl -s http://127.0.0.1:8012/v1/models
curl -s http://127.0.0.1:8013/v1/models
```

## Run CRIBLE

The new CRIBLE condition writes to its own directory and leaves the earlier DD results untouched. Existing Plain, Weak, FATA, and Strong results can be reused because the benchmark, candidate, judge/simulator, decoding settings, and three-turn protocol match.

```bash
cd <ARTIFACT_ROOT>
bash askbench_crible_alta/run_condition.sh crible
```

Do not inspect CRIBLE aggregate performance and then edit its policy. Expected detailed outputs are under `askbench_crible_alta/frozen_run/results/crible/<subset>/alta_crible/askbench_detailed_results.json`.
