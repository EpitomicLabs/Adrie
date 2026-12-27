# Angell R11.6 | When does the smile become visible?

[Roadmap](ROADMAP.md) · [Current cut](case-001-r11-5-results.md) · [Eight source IDs](venimee-storytelling-comparison.md) · [Original plan](case-001-r11-4b-render-plan.md)

**Keep R11.5C.** The lower photograph starts to open on “aja”. The eyes and then the smile appear during that word. By “kok” the photograph is still. The line with the answer stays in place throughout. There is a reason for movement to stop before the last word. The viewer can see the expression and read the understatement together. That last sentence is a hypothesis. There was no new viewer or listening test.

## What moved in Angell

Zero-based frame numbers, inclusive ranges, 30 fps. The decoded boundary is the number of exposed rows in the 720 × 1280 image. The smile is in a second still photograph. The expression does not animate.

| Frame | Time | Visible boundary | Relation to the voice |
| --- | ---: | ---: | --- |
| 246–264 | 8.20–8.80 s | 641 px | Full answer already available. No lower face yet. |
| 265 | 8.833 s | 649 | “aja” starts. Eight new rows, no smile. |
| 270 | 9.000 s | 851 | Both eyes visible. |
| 271 | 9.033 s | 906 | The boundary crosses the mouth. Fastest step, 55 px. |
| 272 | 9.067 s | 959 | Entire mouth band visible, six frames before “kok”. |
| 277 | 9.233 s | 1,116 | Last eight rows. Motion stops. |
| 278–286 | 9.267–9.533 s | 1,116 | The word “kok” plays over a held image. |
| 287–297 | 9.567–9.900 s | 1,116 | Eleven more frames before the portrait arrives at 298. |

The complete expression is available for 26 frames before the cut. The completely open picture occupies 21 frames including its arrival. The first boundary movement, the visible expression and the completed movement are three different events. Extending the action to the last syllable would shorten the time available for the face.

The timing comes from the prior local narration alignment. I marked a lower eye boundary at row 830 and mouth band at 880–941 on the fully visible still. Varying the eye and mouth completion thresholds by ±12 px did not change frames 270 and 272. These are geometric landmarks, not estimates of recognition time. Two row detectors recovered the same 14 positions including the start. A separate text patch stayed fixed from 264 to 297. Nothing measured the viewer's gaze.

## Reference findings

Each row combines the first 61 frames of a local reel with a second, deliberately contrasting sample. The table reports local apparent scale or displacement. It cannot distinguish a camera move from a crop, layer animation or motion inside the source. The examples were chosen after prior inspection. They are correlated examples from one creator, not a population estimate.

| Reel | Opening, frames 0–60 | Other window and implication |
| --- | --- | --- |
| Mundur | Face patch grows 14.64%. Linear scale fits within 0.025 percentage points RMS. | 230–270, the body steps back after the caption leaves. The stair track failed at 235. Movement can deliver a joke after language stops. Angell's face is available earlier. |
| Punch | Toy patch shrinks 7.08%. Linear residual 0.011 pp. | 185–214, about 50 px rightward with nearly unchanged scale as color drains. One visual relationship can persist while its emotional framing changes. |
| Cosplay | Eye-region track failed at 34 as title elements accumulated. | 1176–1240, the header of the lower post stays anchored while the large example changes. Retain the words that explain the reaction. |
| Planet | Account patch shifts about 24 px right, scale change below 0.2%. | At 589→590 the planet changes to the Sun. A comment stays centered. A new background does not necessarily require the eye to find a new line. |
| Shoes | Talking face fails the rigidity check at 3. | 560–590, the steps panel stays fixed. Leave numbers available to read. A moving speaker is not a reliable zoom reference. |
| Evac | Face track stops at 58. No endpoint estimate. | 620–680, safe fixed to within a pixel by the fitted center, cash moves toward it. Movement expresses direction. Do not imply an unverified career progression in Angell. |
| Meal | Local facial patch shifts 171 px right, grows 7.08%. Linear residual 0.044 pp. Live motion complicates attribution. | 357–380, currency patch moves about 16 px left with nearly fixed scale. Different images can carry different amounts of motion. |
| CEO | Suit and hand track fails at 39. | 30–60, mixed foreground track fails at 31. A narrower portrait template moves rapidly and slows across 30–38. Its overlap with the title is a warning for Angell's long line. |

**The evidence does not support a single preferred easing curve.** In Mundur, Punch and Meal, the respective smoothstep residuals were 1.008, 0.486 and 0.472 pp. The linear alternatives fit these local scale paths more closely. Angell's formal portrait from 298 through 449 also grows close to linearly, 6.26% with 0.013 pp residual. Its template predicts about 6.29% over the same range. The opening eyes and the answer-region tracks have no measurable endpoint drift. A slow scale change and the quick uncovering of the smile serve different purposes.

### What the tracker missed

