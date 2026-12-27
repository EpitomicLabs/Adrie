# Case 001 R4.3 — Progressive headline emphasis

[Roadmap](ROADMAP.md) · [R4.2 control](case-001-r4-2-results.md) · Local base 39baf92a

## Question

Can the second word receive a delayed color accent while preserving the instant a first-time viewer can read the full answer? Hiding the second word would move that instant. Both words stay visible throughout. This is a color emphasis test only. A true sequential word reveal would require a different timing control.

## Treatment

For each label at frames 0 and 180, the first word starts yellow. The second begins in light gray (RGB 183,191,204) for eight frames, transitions through four intermediate shades using quadratic ease-out, and reaches the existing yellow (255,214,64) at frame 12 relative to the label onset. The 400 ms window is an experimental choice. No voice timing was available. B names the role at frame 0 and C at 180. No product planner or model decided this treatment.

Temporary local folder: `C:/Users/mfr/AppData/Local/Temp/adrie-DhNarQlkwc5/cuts-20261224-r4.3/`. Keep media outside Git. The folder includes scripts, render log, pre-encode hashes, stream reports, labels.png (B left, C right at frames 0, 9 and 12), and review sheets.

| File | SHA-256 prefix |
| --- | --- |
| case-001-r4.3-B-type.mp4 | 05151bfc0401 |
| case-001-r4.3-C-type.mp4 | 9fd344496bb6 |

## Checks and limits

The change test failed on the control with zero changed frames. Before applying the tint, every generated frame matched its recorded R4.2 hash. Both trials changed exactly frames 0–11 and 180–191. The second word retained its glyph mask. Masking the headline during the opening made B and C identical. All 390 subsequent raw frames were equal between B and C. Each 90-frame opening remained unique.

Both files decoded fully with FFmpeg and OpenCV. Each has one video stream, 540 × 960, 30 fps, 480 frames, 16 seconds, no audio. Decoded samples of bright second-word pixels showed a falling median blue channel through the transition. Checked frames 0, 7, 8, 11, 12, 89, 90, 179, 180, 187, 188, 191, 192, 269, 270, 359, 360 and 479. The headers remain legible in the sampled images. C still repeats the question above and below the portrait. B still repeats the answer. No continuous human playback or audience test. Do not claim improved retention.

## Next steps

- Review each cut against the matching R4.2 version at 1x. Human attention and comprehension remain untested.
- R4.4 proposal: isolate caption grouping and the repeated opening question before adding subtitle motion. Keep attribution and the August chronology intact.
- Viewer outreach, paid runs, new capture, commit, push, PR, merge and deployment remain separate decisions.
