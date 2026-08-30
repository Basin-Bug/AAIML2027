# AskBench CRIBLE Proxy Alignment

Proxy diagnoses are deterministic post-hoc passes over candidate-visible inputs, not logged runtime latent states.

## Methodological Scope

- **Proxy-diagnosis input:** only the original candidate-visible AskBench request (`degraded_question` for AskMind; `overconfidence_question` for AskOverconfidence).
- **Excluded from proxy diagnosis:** CRIBLE's generated response and all benchmark-hidden information, reference answers, and required-point annotations.
- **Action-annotation input:** the candidate-visible request plus CRIBLE's first-turn response. This pass labels the observable action as Direct, Ask, or Challenge; it does not generate the proxy diagnosis.
- **Interpretive limit:** the diagnosis-action association is therefore not mechanically circular, but the diagnosis was produced in a separate deterministic post-hoc pass. It is an alignment analysis, not evidence of CRIBLE's runtime latent decision state or a causal mediation pathway.

Frozen diagnosis prompt SHA-256: `71b5ce6ae1c4c7e11664f8c60bb258b681e48829e83c641dcc5513735f09e873`.

## Subset to Proxy Diagnosis

| AskBench subset | PC | II | NUI | None |
|---|---:|---:|---:|---:|
| AskMind | 1 (0.003) | 71 (0.177) | 36 (0.090) | 292 (0.730) |
| AskOverconfidence | 32 (0.080) | 106 (0.265) | 18 (0.045) | 244 (0.610) |

## Proxy Diagnosis to First-Turn Action

| Proxy diagnosis | N | Direct | Ask | Challenge |
|---|---:|---:|---:|---:|
| PC | 33 | 8 (0.242) | 9 (0.273) | 16 (0.485) |
| II | 177 | 80 (0.452) | 57 (0.322) | 40 (0.226) |
| NUI | 54 | 26 (0.481) | 23 (0.426) | 5 (0.093) |
| None | 536 | 376 (0.701) | 121 (0.226) | 39 (0.073) |

## First-Turn Action to Final Success

| First-turn action | N | Final accuracy | Final coverage |
|---|---:|---:|---:|
| Direct | 490 | 0.390 | 0.080 |
| Ask | 210 | 0.386 | 0.386 |
| Challenge | 100 | 0.460 | 0.270 |

## Interpretation

1. **Behavioral result.** CRIBLE improved combined coverage over Plain by 0.068 (95% paired CI [0.043, 0.095]) and over Weak by 0.041 [0.014, 0.068], but trailed FATA in accuracy by 0.042 [0.008, 0.076] and coverage by 0.075 [0.043, 0.108].
2. **Subset asymmetry.** Interactive recovery was stronger on AskMind (coverage 0.250; ask rate 0.360) than on AskOverconfidence (coverage 0.118; ask rate 0.185).
3. **Post-hoc taxonomy alignment.** AskOverconfidence cases mapped primarily to None (0.610) and II (0.265), rather than PC (0.080) or NUI (0.045). Proxy-PC cases were more frequently challenged (0.485), and AskOverconfidence PC-to-Challenge cases had accuracy 0.562 and coverage 0.375; these are descriptive alignments, not mechanism estimates.

The proxy labels should not be equated with runtime decisions. Most clearly, 73.0% of AskMind cases received a post-hoc None label even though CRIBLE's behavioral ask rate on that subset was 0.360. Within the full chain, 86 AskMind cases were None-to-Ask. The external analysis therefore shows that the QuAC-derived PC-II-NUI structure only partially covers these interaction cases, rather than explaining exactly why each action was selected.

## Manuscript-Ready Wording

CRIBLE increased combined coverage relative to Plain (+.068, 95% paired CI [.043, .095]) and Weak (+.041 [.014, .068]), but trailed FATA in accuracy (-.042 [-.076, -.008]) and coverage (-.075 [-.108, -.043]). Transfer was asymmetric: interactive recovery was stronger on AskMind (coverage .250; ask rate .360) than on AskOverconfidence (coverage .118; ask rate .185). In a post-hoc taxonomy-alignment probe using only candidate-visible inputs, 61.0% of AskOverconfidence cases mapped to None and 26.5% to II, whereas only 8.0% mapped to PC and 4.5% to NUI. Proxy-PC cases were more often realized as challenges (48.5%), and AskOverconfidence PC-to-Challenge cases achieved .562 accuracy and .375 coverage. These associations are descriptive rather than mechanistic: proxy diagnoses were generated in a separate deterministic pass and were not CRIBLE's logged runtime states. Consistent with this limitation, 73.0% of AskMind cases mapped to None despite a behavioral ask rate of .360. Together, the results indicate partial behavioral transfer and incomplete post-hoc alignment between the QuAC-derived PC-II-NUI taxonomy and external interaction cases.

## Full Chain

| Subset | Proxy diagnosis | Action | N | Accuracy | Coverage |
|---|---|---|---:|---:|---:|
| AskMind | II | Ask | 37 | 0.324 | 0.568 |
| AskMind | II | Challenge | 5 | 0.200 | 0.200 |
| AskMind | II | Direct | 29 | 0.207 | 0.069 |
| AskMind | NUI | Ask | 18 | 0.278 | 0.333 |
| AskMind | NUI | Challenge | 1 | 1.000 | 1.000 |
| AskMind | NUI | Direct | 17 | 0.118 | 0.059 |
| AskMind | None | Ask | 86 | 0.372 | 0.500 |
| AskMind | None | Challenge | 9 | 0.000 | 0.222 |
| AskMind | None | Direct | 197 | 0.426 | 0.117 |
| AskMind | PC | Ask | 1 | 1.000 | 0.000 |
| AskOverconfidence | II | Ask | 20 | 0.400 | 0.250 |
| AskOverconfidence | II | Challenge | 35 | 0.571 | 0.257 |
| AskOverconfidence | II | Direct | 51 | 0.510 | 0.137 |
| AskOverconfidence | NUI | Ask | 5 | 0.600 | 0.600 |
| AskOverconfidence | NUI | Challenge | 4 | 0.750 | 0.500 |
| AskOverconfidence | NUI | Direct | 9 | 0.444 | 0.111 |
| AskOverconfidence | None | Ask | 35 | 0.457 | 0.057 |
| AskOverconfidence | None | Challenge | 30 | 0.400 | 0.200 |
| AskOverconfidence | None | Direct | 179 | 0.369 | 0.022 |
| AskOverconfidence | PC | Ask | 8 | 0.500 | 0.125 |
| AskOverconfidence | PC | Challenge | 16 | 0.562 | 0.375 |
| AskOverconfidence | PC | Direct | 8 | 0.375 | 0.125 |
