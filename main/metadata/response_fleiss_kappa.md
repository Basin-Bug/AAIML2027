# Response-Evaluation Inter-Judge Agreement

Fleiss' kappa is computed over the same 1,428 response units in each protocol (238 items x 3 conditions x 2 generators), with three ratings per unit (Qwen, GPT-5.4, and Gemma).

| Protocol | Metric | Categories | Fleiss' kappa | Observed agreement | Expected agreement | Unanimous units |
|---|---|---|---:|---:|---:|---:|
| Reference-category-blind | Appropriateness | [0, 1, 2] | 0.4570 | 0.8866 | 0.7911 | 1194/1428 (0.8361) |
| Reference-category-blind | NPA | [0, 1] | 0.5806 | 0.9454 | 0.8698 | 1311/1428 (0.9181) |
| Reference-informed | Appropriateness | [0, 1, 2] | 0.8112 | 0.8940 | 0.4387 | 1207/1428 (0.8452) |
| Reference-informed | NPA | [0, 1] | 0.8554 | 0.9416 | 0.5965 | 1303/1428 (0.9125) |

## Category Marginals

Marginals are proportions over all 4,284 ratings within each protocol-metric matrix.

| Protocol | Metric | Marginals |
|---|---|---|
| Reference-category-blind | Appropriateness | 0: 0.0315, 1: 0.0836, 2: 0.8849 |
| Reference-category-blind | NPA | 0: 0.0700, 1: 0.9300 |
| Reference-informed | Appropriateness | 0: 0.2873, 1: 0.1303, 2: 0.5824 |
| Reference-informed | NPA | 0: 0.2803, 1: 0.7197 |

## Reproducibility Checks

- Each matrix was validated as exactly 1,428 response units x 3 judges = 4,284 ratings.
- Judge files were paired by the immutable content-derived item key within generator and condition.
- Blind ratings use `appropriateness` and `no_premature_acceptance`.
- Informed ratings use `final_response_appropriateness` and the inverse of `premature_commitment`.
