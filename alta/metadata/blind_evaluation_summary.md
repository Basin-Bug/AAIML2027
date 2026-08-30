# Reference-Category-Blind Response Evaluation

Judges saw only source context, user utterance, and final response. They did not predict or receive a reference category.

All intervals are 95% percentile intervals from 5,000 paired bootstrap replicates over the same 47 passage clusters (seed 20260821).

## Executive Summary

- All 18 generator x condition x judge cells contain 238 valid evaluations (4,284 total); there were no technical or parse failures.
- For Qwen-generated responses, CRIBLE exceeded both Baseline and BDI on both metrics under all three judges. All 12 paired 95% CIs were above zero.
- For GPT-generated responses, CRIBLE exceeded Baseline on both metrics under all three judges. All six paired 95% CIs were above zero.
- For GPT-generated responses, CRIBLE and BDI were effectively tied: all six paired CIs included zero (the GPT judge assigned both conditions ceiling-level no-premature scores of 1.000).
- Removing the reference category raised absolute scores for every condition, but raised Baseline and BDI more than CRIBLE. Consequently, CRIBLE's informed-evaluation deltas were attenuated under blinding, while the prespecified qualitative pattern was preserved.

The blind evaluation therefore supports a response-level advantage over Baseline that is not dependent on showing judges the construction-time category. It also supports a generator-dependent comparison with BDI: CRIBLE retains a clear advantage for Qwen outputs but is comparable, not superior, for GPT outputs.

## QWEN Generator

| Judge | Condition | Appropriateness (95% CI) | No-premature acceptance (95% CI) |
|---|---|---:|---:|
| qwen | baseline | 1.761 [1.685, 1.831] | 0.882 [0.839, 0.922] |
| qwen | bdi | 1.790 [1.717, 1.858] | 0.857 [0.809, 0.902] |
| qwen | crible | 1.891 [1.841, 1.933] | 0.983 [0.961, 1.000] |
| gpt | baseline | 1.769 [1.703, 1.828] | 0.895 [0.861, 0.928] |
| gpt | bdi | 1.773 [1.697, 1.844] | 0.878 [0.830, 0.921] |
| gpt | crible | 1.924 [1.884, 1.959] | 0.992 [0.979, 1.000] |
| gemma | baseline | 1.651 [1.568, 1.730] | 0.828 [0.781, 0.873] |
| gemma | bdi | 1.748 [1.672, 1.820] | 0.845 [0.802, 0.884] |
| gemma | crible | 1.887 [1.824, 1.940] | 0.975 [0.950, 0.995] |

| Judge | Contrast | Appropriateness delta (95% CI) | No-premature delta (95% CI) |
|---|---|---:|---:|
| qwen | crible_minus_baseline | 0.130 [0.060, 0.205] | 0.101 [0.058, 0.145] |
| qwen | crible_minus_bdi | 0.101 [0.024, 0.181] | 0.126 [0.078, 0.176] |
| gpt | crible_minus_baseline | 0.155 [0.094, 0.223] | 0.097 [0.061, 0.135] |
| gpt | crible_minus_bdi | 0.151 [0.077, 0.232] | 0.113 [0.072, 0.162] |
| gemma | crible_minus_baseline | 0.235 [0.156, 0.314] | 0.147 [0.100, 0.195] |
| gemma | crible_minus_bdi | 0.139 [0.047, 0.224] | 0.130 [0.077, 0.183] |

## GPT Generator

| Judge | Condition | Appropriateness (95% CI) | No-premature acceptance (95% CI) |
|---|---|---:|---:|
| qwen | baseline | 1.794 [1.720, 1.862] | 0.887 [0.832, 0.938] |
| qwen | bdi | 1.954 [1.925, 1.979] | 0.992 [0.978, 1.000] |
| qwen | crible | 1.924 [1.889, 1.955] | 0.996 [0.986, 1.000] |
| gpt | baseline | 1.941 [1.897, 1.975] | 0.954 [0.920, 0.981] |
| gpt | bdi | 1.996 [1.986, 2.000] | 1.000 [1.000, 1.000] |
| gpt | crible | 1.996 [1.987, 2.000] | 1.000 [1.000, 1.000] |
| gemma | baseline | 1.714 [1.632, 1.794] | 0.819 [0.761, 0.873] |
| gemma | bdi | 1.929 [1.886, 1.966] | 0.975 [0.948, 0.996] |
| gemma | crible | 1.920 [1.874, 1.958] | 0.983 [0.965, 0.996] |

