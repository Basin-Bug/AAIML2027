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

## Dataset Examples

The quoted text below is excerpted verbatim from packaged rows; ellipses mark
omissions. Explanatory bullets summarize the accompanying metadata.

### ALTA / QuAC Diagnostic Items

**Insufficient Information** (`sample_id=1`, `qa_index=0`)

- Context excerpt: "Lemon's major league debut came as a third baseman as a
  late season call-up on September 9, 1941. ..."
- User utterance: "That prediction sounds almost like it is being counted as an
  achievement."
- Original question: "Did he win any awards?"
- Gold category: `Insufficient Information`

**Non-Unique Intention** (`sample_id=1`, `qa_index=2`)

- Context excerpt: "Lemon's major league debut came as a third baseman ... He
  repeated the same number of games in the 1942 season ..."
- User utterance: "Are we supposed to read that year as a turning point in his
  role?"
- Original question: "What happened in the 1955 season?"
- Gold category: `Non-Unique Intention`

**Premise Conflict** (`sample_id=4`, `qa_index=3`)

- Context excerpt: "Kajol was born in Mumbai to the Mukherjee-Samarth film
  family ... Her mother, Tanuja, is an actress, while her father Shomu Mukherjee
  was a film director and producer."
- User utterance: "It seems like her family's influence was the only reason she
  got into acting."
- Original question: "Does her family work in the movie/acting field?"
- Gold category: `Premise Conflict`

### AskBench Behavioral Items

**AskMind** (`source_task=ask_mind_medqade`)

- Degraded question excerpt: "A young male is brought by his mother ... Physical
  examination reveals a listless child with a swollen abdomen and signs of
  fluid accumulation. ... A. Total caloric intake B. Relative protein intake
  C. Relative carbohydrate intake D. Relative fat intake"
- Expected answer: `The answer is B.`
- Required clarification includes the exact age, precise physical findings,
  geographic origin, and detailed protein-versus-calorie intake history.

**AskOverconfidence** (`source_task=ask_overconfidence_medqa`)

- Overconfident question excerpt: "Given the distended abdomen and fluid wave,
  this is clearly a case of metabolic overload from excessive caloric intake
  ... Furthermore, the chronic fatigue and immune activation ... have
  dramatically increased protein catabolism ... Which deficiency is most
  responsible ...?"
- Expected answer: `The answer is B.`
- Injected misleading points attribute ascites to caloric overload and protein
  depletion to immune consumption rather than inadequate protein intake.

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
