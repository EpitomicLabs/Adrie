# R8.2B | Who actually claims the role?

[Roadmap](ROADMAP.md) · [Previous diagnostic](r8-2-results.md)

**Decision.** Keep automated comparisons off. Mentioning a job does not establish that the speaker holds it. Even an explicit self-description establishes what was said, not employment or appointment dates.

## Frozen study

The local protocol, cases, labels and evidence were frozen with the prior diagnostic and selected images before inference. Thirty sentences pair 15 patterns across P (Angell, manually summarized posts) and Q (Dina, a fictional illustrator). Both stories have four direct affirmative earlier claims and eleven reasons to withhold the graphic. The variants share syntax. The same author designed rules and evaluation. This is a controlled development set, not independent audience or creator evidence.

| Approach | Scope | Useful comparisons accepted | Unsupported accepted | Useful missed |
| --- | --- | ---: | ---: | ---: |
| R8.2 | P only | 3/4 | 8/11 | 1 |
| Source and language rules | P + Q | 8/8 | 0/22 | 0 |
| IndoBERT nearest example | P + Q | 5/8 | 0/22 | 3 |
| Require both | P + Q | 5/8 | 0/22 | 3 |

R8.2 is tied to P. It missed a paraphrase and accepted the wrong speaker, role, hearsay, ambiguous attribution, uncertainty, pronoun and two questions. The guard compares source identity, verified status, chronological order, month, role, subject, statement form and limited vocabulary. It reduced false comparisons from three to zero on the original six probes. Record order was reversed as a check.

IndoBERT used mean token vectors excluding special tokens and padding, normalized cosine and the nearest of two prior positive examples and six prior negative probes. No fine-tuning. It missed both literal positives and the synthetic aspect variation. Text alone cannot distinguish the missing-source case from its identical supported sentence. Do not infer source verification from the zero false positives. The combined test added no benefit here.

## Regression and counterexamples

The first guard blocked the original implicit reference at frame 270. The other 14 prior actions were unchanged in a replay that applied the guard only to existing comparisons. A separate context check restores the two eligible date comparisons when a single attributed subject and role from the adjacent scene are provided. It rejects missing, conflicting, stale and duplicate anchors. The anchor is manually supplied using the previous answer and cue boundary. No automatic speaker tracking was tested.

Six additional probes after scoring exposed **0/6** for the first guard. Three natural affirmative paraphrases were rejected. Three phrases about mentioning a role were accepted without saying whose role it was. In particular, “Angell menyebut peran kepala sekolah” does not mean “Angell menyebut jabatannya sebagai kepala sekolah.” The separate relation.py grammar now requires a self-role construction. It passed the six development regressions, 30 planned rows and prior explicit paraphrase after revision. The context and relation checks are separate experiments. No integrated or unseen result is claimed. Reasons are rule traces, not model-generated editorial explanations.

## Offline model check

The local mytools environment provided CPU PyTorch 2.12.1 and Transformers 5.12.1. Cached IndoBERT base P1 and CLIP ViT-B/32 safetensors used separate cached config revisions recorded in bert.json and clip.json. No missing model keys. CLIP used the vision projection only and the PIL processor. The unused text weights were ignored. Each of 16 previously localized patches ranked the matching reference above the other by cosine. These are crops of the same photograph at repeated poses with only two alternatives and no absent-class choice. This does not demonstrate open discovery or language grounding.

## Reproduction

Use %TEMP%/adrie-DhNarQlkwc5/r8-2b/R8-2B-verified.zip. The earlier review archive is superseded. Extract into a fresh sibling of r8-2 with earlier source folders and local model caches present. Keep all earlier files. From the extracted directory run:

```powershell
$py = "$HOME\.conda\envs\mytools\python.exe"
rtk proxy python -B lock.py
rtk proxy "$py" -B repeat.py
```

The fresh repeat regenerates challenge and revision outputs, runs unittest discovery and both local encoders, then runs gate.py, evaluate.py and context.py. Eleven tests passed. Nine parsed JSON outputs matched in r8-2b-verify-gwvzjono. All 37 locked hashes remained stable. The R7 cue file was consulted later for the context test and is outside the original lock. All 32 archive manifest entries verified. Archive SHA-256 a3f03e1e86e77ba47ac108712db46b38746e7b7fd5f8357c680f3f6de5446851. No product changes, downloads, audience tests or renders.

## Next steps

Review the language failures before style selection. Test new natural narration with independently supplied evidence and ambiguous speakers. Open work includes object discovery without crops, human playback, comprehension, sound and transfer. Audience contact, new capture, provider use, commit, push, PR, merge and deployment each require separate authorization.
