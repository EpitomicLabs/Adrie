# D and E · Caption arrivals and hand movement

[Review](case-001-d-visual-load-review.md) · [Claim timing](case-001-d-claim-timing-results.md) · 2026-12-26

Retain D as the operator preference. There is no evidence here that E's early line caused the preference. E offers an earlier opportunity to read but also introduces more words at the cut. Both edits cue the line again or for the first time during a near-face gesture. No gaze or legibility measurement.

## What changes

At 30 fps over frames 450–553, D opens with three caption words and adds four at 500. E opens with all seven. The month becomes yellow at 472 in both. D introduces the gold lower line at 500 while E changes its existing line from cream to gold. Both move it upward from the same position. The four words are available for 54 frames in D and 104 in E. Visible words summed over frames are 528 and 728 respectively, excluding the credit. The only extra exposure is four words for 50 frames. This is not a reading burden score. See [R11.9](case-001-r11-9-review.md) for the lossless patch and small viewing-copy differences after 499.

The aligned narration occupies 78 of 104 frames, including 40 for the lower line. At 500 the name is still being spoken. The lower phrase starts at 503 and its verb at 511. In the first twelve frames from 500, ten carry voice, eight carry lower-line speech and nine combine voice with the nominal hand cue. Speech can reinforce reading as well as compete with it. No added reaction occurs here. The [D reaction](case-001-r11-8b-results.md) starts at 161. [Prior audio flags](case-001-r11-7-results.md) at 472 on narration alone cannot establish an effect.

## Timing sensitivity

Apply the [V3 shift](case-001-r11-4b-results.md) of +12 to the [narrow hand-near-face intervals](case-001-r11-3a-perception.md), retaining the nested hair interval. After merging and clipping, the nominal union is 488–510 and 539–553 inclusive. A nearby hand does not imply that the caption is covered. Frames 450–461 have no predecessor in this mapping. The full shot contains 38 mapped near-face frames, 27 also with speech, plus 12 unobserved frames. With ±2 boundary variation the mapped count is 32–44, with ±6 it is 20–56. Including unobserved frames allows maxima of 56 and 68.

Each row starts a hypothetical inspection. All entries count frames overlapping the hand annotation, without adding overlapping windows together. No observed reading durations.

| Start | 6 frames | 12 | 24 | 45 |
|---|---:|---:|---:|---:|
| 450, E lower line or either cut | unknown 6 | unknown 12 | 0 known + 12 unknown | 7 known + 12 unknown |
| 462, first fully mapped start | 0 | 0 | 0 | 19 |
| 472, month accent | 0 | 0 | 8 | 23 |
| 488, delayed E look | 6 | 12 | 23 | 23 |
| 500, D onset or E revisit | 6 | 11 | 11 | 17 |

For the first six frames at 500, even the ±6 envelope gives 5–6. The first six at 472 stay at zero. With a 24-frame window the overlap at 472 is 6–10 under ±2 and 2–14 under ±6. At 500 it is 9–13 and 5–17. A look at 488 instead gives 23 nominal, with 11–24 under ±6. Early availability alone cannot determine the direction. A first E look at 500 yields exactly the D overlap. Repeated viewing of the same line may have a different cost. The program does not estimate this.

## Venimee controls

These are qualitative comparisons from [type](case-001-r11-5-results.md), [motion](case-001-r11-6-results.md) and [sound](case-001-r11-7-results.md). No reference is a calibrated attention label.

| Reference | Observation | Implication for this comparison |
|---|---|---|
| Planet | Comment stays anchored across 589→590 | A large image change can preserve the reading target. |
| Cosplay | Header holds across changing examples at 1176–1240 | Existing words and new words have different roles. |
| Shoes | Step panel stays fixed at 560–590 | A stable number deserves reading time even during speech. |
| Mundur | Body steps back after caption exit at 230–270 | Action can follow reading. No general delay follows. |
| Punch | Same toy moves while color drains at 185–214 | A color change can alter emphasis without adding words. |
| Evac | Cash moves toward a stable safe at 620–680 | Movement itself can suggest a relation. Avoid inferring appointment from clothing. |
| Meal | Currency shifts slightly at 357–380 | Small movements and large object changes should not get equal weight by default. |
| CEO | Portrait overlaps title near 30–38 | Spatial overlap merits direct inspection. Simultaneity alone is weaker evidence. |

## Reproduction and limits

Private D-visual-load archive. The author manually selected cues, timings, source mapping and windows. Source words checked against R11.4A work/pack/words.txt. The script counts whitespace tokens, intersections and interval bounds. It checks all boundary corners for 205 windows at three tolerances. These are dependent scenarios. No new tracking, render, audio, viewer, automated semantic detection or independent replication.

Ten of thirteen tests failed against an empty baseline. An initial integration check compared “Agustus,” with the punctuation-free alignment token. Normalizing trailing punctuation fixed that check before scoring. Locked annotations, protocol and tests stayed unchanged. In two empty work copies use annotations.json, protocol.md, lock.txt, test_load.py and load.py. Run python -B -m unittest discover -v then python -B -X utf8 load.py. All thirteen tests passed twice. Summaries and report.json matched byte for byte. Report SHA-256 104ad47b07a66a8fbd225a3bf4662d2bc12d5f7da73282c675f4c30f19068183.

## Next steps

Retain D and preserve E. Return to Reviewer with Stage 2 open. No further timing rule or render recommended from these overlaps. The next discriminating evidence is independent first-view recall using the existing neutral protocol, with separate authorization for contact or sharing. Keep August, school location, and actual reading unresolved. Keep Myinstants parked. Each media, provider, source, import, product, commit, push, PR, merge, deployment and publication gate remains separate.
