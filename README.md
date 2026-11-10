# CRIBLE Experiment Artifact

English-language experiment artifacts assembled from frozen local outputs.
This update replaces the historical `alta/` directory with `main/` and adds
the None60 controls, minimal-CoT condition, three-judge evaluations, and the
latest two-annotator classification audit. Original experimental sources remain unchanged.

## Contents

- `prompts/`: four main conditions (Baseline, minimal CoT, BDI, CRIBLE), three
  matched ablations, and the informed and reference-category-blind judge rubrics.
- `main/data/`: the original grouped 238-item data, grouped None60 data, and the
  flat combined 298-item set covering 80 source-passage clusters.
- `main/generations/`: eight 298-item Qwen/GPT four-condition files, plus the
  historical 238-item Gemini CRIBLE file (nine files total).
- `main/judgments/`: 24 informed and 24 blind judgment files; each file has 298
  items (two generators x four conditions x three judges per protocol).
- `main/metadata/`: historical summaries plus current four-condition statistics,
  figures, evaluation configurations, integrity checks, and retry provenance.
- `ablation/`: the unchanged six Qwen/GPT matched-ablation outputs and summaries.
- `askbench/`: the unchanged two 400-row subsets, ten detailed condition results,
  frozen configurations, CRIBLE policy, bootstrap summaries, and proxy analyses.
- `appendix/`: the latest paired human classification audit and English summary.
- `code/`: historical analysis scripts and selected current source snapshots.

## Dataset identity and pairing

Rows have `release_dataset` (`data4` or `none60`) and a stable `release_item_id`
formed from the dataset name and the SHA-256 of context, question, and utterance.
Historical fields are retained; use the release ID rather than `sample_id` or
`qa_index` alone when merging the two subsets. The combined dataset is flat;
the separately retained original subsets use the grouped `qas` schema.

The 238 constructed examples cover PC, II, and NUI (47 passages). The None60
controls reuse original questions verbatim (41 passages) and have provisional,
first-pass labels. Eight passage clusters are shared; the union has 80 clusters.
The human audit samples 60 examples from the constructed set, not from None60.

## Retained responses and technical recovery

Seven incomplete Qwen outputs were retried using an 8192-token budget and merged
into separate retained copies. Those full copies are used in this release;
source and recovered hashes are recorded in the retry manifest. One GPT BDI
format issue was repaired by deterministic reparsing without changing its text.
Historical GPT CRIBLE data retain the keyed 238-item reconstruction that matches
the PC reruns by exact context and utterance. No new inference was performed
while assembling this release.

The Gemini run and three-generator voting remain historical 238-item results.
They do not contain None60 or minimal-CoT outputs and must not be described as
298-item or four-condition Gemini experiments.

## Evaluation and statistical units

Informed judges see the reference category; blind judges see only source context,
user utterance, and final response. Judges are Qwen3.5-27B, GPT-5.4, and
Gemma-4-31B-it. Do not pool their scores as independent observations.

Current intervals use 5,000 percentile passage-cluster bootstrap replicates:
47 clusters for data4, 41 for None60, and 80 for the combined set where reported.
Paired condition comparisons share resampling weights. Current four-condition
response analyses use 19,999 cluster sign-flip draws and Holm adjustment within
four declared contrasts per dataset, generator, judge, and endpoint. Additional
PRISM/CRIBLE-minus-BDI blind comparisons are exploratory and report CIs only.
AskBench continues to use paired item resampling under its historical protocol.

Historical metadata retain their original 238-item scope. Current four-condition
statistics are under `main/metadata/four_conditions/{informed,blind}/`.
Confidence intervals reflect item/passage sampling, not repeated generation seeds
or repeated independent judge samples. Historical and added generation settings
are not fully matched, and the normal controls differ in utterance construction.

## Main interpretation

The retained analyses reproduce previous calculations rather than recomputing
them during packaging. Per user instruction, all previously saved scores remain
included, without rerunning, rescoring, or excluding historical rows. Ten Qwen
generation rows (six Baseline, four BDI) have no parsed final response, and their
60 saved judge scores are retained under the same policy as the previous analyses.
`release_response_available=false` records this source limitation only; it does
not exclude a saved score. See `main/metadata/historical_missing_responses.json`.
Interpret response-quality results with this historical limitation in mind.

The None60 comparisons are unaffected by those ten historical rows: the retained
blind analysis does not establish a significant CRIBLE appropriateness loss
versus Baseline after the declared corrections; this does not establish equivalence.
The human audit has 32/60 agreement and kappa 0.311; 28 items remain unresolved.

## Integrity and reproducibility

`MANIFEST.json` and `FILE_INDEX.csv` record release-relative paths, byte sizes,
and SHA-256 checksums for every payload file. Source and pairing checks are in
`main/metadata/update_20261110_{provenance,validation}.json`.
`code/verify_release.py` validates hashes, counts, and item pairing without any
model API or GPU. The historical scripts and `source_snapshots/` preserve their
original local path assumptions; they are provenance snapshots, not a turnkey
inference package. Keep the frozen AskBench configs for their original scope.

No API credentials or superseded second-annotator labels are included.
