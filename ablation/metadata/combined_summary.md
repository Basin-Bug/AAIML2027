# Matched Component Ablation Across Generators

The three ablations preserve the Full CRIBLE six-section output schema and
remove only the prespecified reasoning scaffold. Results use 238 items, 47
source-passage clusters, and 5,000 paired cluster-bootstrap replicates. Deltas
are ablation minus Full.

## Macro-F1

| Ablation | Qwen delta (95% CI) | GPT delta (95% CI) |
|---|---:|---:|
| - Explicit Status | -.013 [-.071, .042] | +.048 [-.017, .113] |
| - Alternative Enumeration | -.007 [-.057, .042] | -.019 [-.073, .032] |
| - Gricean Cues | -.025 [-.076, .027] | +.039 [-.018, .094] |

No overall Macro-F1 contrast excludes zero for either generator. Explicit
Alternative Enumeration has the only directionally consistent effect, but its
small negative deltas are not statistically reliable.

## Class-Specific Pattern

- For Qwen, removing Gricean Cues reduced PC F1 by -.058 [-.116, -.003] and II
  F1 by -.051 [-.105, -.003], while its NUI change was positive but uncertain.
- For GPT, removing Gricean Cues reduced PC F1 by -.056 [-.147, .030] but
  increased NUI F1 by +.166 [.071, .268].
- For GPT, removing Explicit Status increased NUI F1 by +.128 [.031, .235],
  producing a positive but uncertain overall Macro-F1 change.
- Removing Alternative Enumeration did not yield a reliable NUI loss for either
  generator.

The matched evidence therefore does not support a simple additive account in
which every explicit scaffold independently improves overall diagnosis. The
clearest replicated directional pattern is that Gricean Cues favor PC relative
to NUI; for Qwen they also support II, whereas for GPT they appear to constrain
NUI recognition. These are generator-dependent boundary trade-offs rather than
uniform component gains.

## GPT Full Provenance Repair

The historical `res/ans3-gpt-v2-final.json` contained 238 rows but only 207
unique item IDs because the 52 PC reruns had been appended incorrectly. The
paired analysis uses `res/ans3-gpt-v2-final-keyed.json`, reconstructed by
matching all 52 reruns to the original Full rows using exact context plus user
utterance and replacing only model-output fields. The reconstruction has 238
unique items and preserves the previously reported GPT Full point estimates:
accuracy .685 and Macro-F1 .686.
