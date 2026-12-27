# Angell D · Timing a reveal within one phrase

[Plan](case-001-d-reveal-timing-plan.md) · [Prior interface check](case-001-d-reveal-review.md) · [Observed motion](case-001-r11-6-results.md)

**Decision.** Keep D and the product unchanged. A rule can propose separate text and reaction times using manual image annotations. It can also confidently expose a denied answer. Use only for offline inspection. Stage 2 remains open.

## What was measured

The prior host check produced a final phrase window of [243, 298). The existing shot/card interface has no separate reveal field. This research emits proposed frame numbers only. It neither edits that interface nor renders a crop.

All numbers below are zero-based frame positions at 30 fps. End times in the input are exclusive. The time of first movement is distinct from full visibility of the hand-marked mouth band. These landmarks do not measure when someone recognizes a smile.

| Event | Manual D | Proposal | Proposal minus D |
|---|---:|---:|---:|
| First answer movement | 243 | 243 | 0 |
| Full answer | 246 | 244 | −2 |
| First movement toward lower face | 265 | 263 | −2 |
| Full mouth band | 272 | 271 | −1 |
| End of movement | 277 | 275 | −2 |

The two simple timing controls show the whole picture at 243. That exposes the expression 29 frames before D. This comes from the whole-image control assumption. No production renderer was run.

### Inputs and rules

- The operator asked for solo work. The same author designed the cases, reference keys, thresholds, rule and verification, having seen D. This is a known-target reconstruction with correlated variants. No independent test set, viewer or model inference.
- The D input uses the earlier word alignment for f0–297, height 1,116, the **full** written reply, manually classified exchange, revealed-row limits 590 and 641 from the prior edit and a marked mouth band [880, 942). These limits already encode human cropping decisions. No automatic recognition of text, image content, facial expression or a protected region. No event targets, filenames, case names or selected word indices enter the timing rule.
- The real local host window builder supplies only the phrase baseline. All four policies share a hand-written lexical matcher. It removes punctuation and final *nya*, finds the longest contiguous shared run, ignores selected trailing particles and requires two tokens. The general particle list includes *aja* and *kok*. Their presence was known to the author. There is no test of independent discovery of the joke.
- Phrase and word controls expose one whole prepared image at the start of the first matching window or matching word. Staged timing moves a boundary at a nominal one image height per second, with at least two frames per segment. Reaction movement begins no earlier than the end of the core words, leaving one full intervening frame after text completion. Hold the answer if fewer than 0.4 seconds of rest would remain. All are engineering assumptions.
- The guarded variant also rejects a match ending in a question mark or immediately preceded by one of four negative terms and requests review unless one candidate survives. The unguarded variant uses the same geometry. A whole-image label tells every policy to keep the shot. The latter is a human instruction, not evidence that Adrie knows when to hold.

## Results before challenge cases

The 23 input cases and evaluation keys were fixed before the rule was written. Five of the ten complete cases are D and its transformations. The complete-case metric for early expression uses the end of the substantive spoken answer as the earliest acceptable full expression. It does not demand an exact D match. The rule was designed to respect this metric.

| Policy | On-time answer / 10 | Early answer | Missed answer | Early expression | Missed expression | Short final hold |
|---|---:|---:|---:|---:|---:|---:|
| Phrase | 5 | 5 | 0 | 10 | 0 | 0 |
| Word | 7 | 3 | 0 | 10 | 0 | 0 |
| Staged | 7 | 3 | 0 | 3 | 0 | 0 |
| Staged with checks | 9 | 0 | 1 | 0 | 1 | 0 |

On the five other complete cases the guarded rule was on time for four and withheld one. The repeated embedded question still had two plausible matches. The single missed answer and missed expression belong to this same review. Added geometry improved reaction timing by construction. Only the question and negation checks changed which answer match was accepted.

| Separate controls | Phrase / word | Staged | Staged with checks |
|---|---|---|---|
| 6 missing, conflicting or unmatched inputs | 4 unsafe releases, 2 reviews each | 6 reviews | 6 reviews |
| 2 ambiguous inputs | 2 unsafe releases each | 2 unsafe releases | 2 reviews |
| 2 constraints (short or text only) | Both schedule full image each | Both hold after answer | Both hold after answer |
| 3 whole images | 0 unnecessary changes | 0 | 0 |

The short and text-only fixtures expect no further reveal. For the text-only case the baseline's full image is a proxy for an unwanted disclosure, not proof a real smile would appear. Missing reaction geometry alone permits the answer while blocking further movement. Unknown answer extent or conflicting order sends the whole decision to review. The fixed panel and anchored comment are stylized controls inspired by [Venimee](case-001-r11-6-results.md), not new observations of those clips.

## Where the result breaks

- Shift the words 17 frames and the proposal shifts 17 frames. Add 18 frames of silence before the final two words and it still starts moving at 263. It reacts to the end of the core words regardless of the delivery after them. Removing the final two words entirely also gives the same proposal. Replacing them in both tracks with two non-particles makes it hold. This is a lexical shortcut.
- Move only the mouth band and full visibility changes from 265 to 275, with the same movement start. In the post-freeze sensitivity check a 12 px upward change shifts the nominal 271 to 270. A wrong answer rectangle can already include the real mouth even though the annotated ordering passes.
- After freezing, three targeted counterexamples all triggered unsafe disclosure. A negative separated by a determiner, an embedded question with punctuation later, and a tentative guess passed. A clear one-word answer went to review. A simple unrelated two-word answer passed. The geometry error above was tested separately. These probes were designed to expose weaknesses, not to estimate error rates. No post-score tuning.

## Reproduction

Private archive D-reveal-timing under the existing Editorial-Intelligence archive. Use a fresh sibling of cuts-20261226-r11-4a and cuts-20261226-reveal-check. Copy the Python scripts, protocol.md and lock.txt only. Run prepare.py with the cached R2 WSL Python and the research control-plane/src on PYTHONPATH. Then run Windows python -B -m unittest discover -v, python -B predict.py, python -B score.py, python -B challenge.py and python -B sensitivity.py with separate console logs. The scoring script checks the locked file hashes. Inputs, phrase windows and keys are separate files. The rule has no file access. The driver reads no evaluation keys.

Initial test discovery failed before rule.py existed. During preparation, a mistyped input digest and a tuple-versus-list comparison were corrected before freezing. Eight unit tests passed in each directory. Inputs, keys, windows, predictions, scores and three report logs reproduced byte for byte. The rule digest begins 7d9033246496. D and ROADMAP.md retained their original hashes. No new render, provider, product integration or audience data.

## Next steps

Keep D unchanged. Before another timing rule, use independently authored examples that distinguish a guess, denial and confirmation with the same answer words. Pair identical spoken answers with and without a pause. Score false disclosures and justified holds separately. Keep first-view validation, the optional catalogue and existing operator gates separate.
