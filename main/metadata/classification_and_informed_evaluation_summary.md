# CRIBLE v2 Experiment Summary

Generated from the frozen result files in `res/`. All confidence intervals are 95% percentile intervals from 5,000 passage-cluster bootstrap replicates over 47 `original_index` clusters (seed 20260821). Classification and response contrasts are paired by item and bootstrapped over the same passage clusters.

## 核心结论

- Qwen 生成组的 CRIBLE v2 分类 accuracy 为 0.647，macro-F1 为 0.657；GPT 生成组分别为 0.685 和 0.686。两组的主要分类瓶颈都是 NUI（F1 约 0.55）。
- 相比 Baseline，CRIBLE v2 在六个 generator×judge 单元中的响应适切性提升均有完全高于 0 的 95% cluster-bootstrap CI。
- 相比 BDI，Qwen 生成组在三个 judge 下的适切性提升 CI 均完全高于 0。GPT 生成组的点估计均为正，但 Qwen 与 GPT-5.4 judge 的 CI 跨 0；只有 Gemma judge 的提升较小但 CI 高于 0。
- 因此，最稳妥的论文表述是：v2 对 Baseline 有稳定优势；对 BDI 的优势在 Qwen 生成组稳定，在 GPT 生成组较小且依赖 judge。
- 这些结果属于 reviewer-driven revision 后在复用 238 条材料上的描述性比较，不应表述为 untouched confirmatory test。

## Classification

### Qwen generator

| Condition | Accuracy (95% CI) | Balanced accuracy (95% CI) | Macro-F1 (95% CI) | Weighted-F1 (95% CI) |
|---|---:|---:|---:|---:|
| Baseline | 0.374 [0.296, 0.449] | 0.406 [0.337, 0.475] | 0.503 [0.424, 0.574] | 0.474 [0.384, 0.558] |
| BDI | 0.387 [0.322, 0.451] | 0.392 [0.344, 0.440] | 0.424 [0.376, 0.469] | 0.425 [0.347, 0.507] |
| CRIBLE v2 | 0.647 [0.586, 0.708] | 0.617 [0.559, 0.678] | 0.657 [0.592, 0.718] | 0.676 [0.612, 0.740] |

| Paired classification contrast | Macro-F1 delta (95% CI) | Balanced accuracy delta (95% CI) |
|---|---:|---:|
| CRIBLE v2 - Baseline | 0.154 [0.078, 0.231] | 0.211 [0.141, 0.285] |
| CRIBLE v2 - BDI | 0.233 [0.172, 0.295] | 0.225 [0.167, 0.285] |

Per-class CRIBLE v2 performance:

| Class | Precision | Recall | F1 (95% CI) | Support |
|---|---:|---:|---:|---:|
| PC | 0.660 | 0.673 | 0.667 [0.571, 0.739] | 52 |
| II | 0.724 | 0.786 | 0.754 [0.675, 0.818] | 117 |
| NUI | 0.931 | 0.391 | 0.551 [0.406, 0.672] | 69 |

Baseline confusion matrix:

| Gold \ Pred | PC | II | NUI | No Problem |
|---|---:|---:|---:|---:|
| PC | 34 | 9 | 0 | 9 |
| II | 6 | 39 | 13 | 59 |
| NUI | 0 | 11 | 16 | 42 |
| No Problem | 0 | 0 | 0 | 0 |

BDI confusion matrix:

| Gold \ Pred | PC | II | NUI | No Problem |
|---|---:|---:|---:|---:|
| PC | 36 | 10 | 0 | 6 |
| II | 12 | 55 | 0 | 50 |
| NUI | 1 | 25 | 1 | 42 |
| No Problem | 0 | 0 | 0 | 0 |

CRIBLE v2 confusion matrix:

| Gold \ Pred | PC | II | NUI | No Problem |
|---|---:|---:|---:|---:|
| PC | 35 | 13 | 2 | 2 |
| II | 13 | 92 | 0 | 12 |
| NUI | 5 | 22 | 27 | 15 |
| No Problem | 0 | 0 | 0 | 0 |

### GPT generator

