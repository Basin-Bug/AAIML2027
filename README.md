# CRIBLE ALTA Experiment Artifact

English-only release package assembled from frozen local artifacts. Original
files remain unchanged; this directory contains consistently renamed copies.

## Contents

- `prompts/`: three main conditions, three matched ablations, and both judge rubrics.
- `alta/`: 238-item data, six generation files, 18 informed judgment files,
  18 blind judgment files, and analysis metadata.
- `ablation/`: six Qwen/GPT matched-ablation outputs and cluster-bootstrap summaries.
- `askbench/`: two 400-row subsets, ten detailed condition results, frozen
  configs, CRIBLE policy, bootstrap results, and post-hoc proxy analysis.
- `code/`: post-processing and provenance-repair scripts.

## Statistical Units

PRICAI classification, response evaluation, and ablation intervals resample 47
source-passage clusters. AskBench behavioral intervals use paired benchmark rows.

## GPT Full Provenance

`alta/generations/generator_gpt__condition_crible.json` is the corrected
238-item keyed reconstruction. The historical final file had an append-style
PC-rerun merge; the included control matches all 52 reruns by exact context plus
user utterance and retains the published point estimates.

## Integrity

`MANIFEST.json` and `FILE_INDEX.csv` record source provenance, byte size, and
SHA-256 for every copied artifact. File count: 110. Payload size:
106500215 bytes.
