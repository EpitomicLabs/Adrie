# R8.5 | Does easing leave more time to read?

[Roadmap](ROADMAP.md) · [R8.4 motion study](r8-4-results.md)

**Finding.** Changing the marker curve alone left the final stable label window unchanged. Starting the two fades earlier added five frames with both labels settled. E is the moving candidate for further review. A gives the longest uninterrupted view. Neither preference nor comprehension has been measured.

## Matched study

R8.4 B supplies the fictional L54 source, layout, palette, caption track and five beats. Each new composition runs 16 seconds at 540 × 960, 30 fps. Only frames 270–389 may differ. The active fill starts at 274, reaches midnight at 302 and ends at 322. A shows the complete fourth graphic immediately. B, C and D share number fades. C and E share marker positions. No sound was added.

| Cut | Fourth beat | Peak step in px | Largest step change in px | Left label stable frames | Both stable frames |
| --- | --- | ---: | ---: | ---: | ---: |
| A | Static control | 0 | 0 | 120 | 120 |
| B | Linear reference | 10 | 9 | 83 | 63 |
| C | Cubic smoothstep per segment | 14 | 3 | 83 | 63 |
| D | Quadratic ease-out per segment | 18 | 18 | 83 | 63 |
| E | C with earlier label fades | 14 | 3 | 92 | 68 |

Marker centers were measured from thresholded PNG bounds, so pixel rounding affects step differences. At midnight B advances 9, 9, 9 and 10 pixels across four successive steps. C advances 3, 1, 1 and 4. D advances 1, 0, 18 and 17. D makes the strongest restart. C reduces abrupt boundary changes at the cost of faster peak movement. Linear B best represents uniform elapsed time. Nonlinear motion is illustrative.

The fourth caption is unchanged for all 120 frames in every cut. Stability counts the uninterrupted tail matching the final image in two number-and-unit regions, including their backgrounds. A viewer could read earlier or later. No reading rate or attention was inferred. The complete graphic changes across 53 adjacent pairs in B, C and D, 48 in E and zero in A.

## Revision

The unchanged C failed the earlier-label check. On E the first changed pixels occur at frames 291 and 315 after the fill covers the lettering. The left label settles at 298 instead of 307, the right at 322 instead of 327. Only 291–306 and 315–326 differ from C. All 28 differences stay inside the two label regions. Both labels are stable for 2.27 seconds instead of 2.10. The first number becomes legible before the marker reaches midnight. This could suggest completion too soon. Hold off on making E a default.

## Verification

Work folder %TEMP%/adrie-DhNarQlkwc5/r8-5. Extract R8.5-review.zip and open compare.html. See README.md for clean reproduction. Historical verification also needs the sibling r8-4/final. motion-CE.jpg shows C above E at frames 291, 297, 302, 315, 318 and 322.

- The static timing and early-label checks first failed as expected. Ten inherited Python tests, the original 480 states and the A–D motion checks passed. E was checked against the rendered C frames.
- All 480 B PNGs and the encoded MP4 match the R8.4 B hashes. All variants match outside the fourth beat and outside the fill and marker areas within that beat before encoding. Each variant has matching caption hashes. All 2,400 MP4 frames decoded with caption and header presence checks. These tests cannot establish word accuracy.
- Local Chromium verified 14 decoded seeks, including switching C and E at frame 297, playback across a switch and replay from nine seconds. Inspected screenshots at 1280 × 900 and 390 × 844. No continuous human viewing or audience test.
- Verified 53 ZIP manifest entries. Intermediate PNGs are excluded. Archive SHA-256 cc0a61d294bb5391b94b9436813e76d4b0f3b8c91ecc944c2508eeddd813c1ba. The assistant designed the variants and revision. Adrie did not learn a motion preference.

## Next steps

Compare A, C and E at normal speed, especially whether early numbers imply the interval has already finished. Keep the caption timing fixed. First-view recall, R8.2C attribution errors, sound and real-story transfer remain open. Audience contact, capture, provider use, commit, push, PR, merge and deployment each need separate authorization.