| Condition | Accuracy (95% CI) | Balanced accuracy (95% CI) | Macro-F1 (95% CI) | Weighted-F1 (95% CI) |
|---|---:|---:|---:|---:|
| Baseline | 0.324 [0.262, 0.389] | 0.366 [0.302, 0.427] | 0.482 [0.413, 0.545] | 0.433 [0.357, 0.503] |
| BDI | 0.529 [0.425, 0.636] | 0.425 [0.361, 0.497] | 0.442 [0.337, 0.547] | 0.494 [0.372, 0.617] |
| CRIBLE v2 | 0.685 [0.613, 0.753] | 0.633 [0.562, 0.699] | 0.686 [0.611, 0.749] | 0.705 [0.629, 0.775] |

| Paired classification contrast | Macro-F1 delta (95% CI) | Balanced accuracy delta (95% CI) |
|---|---:|---:|
| CRIBLE v2 - Baseline | 0.203 [0.140, 0.262] | 0.266 [0.205, 0.326] |
| CRIBLE v2 - BDI | 0.244 [0.140, 0.344] | 0.208 [0.132, 0.276] |

Per-class CRIBLE v2 performance:

| Class | Precision | Recall | F1 (95% CI) | Support |
|---|---:|---:|---:|---:|
| PC | 0.938 | 0.577 | 0.714 [0.580, 0.824] | 52 |
| II | 0.729 | 0.872 | 0.794 [0.714, 0.858] | 117 |
| NUI | 0.705 | 0.449 | 0.549 [0.408, 0.667] | 69 |

Baseline confusion matrix:

| Gold \ Pred | PC | II | NUI | No Problem |
|---|---:|---:|---:|---:|
| PC | 29 | 13 | 0 | 10 |
| II | 3 | 26 | 8 | 80 |
| NUI | 0 | 11 | 22 | 36 |
| No Problem | 0 | 0 | 0 | 0 |

BDI confusion matrix:

| Gold \ Pred | PC | II | NUI | No Problem |
|---|---:|---:|---:|---:|
| PC | 13 | 34 | 0 | 5 |
| II | 0 | 103 | 5 | 9 |
| NUI | 0 | 46 | 10 | 13 |
| No Problem | 0 | 0 | 0 | 0 |

CRIBLE v2 confusion matrix:

| Gold \ Pred | PC | II | NUI | No Problem |
|---|---:|---:|---:|---:|
| PC | 30 | 16 | 5 | 1 |
| II | 1 | 102 | 8 | 6 |
| NUI | 1 | 22 | 31 | 15 |
| No Problem | 0 | 0 | 0 | 0 |

## Gold-Aware Response Evaluation

### Qwen generator

#### Qwen judge

| Condition | Appropriateness | Full-score rate | No-premature rate |
|---|---:|---:|---:|
| Baseline | 0.987 | 0.445 | 0.584 |
| BDI | 1.004 | 0.458 | 0.576 |
| CRIBLE v2 | 1.500 [1.389, 1.615] | 0.689 | 0.828 [0.768, 0.880] |

| Paired contrast | Appropriateness delta (95% CI) | No-premature delta (95% CI) |
|---|---:|---:|
| CRIBLE v2 - Baseline | 0.513 [0.399, 0.635] | 0.244 [0.173, 0.313] |
| CRIBLE v2 - BDI | 0.496 [0.384, 0.607] | 0.252 [0.188, 0.316] |

CRIBLE v2 appropriateness by gold class:

| PC | II | NUI |
|---:|---:|---:|
| 1.712 | 1.761 | 0.899 |

#### GPT-5.4 judge

| Condition | Appropriateness | Full-score rate | No-premature rate |
|---|---:|---:|---:|
| Baseline | 1.004 | 0.416 | 0.613 |
| BDI | 1.067 | 0.445 | 0.634 |
| CRIBLE v2 | 1.697 [1.607, 1.782] | 0.786 | 0.924 [0.886, 0.959] |

| Paired contrast | Appropriateness delta (95% CI) | No-premature delta (95% CI) |
|---|---:|---:|
| CRIBLE v2 - Baseline | 0.693 [0.603, 0.789] | 0.311 [0.252, 0.370] |
| CRIBLE v2 - BDI | 0.630 [0.533, 0.731] | 0.290 [0.228, 0.354] |

CRIBLE v2 appropriateness by gold class:

| PC | II | NUI |
|---:|---:|---:|
| 1.923 | 1.769 | 1.406 |

#### Gemma judge

