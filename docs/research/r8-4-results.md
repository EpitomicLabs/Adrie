# R8.4 | Moving across midnight

[Roadmap](ROADMAP.md) · [R8.3 brief and paper edits](r8-3-results.md)

**Editorial choice.** Keep B as the leading candidate for review. The split makes midnight a common boundary between seven and five minutes. Repeating both dates above it may help viewers who missed the previous cuts, at a cost of two more lines to read. Test this before claiming a benefit. A preserves both records on screen. C uses one moving minute hand and an elapsed arc, so it demands familiarity with an analog clock. These are authored hypotheses.

## Source and timing

Only the synthetic L54 schedule and dispatch record for Teras in WIB support the result. No L55, cause, arrival or passenger wait is asserted. All four compositions retain the five R8.3 captions and 0, 3, 6, 9, 13 and 16 second boundaries. The 540 × 960 clips have 480 frames at 30 fps and no audio. The illustration, calendars, ticket slips and minute dial were authored locally in JSX. No model chose the art direction.

| Cut | Motion | Review issue |
| --- | --- | --- |
| A | Coach enters, paper slips rotate into view, then both slips share the frame. | The arithmetic relies on the caption and time labels. |
| B | Date leaves open. A point traces two proportional spans. Midnight falls at frame 302 and the count reaches 00:05 at 322. | The endpoint labels stay visible. The revised graphic omits repeated full dates. |
| B draft | Same as final B with two extra dated lines. | This is the controlled variant, not the first technical preview. |
| C | The minute hand traces the crossing and the digital time advances in whole minutes. | A minute-only dial is a graphic, not a full clock. |

The first C preview kept 00:00 visible as its hand advanced. The final preview logic updates the reading and locks the hand direction during the two time introductions. The first full B render put WIB close to the time and moved a coach before the scheduled departure comparison ended. The B pair was re-rendered with more separation, a shallower calendar fold and a neutral time marker. A and C were retained. All cuts hold their last 75 frames still. Cross-style differences include color, layout, objects and motion.

## Verification

Work folder %TEMP%/adrie-DhNarQlkwc5/r8-4/final. Use compare.html or extract R8.4-review.zip. Earlier files one directory above are superseded. README.md in the archive gives the clean reproduction sequence with the installed Remotion 4.0.548, local headless shell and WSL FFmpeg 8.0.1. The ZIP excludes full PNG stacks and contains their hashes.

- The first timing test failed on a missing answer state. Ten inherited Python tests and 480 timing states then passed. Removing D in memory caused preflight to reject the comparison. This is a local validation step, not a product guard.
- ffprobe and OpenCV read 480 frames per final file. Each encoded frame passed header and caption presence checks. Caption bounds were x 52–489, y 761–842. The five source caption regions were stable within beats. Contrast checks cannot read words.
- The two B PNG stacks matched on 360 frames. Exactly 6,730 pixels per frame differed on frames 270–389 within x 122–416 and y 174–235. This applies before encoding only.
- The single-video player passed ten decoded frame checks including all four clips at frame 270 and a step to 271. Playback advanced across a switch. Reviewed screenshots at 1280 × 900 and 390 × 844 and sampled artwork at multiple times. No continuous human playback or first-view comprehension was measured.
- Verified all 44 relative manifest entries. ZIP SHA-256 f381c52b92544ec234d94a5851c980bb158769af8c57d461b5d23d915ffaf81f. No production tests were needed because the only repository changes are research records.

## Next steps

Review the B pair at normal speed. Next test motion against a static control in a single design before interpreting cross-style preferences. Carry forward R8.2C speaker and topic failures, unprompted object discovery, human comprehension, sound and transfer. Audience contact, new capture, provider use, commit, push, PR, merge and deployment require separate authorization.
