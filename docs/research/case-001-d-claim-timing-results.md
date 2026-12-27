# Angell D and E · When does the explanation arrive?

[Review and plan](case-001-d-claim-timing-review.md) · 2026-12-26 · Offline diagnostic

**Retain D.** E supplies the relationship earlier. D was preferred by the operator. No independent first viewing establishes what either edit communicates. The reason for the preference is unknown. This comparison uses existing records only.

## The August cut

At 30 fps the portrait still carries the role at 449. In both edits the month appears at 450, turns yellow at 472 and leaves at 554. In D the opening “Sejak Agustus, Angell” has no predicate for 50 frames. In E “sudah menyebut jabatan itu” is already present in cream. Both turn that line gold at 500. See [R11.9](case-001-r11-9-review.md) for the actual patch and viewing-copy encoding differences.

| Frame | D text | E text | Shared narration |
|---|---|---|---|
| 449 | Portrait role | Same | Silence |
| 450 | Date and name | Full sentence | Silence |
| 460 | Same | Same | Sejak starts |
| 472–499 | Accented month without predicate | Accented month with predicate | Agustus starts at 472, Angell at 495 |
| 500 | Full sentence | Full sentence | Name still in progress |
| 503 | Full sentence | Same | sudah starts |
| 511 | Full sentence | Same | menyebut starts |
| 524 | Full sentence | Same | Verb ended, object still ahead |
| 548–553 | Full sentence | Same | jabatan itu finished |
| 554 | Next question | Same | Silence |

Thus D has 28 frames (0.93 s) of accented month before the explanatory line. E offers 22 frames (0.73 s) of full text before accent. Ignoring text, the verb begins 39 frames after accent and the complete spoken clause ends 76 frames after accent in both. The last six frames before the next caption follow the spoken object. The full-clause rule is conservative. A listener might infer the relation sooner. Neither version establishes when Angell took office. Waiting longer cannot supply that missing fact.

## Controls and tradeoffs

- The narrator's guess at 85 follows the written response opening at 82. These are different voices in the story. An invitation to guess can work before its resolution. Making the guess an asserted role has no support. The precise completion of the first written response is unknown.
- The written admission is fully exposed by 246. The spoken role ends at boundary 263. The printed SD label is fully opaque at 341, 32 frames before the underline starts and 52 before spoken SD ends. These landmarks concern attributed words and printed text, never certification of a job.
- The question spans 554–594. It disappears exactly as the education topic appears at 595. The spoken question ends at boundary 588 and the next phrase begins at 597. The model carries the question across that gap. Explicitly withholding that context changes the topic decision to review by design. A village school location is unsupported throughout. The location probe uses 619, the onset of the spoken word desa, while the text already appears at 595.
- The rights line precedes the accent by 21 frames. Its surrounding topic also comes from the prior line. [R11.5 observations and C override](case-001-r11-5-results.md) establish these visual times. Earlier V3 color settings do not apply to D.
- Venimee's Planet keeps the same comment visible over a change of background. That illustrates continuity of a referent. Keeping a December source date over August footage could create a new conflation here. An unresolved question, a source reference and a factual claim need different checks.

## Reproducible comparison

The author supplied meanings, speaker assignments, context, timing, support spans and editorial keys. The program compares availability at a given frame. No automatic transcription, attribution, fact extraction, reading detection or inference of confusion. It sees planned future spans to distinguish wait from review. It only credits complete evidence at or before the probe, except an explicitly marked setup can begin on onset. History at 554 retains earlier evidence after text leaves. No memory decay model.

The 60 rows cover ten probes per edit and three channel settings. Only the combined channel has a key. Nine shared probes count once, plus two distinct August probes. Negative probes test hypothetical interpretations. They are not claims added to the video.

| Policy | Matches / 11 | False permissions | Needless holds |
|---|---:|---:|---:|
| Always allow at proposed cue | 7 | 4 | 0 |
| Require one completed channel | 10 | 0 | 1 |
| Permit setup onset, require factual support | 11 | 0 | 0 |

The four are a premature D emphasis under the chosen criterion plus the factual guess, appointment and location. The only recovered hold is the first guess. The same author designed both the key and the input roles. The perfect fit tests implementation consistency only. It cannot rank D against E. The strict rule would favor E on availability while overlooking the extra reading during moving hands. Text-only and combined change only on the month. Audio-only results are identical. None measure how quickly a viewer reads.

## Verification

Private archive D-claim-timing. Inputs and labels locked separately before evaluation. Source timings from R11.4A work/pack/words.txt converted from inclusive word ends, cross-checked with D-scope opening inputs, R11.5, and the R11.9 overrides. Eight of eleven tests failed on the immediate baseline. Eleven passed twice. In an empty directory copy timing.py, test_timing.py, cues.json, keys.json, protocol.md and lock.txt. Run python -B -m unittest discover -v and python -B -X utf8 timing.py. Exclusive report.json matched byte for byte across directories, SHA-256 391f2c546833c45aee8e16571562fa9fb2de1c2c3d1f55a60f406e6feae31ebd. D, E, D-scope locks and roadmap verified. No media change or viewer contact.

## Next steps

Return to Reviewer. Retain Angell D, preserve E and keep Stage 2 open. Before another timing rule, compare completeness with visual load at the August transition using existing evidence. Keep independent first-view recall of dates and location pending. Leave Myinstants parked. Viewer contact, media, sources, providers, imports, product changes, commit, push, PR, merge, deployment and publication each require separate approval.
