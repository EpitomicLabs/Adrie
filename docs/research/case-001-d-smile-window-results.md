# Angell D · Can the smile precede the answer?

[Review](case-001-d-position-review.md) · [Open proposal](case-001-d-open-edit-results.md) · [Measured expression landmarks](case-001-r11-6-results.md)

Yes in row geometry. Keep D. A second visible band starting at the existing reaction keeps the answer hidden but introduces a gap in the photo for 107 frames. It also makes the full expression available for 137 frames instead of 26. Comparing these edits would change composition, onset, exposure duration and what moves on “aja”.

## Method

Use the existing approved S1 surface without exporting an image. All rows and bands below are zero-based, end exclusive. Frame ranges in prose are inclusive. Frame size is 720 × 1280. The approved photo occupies rows [0,1116). The manual arm retains D's top-down motion, fixed text placement, reaction at 161 and separate credit. Add [720,1116) at 161 in the original position. The two intervals become one on contact. A deliberately unsafe control opens the entire surface at 161. All schedules refer to D outside the opening and keep the existing audio. No media was produced.

The chosen lower boundary is in the hair above the lower eyes on the prepared still. It follows inspection of the caption area. The answer band [590,641) belongs to the photograph. The separately drawn captions reuse some of the same screen coordinates while the photograph is hidden. Tests compare the two layers separately.

| Event or measurement | Existing D | Full opening at 161 | Lower band at 161 |
|---|---:|---:|---:|
| First answer row | 243 | 161 | 243 |
| Complete answer | 246 | 161 | 246 |
| First eye region, approximate | 269 | 161 | 161 |
| Both eyes available | 270 | 161 | 161 |
| Mouth first touched | 271 | 161 | 161 |
| Full mouth band | 272 | 161 | 161 |
| Frames with full expression through 297 | 26 | 137 | 137 |
| Answer exposure ahead of D | 0 | 85 | 0 |
| Frames invading caption space | 0 | 72 | 0 |
| Frames with separate photo bands | 0 | 0 | 107 |

The unsafe control gives away the answer for 82 frames before the first spoken role word. It also exposes more than D during the three partial frames 243–245. The safe path exposes 8, 26, 43 and 51 rows of the answer at 243–246 respectively, exactly as D does. Its upper region is unchanged throughout. The alternative differs from D only in frames 161–276 inclusive. At 277 the surfaces coincide. Frames from 298 onward are outside the simulated change by definition.

## What competes for attention

- At 161 the challenge has just finished opening, Huh Cat starts and the proposed lower band adds 396 rows at once. The smile becomes a response to the guesses. In D it accompanies the understatement. Neither interpretation was tested with viewers.
- The 130-row space between 590 and 720 initially has no added words. “Jawabannya…” occupies part of it at 171–211 and “Kata Angell,” at 212–242. Their last bright rows in D are 700 and 670, leaving 19 and 49 intervening rows respectively. The more conservative test reserves through row 704 or 674 to allow a margin. No rendering or contrast validation was performed.
- The gap falls to 79 rows once the answer is fully exposed and remains there through 264. On “aja” it shrinks to 71, 49 and 15 rows, then closes at 268. This movement fills a strip of hair above an already visible expression. The role and face are both available for 52 frames versus 26 in D. A conspicuous seam or a split in attention is possible. The additional visible content includes clothing, not only the smile.
- First eye contact uses an estimated row 770 from the approved S1 still. Offsetting that row by 12 each way still gives 269 for D. Full eyes use the previous boundary at 830 and the mouth band is [880,942). Availability measures geometry alone.

## Verification and limits

Read-only decoding checked D frames 0–297. An edge estimate searched up to 24 rows beyond each predicted boundary for the last row with more than 40% grayscale deviations above 12 from level 16. All 298 agreed with the archived opening.py schedule. This is a constrained local check. Bright caption pixels were measured below the boundary with a maximum channel threshold above 70. All 41 and 31 caption frames respectively gave the same bottom row within each group. The schedule uses arithmetic only and does not test a renderer, actual occlusion after compression, phone readability or listening.

Private archive `D:/Adrie-Research-Archive/Editorial-Intelligence/D-smile-window`. In each empty folder copy protocol.md, test_window.py, window.py, evaluate.py, key.lock and final.lock. Keep the existing D and approved R11.4B inputs at their archived paths. Run `python -B -m unittest discover -v` and `python -B -X utf8 evaluate.py` once per folder. The stub failed eight of nine tests (exit 1). Both final runs passed nine tests including a one-row leak, premature partial release, clipping, outside-window change and caption collision. Both commands exited 0 twice. The logs and JSON matched. Results SHA-256 is `BE37240C1A7E011CF0502794D1A6F317E1CD24A98801CAE5FEF7A75F06E88E87`.

## Next steps

Return to Reviewer. Keep D and Stage 2 open. Treat the lower window as a different composition. Resolve whether the proposed setup is worth a normal-speed comparison before authorizing any render. Keep seam visibility, reading, humor, attribution, August, location and independent recall open. Myinstants stays parked. Render, crop export, audio, new sources, R12, viewer contact, sharing, providers, imports, product work, commit, push, PR, merge, deployment and publication each need separate authorization.
