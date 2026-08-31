# ALTA Matched-Ablation Behavioral Diversity

This is a post-hoc alignment and headroom analysis over saved predictions. It does not rerun models, tune prompts, or constitute a deployable oracle method.

## Correctness Correlation

Phi is Pearson correlation over binary item-level correctness.

| Generator | Condition A | Condition B | Phi |
|---|---|---|---:|
| QWEN | Full CRIBLE | - Explicit Status | 0.585 |
| QWEN | Full CRIBLE | - Alternative Enumeration | 0.697 |
| QWEN | Full CRIBLE | - Gricean Cues | 0.649 |
| QWEN | - Explicit Status | - Alternative Enumeration | 0.651 |
| QWEN | - Explicit Status | - Gricean Cues | 0.603 |
| QWEN | - Alternative Enumeration | - Gricean Cues | 0.641 |
| GPT | Full CRIBLE | - Explicit Status | 0.489 |
| GPT | Full CRIBLE | - Alternative Enumeration | 0.650 |
| GPT | Full CRIBLE | - Gricean Cues | 0.618 |
| GPT | - Explicit Status | - Alternative Enumeration | 0.529 |
| GPT | - Explicit Status | - Gricean Cues | 0.543 |
| GPT | - Alternative Enumeration | - Gricean Cues | 0.639 |

## Full-versus-Ablation Correctness Overlap

| Generator | Ablation | Both correct | Full only | Ablation only | Both wrong |
|---|---|---:|---:|---:|---:|
| QWEN | - Explicit Status | 132 | 22 | 23 | 61 |
| QWEN | - Alternative Enumeration | 137 | 17 | 16 | 68 |
| QWEN | - Gricean Cues | 131 | 23 | 16 | 68 |
| GPT | - Explicit Status | 142 | 21 | 30 | 45 |
| GPT | - Alternative Enumeration | 145 | 18 | 18 | 57 |
| GPT | - Gricean Cues | 150 | 13 | 25 | 50 |

## Oracle Headroom

The oracle marks an item correct if any of the four configurations predicts gold. For optimistic Macro-F1, uncovered items abstain as `NONE`. This quantifies complementary headroom only.

| Generator | Full Acc. | Full Macro-F1 | Oracle coverage/Acc. | Oracle abstention Macro-F1 | Added covered items |
|---|---:|---:|---:|---:|---:|
| QWEN | 0.647 | 0.657 | 0.777 | 0.839 | 31 |
| GPT | 0.685 | 0.686 | 0.866 | 0.905 | 43 |

## Prediction Transitions

Rows are Full predictions and columns are ablation predictions. `OTHER` contains malformed or unrecognized outputs. Gold-stratified versions are in `ablation_prediction_transitions.csv` and the JSON companion.

### QWEN: Full to - Explicit Status

| Full \ Ablation | PC | II | NUI | NONE | OTHER |
|---|---:|---:|---:|---:|---:|
| PC | 41 | 9 | 2 | 0 | 1 |
| II | 9 | 113 | 3 | 1 | 1 |
| NUI | 1 | 8 | 18 | 1 | 1 |
| NONE | 0 | 10 | 3 | 12 | 4 |
| OTHER | 0 | 0 | 0 | 0 | 0 |

### QWEN: Full to - Alternative Enumeration

| Full \ Ablation | PC | II | NUI | NONE | OTHER |
|---|---:|---:|---:|---:|---:|
| PC | 46 | 5 | 1 | 1 | 0 |
| II | 8 | 111 | 4 | 0 | 4 |
| NUI | 1 | 6 | 20 | 0 | 2 |
| NONE | 1 | 9 | 1 | 13 | 5 |
| OTHER | 0 | 0 | 0 | 0 | 0 |

### QWEN: Full to - Gricean Cues

| Full \ Ablation | PC | II | NUI | NONE | OTHER |
|---|---:|---:|---:|---:|---:|
| PC | 45 | 4 | 1 | 2 | 1 |
| II | 15 | 104 | 4 | 3 | 1 |
| NUI | 1 | 4 | 23 | 1 | 0 |
| NONE | 2 | 7 | 2 | 14 | 4 |
| OTHER | 0 | 0 | 0 | 0 | 0 |

### GPT: Full to - Explicit Status

| Full \ Ablation | PC | II | NUI | NONE | OTHER |
|---|---:|---:|---:|---:|---:|
| PC | 27 | 2 | 2 | 1 | 0 |
| II | 8 | 110 | 19 | 3 | 0 |
| NUI | 2 | 6 | 36 | 0 | 0 |
| NONE | 0 | 3 | 10 | 9 | 0 |
| OTHER | 0 | 0 | 0 | 0 | 0 |

### GPT: Full to - Alternative Enumeration

| Full \ Ablation | PC | II | NUI | NONE | OTHER |
|---|---:|---:|---:|---:|---:|
| PC | 26 | 6 | 0 | 0 | 0 |
| II | 3 | 132 | 2 | 3 | 0 |
| NUI | 1 | 17 | 24 | 2 | 0 |
| NONE | 0 | 3 | 6 | 13 | 0 |
| OTHER | 0 | 0 | 0 | 0 | 0 |

### GPT: Full to - Gricean Cues

| Full \ Ablation | PC | II | NUI | NONE | OTHER |
|---|---:|---:|---:|---:|---:|
| PC | 26 | 5 | 0 | 1 | 0 |
| II | 2 | 121 | 14 | 3 | 0 |
| NUI | 0 | 8 | 36 | 0 | 0 |
| NONE | 2 | 6 | 7 | 7 | 0 |
| OTHER | 0 | 0 | 0 | 0 | 0 |

## Interpretation Guardrail

Low overlap or substantial oracle headroom indicates complementary condition behavior, not that a practical selector can recover those gains. High positive correctness correlation indicates shared successes and failures. A confidence interval is not calculated for this descriptive oracle analysis, and no component is treated as independently causal.