The first pass retained 11 of 19 complete tracks, including 8 of 16 reference tracks and all 3 Angell controls. A failure means the model could no longer support a single local transform. It does not establish an editorial cut or the absence of motion.

- Planet's initial card track broke at 590. Inside the card, the second method matched the previous frame at zero displacement with normalized correlation 0.9945. Mean absolute channel change was 2.48 out of 255 inside and 97.85 in a sample above. The background changed under an almost fixed card.
- Cosplay's broad track broke at 1208. A smaller header sample stayed at zero displacement for all 64 comparisons with correlation at least 0.9976. The Shoes panel and Angell answer crop also returned zero displacement.
- For CEO, successive horizontal offsets from frame 30 were −12, −22, −30, −36, −41, −45, −48 and −50 px. The match weakened from 0.983 to 0.863. This is consistent with slowing entry over that interval only. The narrower sample cannot recover the full move.
- In Evac, the green patch was already visible by 635. Its left edge stayed near x=128 at 641–646, moved to 132 at 647, then 220 at 655. It was disappearing behind the safe by 668. The local speech estimate puts the preposition for the destination near 650. The threshold measures visible green pixels and is biased by the fade and occlusion. It does not reconstruct a path through the safe.

These follow-up samples were chosen after failure inspection. They do not raise the first-pass success count. No general-purpose motion classifier was trained.

## What changing the curve would actually do

Paper calculations only. The initial boundary is 641 at 264. The deadline is 1,116 at 277. The table uses the same manually marked eye and mouth thresholds.

| Curve | Eyes | Full smile | Largest one-frame change | RMS distance from observed edge |
| --- | ---: | ---: | ---: | ---: |
| Measured and rounded smoothstep | 270 | 272 | 55 px | 0 px |
| Linear | 270 | 273 | 37 px | 31.8 px |
| Cubic deceleration | 267 | 268 | 101 px | 133.9 px |
| Single step at deadline | 277 | 277 | 475 px | 264.2 px |

At ±12 px the linear smile estimate ranges from 272 to 273. A one-frame advantage would be a weak reason to change the edit. Cubic deceleration exposes the expression earlier, but puts the largest jump immediately after the answer. A cut at 277 changes both the motion and when the smile is available.

**If one comparison is warranted**, use a direct reveal at 272. Keep the edge at 641 until 271 inclusive, then expose all 1,116 rows. Relative to R11.5C only 265–276 would differ. This matches the first fully visible smile. It deliberately changes the lead-in of the eyes and the time when the uniform below the face becomes visible. It cannot isolate easing alone. Keep the answer, existing pauses, portrait, recording, August emphasis and closing line unchanged. Ask whether the reaction feels timed to the joke, whether the line can still be read and whether the transition feels abrupt. Preserve R11.5C on a tie. Do not infer fresh-view comprehension from preference.

## Reproduction

The private folder R11.6 under the existing archive contains review.html and evidence. The local page seeks the existing sibling R11.5C/review/R115C-Windows.mp4. Its buttons are inspection aids. Measurements use the lossless master. No new video, soundtrack or reference excerpt was exported for playback. No production code, network, provider or product tests.

Scratch folders under %TEMP%/adrie-DhNarQlkwc5 are cuts-20261226-r11-6 and cuts-20261226-r11-6-repeat. The protocol followed sample inspection and preceded tracking. Use the existing R11.5 input hashes. The initial unit test import failed before implementation. Run python -B -m unittest discover, python -B motion.py tracks.json and python -B layers.py layers.json in a fresh first folder. Use copy.json and copy-layers.json in the repeat folder. Run python -B verify.py with the local review page path in the first folder. Output files use exclusive creation.

Six tests passed. All nine input hashes matched before and after. Both JSON pairs reproduced byte for byte. The offline Edge check verified nine marker seeks, arrow navigation, playback through the reveal with muted output and widths 1060 and 360. No claim of full playback or human evaluation. Existing studies covered narrative content and audio. This pass inspected selected motion windows only.

The first pass uses forward and backward optical flow, maximum return error 1.25 px, robust local similarity with 2.5 px inlier threshold, at least eight inliers, half the initial points and 60 px horizontal spread. Track records store frame, relative scale, displacement of the original region center, inlier count and median residual. Scale fits use fixed endpoints and no free parameters. Independent follow-up uses normalized template matching, a color threshold and row medians. All selections and editorial interpretations are manual.

## Next steps

Keep Stage 2 open and R11.5C as the reference. Review the existing smile at normal speed first. If testing motion is still useful, compare the current reveal with a direct reveal at 272 on paper before requesting a render. Preserve the original audio and all other cues. Carry forward first-view recall, post order, school location, appointment date, the three paired checks and probes4. Further renders, crops, sound, narration, viewer contact, providers, sources, R12, imports, product changes, commit, push, PR, merge, deployment and publication each require separate authorization.
