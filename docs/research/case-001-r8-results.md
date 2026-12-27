# R8 · When a marker competes with the caption

[Roadmap](ROADMAP.md) · [R7](case-001-r7-results.md)

The August caption begins at 9 seconds. The R7 graphic emphasizes December on the right. A candidate rule keeps the overlay only when a single intended focus matches the distinctive detail. For two-post scenes it abstains throughout, even if one caption mentions a month. This is an editorial hypothesis.

| File | Opening and answer | Comparison |
| --- | --- | --- |
| marked.mp4 | Star overlay | Star overlay on December |
| R8-C-Focus.mp4 | Star overlay | No overlay |
| plain.mp4 | No overlay | No overlay |

The real hair accessory remains visible in the photo. Compare marked against Focus to isolate recurrence during frames 270–359. Compare Focus against plain to test the earlier overlay at frames 0–89 and 180–269. Ask for unaided recall before probing the date, source or possible rating interpretation.

## What was automated

A human chose a 52 × 52 patch at (439,42) in the prepared December still. OpenCV normalized correlation checks the two annotated sources at native size. Reusing the same source gives a trivial positive. A separate six-scale check on 12 clean composition frames located the patch in December images (0.9826–0.9875 alone and 0.8627–0.8756 in the pair). August-only samples scored 0.5520–0.5911. Scores measure image similarity. The 0.80 acceptance and 0.65 ambiguity thresholds are provisional. One fixture cannot validate general recognition. Pose, scale and crop changes can cause misses.

The five scene windows and their focus are manually supplied. The selector has no language understanding. It chooses between matching R7 and clean Remotion PNGs. The resulting MP4 uses the same WSL FFmpeg settings. This is a local prototype outside the product planner. The fresh clean render and R7 differed on exactly 270 PNG pairs within x 382–484 and y 197–309 inclusive. All other pixels matched before encoding. Compression can spread differences.

## Local evidence

Use %TEMP%/adrie-DhNarQlkwc5/cuts-20261225-r8. The sibling R7 folder is required to reproduce the experiment. The temporary dependency junction was removed after the clean render. Run python -m unittest discover. Initial tests caught a missing positive selection and a permissive focus stub. Scripts choose.py, diff.py, build.py, finish.py and package.py produced match, difference, decision, decode and archive records. Use a fresh directory for reruns. The ZIP contains compare.html and three 540 × 960, 30 fps, 16-second silent cuts with evidence. Only mock player switches at 9.4 seconds were tested. No continuous playback or viewer data.

## Supplement to R8.5

The files reproduce [R8.1](case-001-r8-1-results.md) exactly. The new contribution is a rule selecting those existing looks. It is not independent evidence of preference.

The local audit.py also examined the [R8.5](r8-5-results.md) lossless PNGs at frames 270 through 389. In each existing label region, select final pixels with all channels below 100. Find the first frame from which at least 95 percent of these pixels remain within five levels of their final RGB values. This measures dark glyph appearance separately from the moving background. It cannot establish a reading threshold.

| Cut | Seven minutes | Five minutes |
| --- | ---: | ---: |
| A | 270 | 270 |
| C | 306 | 326 |
| E | 297 | 321 |

Midnight is frame 302 and the end is 322 for C and E. E's first number meets the criterion 5 frames early when the marker is at x 284.5, about 22 pixels short of midnight. The second meets it one frame early. Test delaying only the first fade by five frames. Keep the original whole-region metric for comparison.

## 2026-12-25 | R8 marker replication and R8.5 timing audit

The selective, plain and marked outputs were byte-identical to R8.1 B, A and C respectively. Count only the new matching and abstention checks. Eleven tests passed. In R8.5 E, the seven-minute glyphs approached final appearance five frames before midnight. See docs/research/case-001-r8-results.md. The latest motion baseline remains R8.5.

### Next steps

Compare E against a matched revision that adjusts only the first label so it settles at midnight. Keep A and C as controls. Review at normal speed. Human comprehension, attribution, sound and transfer remain open. Audience outreach, new capture, provider use, commit, push, PR, merge and deployment require separate authorization.
