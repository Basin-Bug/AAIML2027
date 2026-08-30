# GPT Matched Component Ablation

Diagnosis-only matched ablation on 238 items from 47 source-passage clusters. Full CRIBLE is the frozen GPT control. Each ablation retains the six-section schema and changes only its prespecified reasoning scaffold. Intervals are 95% percentile intervals from 5,000 paired passage-cluster bootstrap replicates (seed 20260821).

For format handling, an invalid parse is recovered only when the raw output contains an explicit valid `Label:` line. Outputs truncated before a formal label remain invalid and count as errors in the primary analysis.

## Primary Results

| Condition | Acc. | Bal. Acc. | Macro-F1 | PC F1 | II F1 | NUI F1 | Delta Macro-F1 vs Full (95% CI) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Full CRIBLE | 0.685 | 0.633 | 0.686 | 0.714 | 0.794 | 0.549 | - |
| - Explicit Status | 0.723 | 0.699 | 0.733 | 0.742 | 0.782 | 0.676 | 0.048 [-0.017, 0.113] |
| - Alternative Enumeration | 0.685 | 0.616 | 0.666 | 0.659 | 0.785 | 0.554 | -0.019 [-0.073, 0.032] |
| - Gricean Cues | 0.735 | 0.684 | 0.725 | 0.659 | 0.802 | 0.714 | 0.039 [-0.018, 0.094] |

## Paired Component Deltas

All differences are ablation minus Full CRIBLE.

| Ablation | Accuracy delta | Balanced-accuracy delta | Macro-F1 delta | PC F1 delta | II F1 delta | NUI F1 delta |
|---|---:|---:|---:|---:|---:|---:|
| - Explicit Status | 0.038 [-0.022, 0.101] | 0.066 [0.004, 0.132] | 0.048 [-0.017, 0.113] | 0.027 [-0.080, 0.136] | -0.012 [-0.063, 0.040] | 0.128 [0.031, 0.235] |
| - Alternative Enumeration | 0.000 [-0.047, 0.044] | -0.017 [-0.069, 0.035] | -0.019 [-0.073, 0.032] | -0.056 [-0.144, 0.031] | -0.008 [-0.049, 0.034] | 0.006 [-0.113, 0.121] |
| - Gricean Cues | 0.050 [0.000, 0.102] | 0.051 [-0.005, 0.106] | 0.039 [-0.018, 0.094] | -0.056 [-0.147, 0.030] | 0.008 [-0.035, 0.055] | 0.166 [0.071, 0.268] |

## Format Audit

| Condition | Parsed directly | Explicit-label recovery | Unrecovered truncation |
|---|---:|---:|---:|
| Full CRIBLE | 238 | 0 | 0 |
| - Explicit Status | 238 | 0 | 0 |
| - Alternative Enumeration | 238 | 0 | 0 |
| - Gricean Cues | 238 | 0 | 0 |

## Complete-Case Sensitivity

This sensitivity analysis uses the 238 items with a valid or explicitly recoverable label in all four conditions; all 47 clusters remain represented.

| Condition | Acc. | Bal. Acc. | Macro-F1 | Delta Macro-F1 vs Full (95% CI) |
|---|---:|---:|---:|---:|
| Full CRIBLE | 0.685 | 0.633 | 0.686 | - |
| - Explicit Status | 0.723 | 0.699 | 0.733 | 0.048 [-0.017, 0.113] |
| - Alternative Enumeration | 0.685 | 0.616 | 0.666 | -0.019 [-0.073, 0.032] |
| - Gricean Cues | 0.735 | 0.684 | 0.725 | 0.039 [-0.018, 0.094] |