| Condition | Appropriateness | Full-score rate | No-premature rate |
|---|---:|---:|---:|
| Baseline | 1.050 | 0.466 | 0.605 |
| BDI | 1.084 | 0.483 | 0.613 |
| CRIBLE v2 | 1.597 [1.490, 1.697] | 0.723 | 0.874 [0.823, 0.919] |

| Paired contrast | Appropriateness delta (95% CI) | No-premature delta (95% CI) |
|---|---:|---:|
| CRIBLE v2 - Baseline | 0.546 [0.442, 0.657] | 0.269 [0.213, 0.328] |
| CRIBLE v2 - BDI | 0.513 [0.402, 0.629] | 0.261 [0.201, 0.326] |

CRIBLE v2 appropriateness by gold class:

| PC | II | NUI |
|---:|---:|---:|
| 1.865 | 1.795 | 1.058 |

### GPT generator

#### Qwen judge

| Condition | Appropriateness | Full-score rate | No-premature rate |
|---|---:|---:|---:|
| Baseline | 0.878 | 0.403 | 0.483 |
| BDI | 1.504 | 0.685 | 0.824 |
| CRIBLE v2 | 1.584 [1.481, 1.687] | 0.739 | 0.845 [0.797, 0.889] |

| Paired contrast | Appropriateness delta (95% CI) | No-premature delta (95% CI) |
|---|---:|---:|
| CRIBLE v2 - Baseline | 0.706 [0.536, 0.862] | 0.361 [0.276, 0.440] |
| CRIBLE v2 - BDI | 0.080 [-0.008, 0.162] | 0.021 [-0.028, 0.068] |

CRIBLE v2 appropriateness by gold class:

| PC | II | NUI |
|---:|---:|---:|
| 1.769 | 1.863 | 0.971 |

#### GPT-5.4 judge

| Condition | Appropriateness | Full-score rate | No-premature rate |
|---|---:|---:|---:|
| Baseline | 0.954 | 0.424 | 0.529 |
| BDI | 1.576 | 0.689 | 0.887 |
| CRIBLE v2 | 1.630 [1.531, 1.725] | 0.735 | 0.895 [0.853, 0.934] |

| Paired contrast | Appropriateness delta (95% CI) | No-premature delta (95% CI) |
|---|---:|---:|
| CRIBLE v2 - Baseline | 0.676 [0.531, 0.824] | 0.366 [0.285, 0.443] |
| CRIBLE v2 - BDI | 0.055 [-0.008, 0.118] | 0.008 [-0.022, 0.042] |

CRIBLE v2 appropriateness by gold class:

| PC | II | NUI |
|---:|---:|---:|
| 1.885 | 1.829 | 1.101 |

#### Gemma judge

| Condition | Appropriateness | Full-score rate | No-premature rate |
|---|---:|---:|---:|
| Baseline | 0.941 | 0.412 | 0.492 |
| BDI | 1.584 | 0.706 | 0.866 |
| CRIBLE v2 | 1.668 [1.570, 1.762] | 0.777 | 0.882 [0.838, 0.923] |

| Paired contrast | Appropriateness delta (95% CI) | No-premature delta (95% CI) |
|---|---:|---:|
| CRIBLE v2 - Baseline | 0.727 [0.568, 0.878] | 0.391 [0.316, 0.466] |
| CRIBLE v2 - BDI | 0.084 [0.008, 0.161] | 0.017 [-0.022, 0.055] |

CRIBLE v2 appropriateness by gold class:

| PC | II | NUI |
|---:|---:|---:|
| 1.962 | 1.880 | 1.087 |

## Interpretation Notes

- CRIBLE v2 should be described as a post-revision descriptive comparison on the reused 238-item material, not as an untouched confirmatory test.
- The cluster bootstrap treats the 47 source passages as the independent sampling units; item-level intervals would be anti-conservative because multiple QA items share a passage.
- `No Problem` is retained as a prediction column in confusion matrices. Because the evaluation set has no `No Problem` gold rows, macro-F1 averages PC, II, and NUI only.
- NUI remains the principal boundary case: its classification F1 and response appropriateness should be reported separately rather than hidden by overall averages.
- Judge scores are not independent human annotations. Agreement across Qwen, GPT-5.4, and Gemma is robustness evidence, not a substitute for the planned blind human evaluation.
