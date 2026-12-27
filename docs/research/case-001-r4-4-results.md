# Case 001 R4.4 — Caption groups and motion

[Roadmap](ROADMAP.md) · [Prior control](case-001-r4-3-results.md) · Base 39baf92a

Use `C:/Users/mfr/AppData/Local/Temp/adrie-DhNarQlkwc5/cuts-20261224-r4.4-rev1/` in temporary local storage. The adjacent unsuffixed R4.4 folder holds the pilot. Raw hashes, renderer, timing sheet, checks and review sheets stay outside Git.

| Opening | Moving file | SHA-256 prefix | Static file | SHA-256 prefix |
| --- | --- | --- | --- | --- |
| Answer first | case-001-r4.4-B-motion.mp4 | 7418e8fb728d | static/case-001-r4.4-B-static.mp4 | 51d21c69a7f1 |
| Delayed | case-001-r4.4-C-motion.mp4 | 1ac672beffb6 | static/case-001-r4.4-C-static.mp4 | 0b2cd35de631 |

## Design

The opening names the subject under the existing headline. Two guesses follow. At six seconds the common headline and attributed answer hold together. The earlier August statement and the concern about rural education complete the story. The ending paraphrases the source. The manual timing uses frames 0, 90, 135, 180, 270, 318, 360, 394 and 438 through exclusive end 480. No speech alignment.

White 37 px bold text with a 5 px dark stroke replaces the black caption panel. The moving version raises each group by 10 px, with offsets 10, 6, 3, 1 and 0 px over four intervals. Static means captions only. Both versions retain the opening photo motion and title accents. Compare within B and within C. The comparison to R4.3 changes wording, grouping and styling together and cannot isolate motion.

## Checks

R4.3 failed the initial grouping assertion. All pre-caption control reconstructions matched R4.3 hashes. The upper 720 rows remained unchanged before encoding. The pilot stranded the redundant attribution fragment at 7.5 seconds. Rev1 replaced the split answer with one hold and changed only frames 180–269 against the pilot. B versus C differs solely by the opening label for frames 0–89. Moving versus static changed only the first four frames of each cue, 36 in total. The decoded opening followed the expected offsets.

All four final files passed FFprobe and full FFmpeg and OpenCV decodes at 540 × 960, 30 fps, 16 s, 480 frames, silent. Sampled text stayed inside the margins. The early answer still makes the guesses rhetorical in B. No claim of improved engagement or reading comfort.

## Next steps

- Compare moving and static captions for the same opening at 1x. No viewer or continuous human playback results yet.
- R4.5 proposal: test selective emphasis on a meaningful phrase with cue boundaries fixed. Preserve the source date and compare against rev1.
- Viewer outreach, paid runs, live capture, commit, push, PR, merge and deployment require separate operator decisions.
