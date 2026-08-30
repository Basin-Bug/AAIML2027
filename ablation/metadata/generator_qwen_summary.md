# Qwen Matched Component Ablation

Diagnosis-only matched ablation on 238 items from 47 source-passage clusters. Full CRIBLE is the frozen Qwen control. Each ablation retains the six-section schema and changes only its prespecified reasoning scaffold. Intervals are 95% percentile intervals from 5,000 paired passage-cluster bootstrap replicates (seed 20260821).

For format handling, an invalid parse is recovered only when the raw output contains an explicit valid `Label:` line. Outputs truncated before a formal label remain invalid and count as errors in the primary analysis.

## Primary Results

| Condition | Acc. | Bal. Acc. | Macro-F1 | PC F1 | II F1 | NUI F1 | Delta Macro-F1 vs Full (95% CI) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Full CRIBLE | 0.647 | 0.617 | 0.657 | 0.667 | 0.754 | 0.551 | - |
| - Explicit Status | 0.651 | 0.612 | 0.645 | 0.660 | 0.747 | 0.526 | -0.013 [-0.071, 0.042] |
| - Alternative Enumeration | 0.647 | 0.617 | 0.650 | 0.648 | 0.739 | 0.562 | -0.007 [-0.057, 0.042] |
| - Gricean Cues | 0.618 | 0.601 | 0.633 | 0.609 | 0.703 | 0.586 | -0.025 [-0.076, 0.027] |

## Paired Component Deltas

All differences are ablation minus Full CRIBLE.

| Ablation | Accuracy delta | Balanced-accuracy delta | Macro-F1 delta | PC F1 delta | II F1 delta | NUI F1 delta |
|---|---:|---:|---:|---:|---:|---:|
| - Explicit Status | 0.004 [-0.053, 0.056] | -0.005 [-0.059, 0.044] | -0.013 [-0.071, 0.042] | -0.006 [-0.082, 0.062] | -0.007 [-0.067, 0.044] | -0.025 [-0.144, 0.087] |
| - Alternative Enumeration | 0.000 [-0.040, 0.042] | 0.000 [-0.041, 0.040] | -0.007 [-0.057, 0.042] | -0.019 [-0.069, 0.034] | -0.015 [-0.057, 0.024] | 0.011 [-0.093, 0.109] |
| - Gricean Cues | -0.029 [-0.075, 0.017] | -0.016 [-0.060, 0.026] | -0.025 [-0.076, 0.027] | -0.058 [-0.116, -0.003] | -0.051 [-0.105, -0.003] | 0.035 [-0.071, 0.149] |

## Format Audit

| Condition | Parsed directly | Explicit-label recovery | Unrecovered truncation |
|---|---:|---:|---:|
| Full CRIBLE | 238 | 0 | 0 |
| - Explicit Status | 231 | 4 | 3 |
| - Alternative Enumeration | 227 | 7 | 4 |
| - Gricean Cues | 232 | 2 | 4 |

## Complete-Case Sensitivity

This sensitivity analysis uses the 229 items with a valid or explicitly recoverable label in all four conditions; all 47 clusters remain represented.

| Condition | Acc. | Bal. Acc. | Macro-F1 | Delta Macro-F1 vs Full (95% CI) |
|---|---:|---:|---:|---:|
| Full CRIBLE | 0.664 | 0.625 | 0.672 | - |
| - Explicit Status | 0.672 | 0.625 | 0.659 | -0.012 [-0.070, 0.042] |
| - Alternative Enumeration | 0.668 | 0.631 | 0.668 | -0.004 [-0.054, 0.045] |
| - Gricean Cues | 0.638 | 0.616 | 0.648 | -0.023 [-0.078, 0.029] |
