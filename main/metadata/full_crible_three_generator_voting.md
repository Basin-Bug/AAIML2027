# Full CRIBLE Three-Generator Voting

All results use the same 238 items in 47 passage clusters. Gemini uses the clean minimal-thinking run. `Oracle` is descriptive headroom, not a deployable method.

## Main Results

| System | Accuracy | Macro-F1 | Balanced Acc. |
|---|---:|---:|---:|
| Qwen | 0.647 | 0.657 | 0.617 |
| GPT | 0.685 | 0.686 | 0.633 |
| Gemini | 0.622 | 0.648 | 0.591 |
| Majority abstain | 0.668 | 0.690 | 0.622 |
| Majority priority tiebreak | 0.681 | 0.696 | 0.637 |
| Oracle abstain | 0.811 | 0.867 | 0.777 |

## Vote Coverage

A strict two-of-three majority exists for **231/238 (97.1%)** items and is correct on **68.8%** of covered items. The remaining **7** items are all-different ties.

## Pairwise Prediction Agreement

| Pair | Exact agreement | Cohen's kappa |
|---|---:|---:|
| Qwen vs GPT | 0.681 | 0.487 |
| Qwen vs Gemini | 0.744 | 0.592 |
| GPT vs Gemini | 0.714 | 0.533 |

## Paired Cluster-Bootstrap Voting Deltas

Deltas are priority-tiebreak majority vote minus the individual generator. CIs use 5,000 paired resamples of 47 passage clusters (seed 42).

| Comparison | Delta Accuracy (95% CI) | Delta Macro-F1 (95% CI) | Delta Balanced Acc. (95% CI) |
|---|---:|---:|---:|
| Majority priority tiebreak minus Qwen | +0.034 [-0.004, +0.072] | +0.039 [-0.011, +0.084] | +0.020 [-0.021, +0.057] |
| Majority priority tiebreak minus GPT | -0.004 [-0.060, +0.045] | +0.011 [-0.051, +0.069] | +0.004 [-0.056, +0.060] |
| Majority priority tiebreak minus Gemini | +0.059 [+0.023, +0.097] | +0.048 [+0.010, +0.089] | +0.045 [+0.008, +0.086] |

## Interpretation

The strict-majority result is the cleanest voting statistic. The priority tiebreak is a sensitivity analysis because the priority was designed for diagnosis, not ensemble arbitration. Oracle performance only measures whether generator diversity leaves recoverable headroom.
