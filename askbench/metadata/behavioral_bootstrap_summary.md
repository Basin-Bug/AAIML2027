# AskBench Behavioral Bootstrap

Pure post-processing over repaired `askbench_detailed_results.json` files. No model inference is rerun.

Bootstrap resamples: `10000`; seed: `42`.

## Individual 95% CIs

| System | Subset | Accuracy | Coverage | Ask Rate | UNQ Rate | Score |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| plain | ask_mind | 0.2675  [0.2250, 0.3125] | 0.1000  [0.0725, 0.1300] | 0.0400  [0.0225, 0.0600] | 0.0000  [0.0000, 0.0000] | 0.3638  [0.3387, 0.3898] |
| plain | ask_overconfidence | 0.4925  [0.4425, 0.5400] | 0.1325  [0.1000, 0.1675] | 0.0075  [0.0000, 0.0175] | 0.0000  [0.0000, 0.0000] | 0.4860  [0.4568, 0.5150] |
| plain | combined | 0.3800  [0.3475, 0.4138] | 0.1163  [0.0950, 0.1388] | 0.0238  [0.0138, 0.0350] | 0.0000  [0.0000, 0.0000] | 0.4249  [0.4052, 0.4445] |
| weak | ask_mind | 0.3125  [0.2675, 0.3575] | 0.1275  [0.0975, 0.1600] | 0.0850  [0.0600, 0.1125] | 0.0025  [0.0000, 0.0075] | 0.3940  [0.3673, 0.4213] |
| weak | ask_overconfidence | 0.5200  [0.4725, 0.5675] | 0.1575  [0.1225, 0.1950] | 0.0200  [0.0075, 0.0350] | 0.0075  [0.0000, 0.0175] | 0.5058  [0.4765, 0.5350] |
| weak | combined | 0.4163  [0.3825, 0.4500] | 0.1425  [0.1187, 0.1675] | 0.0525  [0.0375, 0.0688] | 0.0050  [0.0013, 0.0100] | 0.4499  [0.4297, 0.4701] |
| fata | ask_mind | 0.3750  [0.3275, 0.4225] | 0.2625  [0.2200, 0.3050] | 0.4300  [0.3800, 0.4775] | 0.0000  [0.0000, 0.0000] | 0.4662  [0.4363, 0.4953] |
| fata | ask_overconfidence | 0.5050  [0.4575, 0.5525] | 0.2550  [0.2125, 0.3000] | 0.2900  [0.2450, 0.3350] | 0.0175  [0.0050, 0.0325] | 0.5255  [0.4950, 0.5560] |
| fata | combined | 0.4400  [0.4062, 0.4750] | 0.2587  [0.2288, 0.2900] | 0.3600  [0.3262, 0.3937] | 0.0088  [0.0025, 0.0150] | 0.4959  [0.4740, 0.5180] |
| crible | ask_mind | 0.3600  [0.3125, 0.4075] | 0.2500  [0.2075, 0.2950] | 0.3600  [0.3150, 0.4075] | 0.0125  [0.0025, 0.0250] | 0.4525  [0.4230, 0.4820] |
| crible | ask_overconfidence | 0.4350  [0.3850, 0.4850] | 0.1175  [0.0875, 0.1500] | 0.1850  [0.1475, 0.2225] | 0.0200  [0.0075, 0.0350] | 0.4487  [0.4200, 0.4773] |
| crible | combined | 0.3975  [0.3638, 0.4313] | 0.1837  [0.1575, 0.2112] | 0.2725  [0.2425, 0.3038] | 0.0163  [0.0088, 0.0262] | 0.4506  [0.4304, 0.4708] |
| strong | ask_mind | 0.4900  [0.4425, 0.5375] | 0.4100  [0.3625, 0.4575] | 0.8475  [0.8125, 0.8825] | 0.0200  [0.0075, 0.0350] | 0.5640  [0.5328, 0.5960] |
| strong | ask_overconfidence | 0.5200  [0.4700, 0.5700] | 0.2425  [0.2000, 0.2850] | 0.7650  [0.7225, 0.8050] | 0.0275  [0.0125, 0.0450] | 0.5272  [0.4980, 0.5580] |
| strong | combined | 0.5050  [0.4713, 0.5387] | 0.3262  [0.2938, 0.3575] | 0.8063  [0.7788, 0.8337] | 0.0238  [0.0138, 0.0350] | 0.5456  [0.5239, 0.5676] |