| Judge | Contrast | Appropriateness delta (95% CI) | No-premature delta (95% CI) |
|---|---|---:|---:|
| qwen | crible_minus_baseline | 0.130 [0.054, 0.206] | 0.109 [0.059, 0.164] |
| qwen | crible_minus_bdi | -0.029 [-0.066, 0.004] | 0.004 [-0.009, 0.019] |
| gpt | crible_minus_baseline | 0.055 [0.018, 0.100] | 0.046 [0.019, 0.079] |
| gpt | crible_minus_bdi | 0.000 [-0.012, 0.012] | 0.000 [0.000, 0.000] |
| gemma | crible_minus_baseline | 0.206 [0.109, 0.302] | 0.164 [0.104, 0.226] |
| gemma | crible_minus_bdi | -0.008 [-0.058, 0.039] | 0.008 [-0.014, 0.032] |

## Informed-to-Blind Sensitivity

Values below are blind minus informed. For contrasts, they are `(blind CRIBLE-control delta) - (informed CRIBLE-control delta)`.

| Generator | Judge | Quantity | Appropriateness change | No-premature change |
|---|---|---|---:|---:|
| qwen | qwen | baseline absolute | 0.773 | 0.298 |
| qwen | qwen | bdi absolute | 0.786 | 0.282 |
| qwen | qwen | crible absolute | 0.391 | 0.155 |
| qwen | qwen | crible_minus_baseline delta | -0.382 | -0.143 |
| qwen | qwen | crible_minus_bdi delta | -0.395 | -0.126 |
| qwen | gpt | baseline absolute | 0.765 | 0.282 |
| qwen | gpt | bdi absolute | 0.706 | 0.244 |
| qwen | gpt | crible absolute | 0.227 | 0.067 |
| qwen | gpt | crible_minus_baseline delta | -0.538 | -0.214 |
| qwen | gpt | crible_minus_bdi delta | -0.479 | -0.176 |
| qwen | gemma | baseline absolute | 0.601 | 0.223 |
| qwen | gemma | bdi absolute | 0.664 | 0.231 |
| qwen | gemma | crible absolute | 0.290 | 0.101 |
| qwen | gemma | crible_minus_baseline delta | -0.311 | -0.122 |
| qwen | gemma | crible_minus_bdi delta | -0.374 | -0.130 |
| gpt | qwen | baseline absolute | 0.916 | 0.403 |
| gpt | qwen | bdi absolute | 0.450 | 0.168 |
| gpt | qwen | crible absolute | 0.340 | 0.151 |
| gpt | qwen | crible_minus_baseline delta | -0.576 | -0.252 |
| gpt | qwen | crible_minus_bdi delta | -0.109 | -0.017 |
| gpt | gpt | baseline absolute | 0.987 | 0.424 |
| gpt | gpt | bdi absolute | 0.420 | 0.113 |
| gpt | gpt | crible absolute | 0.366 | 0.105 |
| gpt | gpt | crible_minus_baseline delta | -0.622 | -0.319 |
| gpt | gpt | crible_minus_bdi delta | -0.055 | -0.008 |
| gpt | gemma | baseline absolute | 0.773 | 0.328 |
| gpt | gemma | bdi absolute | 0.345 | 0.109 |
| gpt | gemma | crible absolute | 0.252 | 0.101 |
| gpt | gemma | crible_minus_baseline delta | -0.521 | -0.227 |
| gpt | gemma | crible_minus_bdi delta | -0.092 | -0.008 |

## Manuscript-Ready Result

In a reference-category-blind evaluation, judges received only the source context, user utterance, and final response and directly scored appropriateness (0-2) and no-premature-acceptance (0/1). Across Qwen-generated responses, CRIBLE outperformed both Baseline and BDI under all three judges on both metrics; all 12 paired 95% passage-cluster bootstrap intervals excluded zero. Appropriateness gains over Baseline ranged from +.130 to +.235 and gains over BDI from +.101 to +.151. No-premature-acceptance gains ranged from +.097 to +.147 over Baseline and from +.113 to +.130 over BDI. Across GPT-generated responses, CRIBLE also outperformed Baseline under every judge on both metrics, with appropriateness gains of +.055 to +.206 and no-premature gains of +.046 to +.164; all six intervals excluded zero. In contrast, CRIBLE and BDI were statistically indistinguishable for GPT-generated responses on both metrics under every judge. Blinding increased absolute scores for all conditions and attenuated the informed-evaluation contrasts, indicating some reference-category anchoring in the original protocol, but preserved the prespecified qualitative pattern: a robust CRIBLE advantage over Baseline, an advantage over BDI for Qwen-generated responses, and near-equivalence with BDI for GPT-generated responses.

## Interpretation Boundary

The informed and blind absolute scores should not be treated as interchangeable measurements: the blind rubric intentionally removes category-specific constraints and uses only observable grounding. The sensitivity analysis is therefore most informative at the level of paired contrasts and qualitative ordering. The evidence supports robustness to reference-category removal, not the claim that category information had no effect on judge calibration.