## Paired Differences

Diff is `left system - right system` on the same resampled examples.

| Comparison | Subset | Metric | Diff | 95% CI | P(diff <= 0) | Two-sided p |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| crible_minus_plain | ask_mind | accuracy | 0.0926 | [0.0450, 0.1400] | 0.0000 | 0.0000 |
| crible_minus_plain | ask_mind | coverage | 0.1503 | [0.1150, 0.1875] | 0.0000 | 0.0000 |
| crible_minus_plain | ask_mind | ask_rate | 0.3201 | [0.2750, 0.3650] | 0.0000 | 0.0000 |
| crible_minus_plain | ask_mind | unq_rate | 0.0124 | [0.0025, 0.0250] | 0.0061 | 0.0122 |
| crible_minus_plain | ask_mind | score | 0.0889 | [0.0590, 0.1195] | 0.0000 | 0.0000 |
| crible_minus_plain | ask_overconfidence | accuracy | -0.0575 | [-0.1000, -0.0150] | 0.9970 | 0.0082 |
| crible_minus_plain | ask_overconfidence | coverage | -0.0148 | [-0.0500, 0.0200] | 0.8202 | 0.4454 |
| crible_minus_plain | ask_overconfidence | ask_rate | 0.1778 | [0.1425, 0.2150] | 0.0000 | 0.0000 |
| crible_minus_plain | ask_overconfidence | unq_rate | 0.0201 | [0.0075, 0.0350] | 0.0004 | 0.0008 |
| crible_minus_plain | ask_overconfidence | score | -0.0372 | [-0.0627, -0.0120] | 0.9980 | 0.0040 |
| crible_minus_plain | combined | accuracy | 0.0176 | [-0.0138, 0.0500] | 0.1551 | 0.3102 |
| crible_minus_plain | combined | coverage | 0.0678 | [0.0425, 0.0950] | 0.0000 | 0.0000 |
| crible_minus_plain | combined | ask_rate | 0.2488 | [0.2188, 0.2787] | 0.0000 | 0.0000 |
| crible_minus_plain | combined | unq_rate | 0.0163 | [0.0088, 0.0262] | 0.0000 | 0.0000 |
| crible_minus_plain | combined | score | 0.0259 | [0.0062, 0.0461] | 0.0048 | 0.0096 |
| crible_minus_weak | ask_mind | accuracy | 0.0472 | [0.0000, 0.0950] | 0.0270 | 0.0540 |
| crible_minus_weak | ask_mind | coverage | 0.1224 | [0.0875, 0.1575] | 0.0000 | 0.0000 |
| crible_minus_weak | ask_mind | ask_rate | 0.2748 | [0.2325, 0.3200] | 0.0000 | 0.0000 |
| crible_minus_weak | ask_mind | unq_rate | 0.0100 | [0.0000, 0.0225] | 0.0626 | 0.1252 |
| crible_minus_weak | ask_mind | score | 0.0583 | [0.0295, 0.0870] | 0.0000 | 0.0000 |
| crible_minus_weak | ask_overconfidence | accuracy | -0.0848 | [-0.1300, -0.0400] | 0.9999 | 0.0002 |
| crible_minus_weak | ask_overconfidence | coverage | -0.0399 | [-0.0775, -0.0025] | 0.9838 | 0.0464 |
| crible_minus_weak | ask_overconfidence | ask_rate | 0.1648 | [0.1300, 0.2025] | 0.0000 | 0.0000 |
| crible_minus_weak | ask_overconfidence | unq_rate | 0.0124 | [0.0000, 0.0250] | 0.0328 | 0.0656 |
| crible_minus_weak | ask_overconfidence | score | -0.0569 | [-0.0847, -0.0287] | 0.9999 | 0.0002 |
| crible_minus_weak | combined | accuracy | -0.0189 | [-0.0513, 0.0137] | 0.8804 | 0.2646 |
| crible_minus_weak | combined | coverage | 0.0410 | [0.0138, 0.0675] | 0.0009 | 0.0018 |
| crible_minus_weak | combined | ask_rate | 0.2200 | [0.1913, 0.2488] | 0.0000 | 0.0000 |
| crible_minus_weak | combined | unq_rate | 0.0112 | [0.0025, 0.0200] | 0.0059 | 0.0118 |
| crible_minus_weak | combined | score | 0.0006 | [-0.0192, 0.0209] | 0.4780 | 0.9560 |
| crible_minus_fata | ask_mind | accuracy | -0.0148 | [-0.0675, 0.0400] | 0.7283 | 0.6016 |
| crible_minus_fata | ask_mind | coverage | -0.0126 | [-0.0575, 0.0325] | 0.7143 | 0.6438 |
| crible_minus_fata | ask_mind | ask_rate | -0.0702 | [-0.1250, -0.0150] | 0.9933 | 0.0164 |
| crible_minus_fata | ask_mind | unq_rate | 0.0124 | [0.0025, 0.0250] | 0.0061 | 0.0122 |
| crible_minus_fata | ask_mind | score | -0.0137 | [-0.0470, 0.0207] | 0.7940 | 0.4190 |
| crible_minus_fata | ask_overconfidence | accuracy | -0.0703 | [-0.1150, -0.0275] | 0.9996 | 0.0018 |
| crible_minus_fata | ask_overconfidence | coverage | -0.1372 | [-0.1825, -0.0925] | 1.0000 | 0.0000 |
| crible_minus_fata | ask_overconfidence | ask_rate | -0.1049 | [-0.1575, -0.0550] | 1.0000 | 0.0000 |
| crible_minus_fata | ask_overconfidence | unq_rate | 0.0027 | [-0.0125, 0.0200] | 0.4315 | 0.8630 |
| crible_minus_fata | ask_overconfidence | score | -0.0768 | [-0.1057, -0.0485] | 1.0000 | 0.0000 |
| crible_minus_fata | combined | accuracy | -0.0423 | [-0.0763, -0.0075] | 0.9934 | 0.0166 |
| crible_minus_fata | combined | coverage | -0.0750 | [-0.1075, -0.0425] | 1.0000 | 0.0000 |
| crible_minus_fata | combined | ask_rate | -0.0872 | [-0.1262, -0.0488] | 1.0000 | 0.0000 |
| crible_minus_fata | combined | unq_rate | 0.0076 | [-0.0025, 0.0175] | 0.0806 | 0.1612 |
| crible_minus_fata | combined | score | -0.0452 | [-0.0673, -0.0227] | 0.9999 | 0.0002 |
| crible_minus_strong | ask_mind | accuracy | -0.1303 | [-0.1850, -0.0750] | 1.0000 | 0.0000 |
| crible_minus_strong | ask_mind | coverage | -0.1598 | [-0.2100, -0.1075] | 1.0000 | 0.0000 |
| crible_minus_strong | ask_mind | ask_rate | -0.4875 | [-0.5375, -0.4375] | 1.0000 | 0.0000 |
| crible_minus_strong | ask_mind | unq_rate | -0.0075 | [-0.0200, 0.0025] | 0.9531 | 0.2470 |
| crible_minus_strong | ask_mind | score | -0.1116 | [-0.1470, -0.0760] | 1.0000 | 0.0000 |
| crible_minus_strong | ask_overconfidence | accuracy | -0.0852 | [-0.1325, -0.0375] | 0.9999 | 0.0004 |
| crible_minus_strong | ask_overconfidence | coverage | -0.1248 | [-0.1700, -0.0800] | 1.0000 | 0.0000 |
| crible_minus_strong | ask_overconfidence | ask_rate | -0.5796 | [-0.6300, -0.5275] | 1.0000 | 0.0000 |
| crible_minus_strong | ask_overconfidence | unq_rate | -0.0074 | [-0.0275, 0.0125] | 0.7997 | 0.5508 |
| crible_minus_strong | ask_overconfidence | score | -0.0786 | [-0.1075, -0.0490] | 1.0000 | 0.0000 |
| crible_minus_strong | combined | accuracy | -0.1076 | [-0.1437, -0.0713] | 1.0000 | 0.0000 |
| crible_minus_strong | combined | coverage | -0.1428 | [-0.1763, -0.1087] | 1.0000 | 0.0000 |
| crible_minus_strong | combined | ask_rate | -0.5339 | [-0.5700, -0.4987] | 1.0000 | 0.0000 |
| crible_minus_strong | combined | unq_rate | -0.0076 | [-0.0188, 0.0037] | 0.9216 | 0.2364 |
| crible_minus_strong | combined | score | -0.0951 | [-0.1185, -0.0722] | 1.0000 | 0.0000 |
| strong_minus_crible | ask_mind | accuracy | 0.1299 | [0.0750, 0.1850] | 0.0000 | 0.0000 |
| strong_minus_crible | ask_mind | coverage | 0.1600 | [0.1100, 0.2101] | 0.0000 | 0.0000 |
| strong_minus_crible | ask_mind | ask_rate | 0.4875 | [0.4375, 0.5375] | 0.0000 | 0.0000 |
| strong_minus_crible | ask_mind | unq_rate | 0.0075 | [-0.0025, 0.0200] | 0.1229 | 0.2458 |
| strong_minus_crible | ask_mind | score | 0.1115 | [0.0760, 0.1472] | 0.0000 | 0.0000 |
| strong_minus_crible | ask_overconfidence | accuracy | 0.0847 | [0.0375, 0.1325] | 0.0001 | 0.0002 |
| strong_minus_crible | ask_overconfidence | coverage | 0.1247 | [0.0800, 0.1700] | 0.0000 | 0.0000 |
| strong_minus_crible | ask_overconfidence | ask_rate | 0.5798 | [0.5275, 0.6300] | 0.0000 | 0.0000 |
| strong_minus_crible | ask_overconfidence | unq_rate | 0.0075 | [-0.0125, 0.0275] | 0.2636 | 0.5272 |
| strong_minus_crible | ask_overconfidence | score | 0.0783 | [0.0495, 0.1080] | 0.0000 | 0.0000 |
| strong_minus_crible | combined | accuracy | 0.1077 | [0.0725, 0.1437] | 0.0000 | 0.0000 |
| strong_minus_crible | combined | coverage | 0.1426 | [0.1088, 0.1763] | 0.0000 | 0.0000 |
| strong_minus_crible | combined | ask_rate | 0.5342 | [0.4975, 0.5712] | 0.0000 | 0.0000 |
| strong_minus_crible | combined | unq_rate | 0.0076 | [-0.0037, 0.0188] | 0.1179 | 0.2358 |
| strong_minus_crible | combined | score | 0.0951 | [0.0725, 0.1181] | 0.0000 | 0.0000 |

## Reading Notes

- CRIBLE should be compared primarily against Plain, Weak, and FATA.
- Strong is a high-intervention upper-bound baseline; its ask-rate difference is as important as its accuracy/coverage difference.
- `score` follows the AskBench implementation: `0.5*accuracy + 0.3*coverage + 0.2*(1-unq_rate)`.
