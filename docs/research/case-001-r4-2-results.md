# Case 001 R4.2 — Portrait framing

[Roadmap](ROADMAP.md) · [R4.1 control](case-001-r4-results.md) · [Case evidence](case-001-folkative.md) · Base 39baf92a

## Decision and scope

Fill the width of the two December portraits while preserving the uniform, neckerchief and face. Keep the same 6% opening push-in, static return portrait, copy, caption placement, source dates and August sequences. The source is a previously resized 300 × 300 JPEG. The research renderer uses the same safe 240 × 138 lower panel, restores the original display aspect and samples directly from that panel. This is a manual composition experiment, not a change to Adrie's planner.

Compared the 440 × 314 control with full-width layouts at heights 385, 476 and 528. The shortest left larger gaps and the tallest approached the attribution. Selected 540 × 476 starting at y=226. Moved the crop center from x=120 to x=136 in lower-panel coordinates to move the face toward the center of the output. This changes framing and scale together. The preview sheet shows the initial centered options before that horizontal adjustment.

## Local artifacts

Folder: `C:/Users/mfr/AppData/Local/Temp/adrie-DhNarQlkwc5/cuts-20261224-r4.2/` (Windows temporary storage). Files include comparison.png (R4.1 C left, R4.2 C right), options.png, two review sheets, scripts, pre-encode hashes and decoded measurements.

| Output | SHA-256 prefix | Final measured scale | Face-region edge variance, control → trial |
| --- | --- | --- | --- |
| case-001-r4.2-B-framing.mp4 | 3e5787cdf58a | 105.98% | 90.90 → 28.21 |
| case-001-r4.2-C-framing.mp4 | 5bacc408eac9 | 105.97% | 90.86 → 28.45 |

## Verification and limits

The change assertion failed on R4.1 with zero changed frames. Both R4.2 cuts passed with differences exactly at frames 0–89 and 180–269. All 300 remaining raw frames match their respective R4.1 controls. B and C differ only in the opening label before encoding. Both have 90 unique opening images and a static return. FFprobe and FFmpeg confirmed one video stream, 540 × 960, 480 frames, 30 fps, 16 seconds and clean decode. Optical flow measured 89 forward scale steps in each cut.

Reviewed frames 0, 1, 30, 60, 88–91, 179–180, 269–270, 359–360 and 479. The face and scarf remain visible, the upper hair is tight, and the large August mask remains. Opening-frame Laplacian variance was measured in corresponding facial regions at display size. Enlarging the same face across more pixels reduces local edge contrast. The measurement depends on scale and compression and cannot establish perceived quality. Do not infer attention or reading comfort from these tests.

## Next steps

- Review the matching R4.1 and R4.2 labels at 1x. Keep the earlier crop as a control for softness.
- R4.3 proposal: test progressive typography without changing portrait geometry or the reveal time. Check that the question is not repeated unnecessarily.
- Human comprehension is untested. Audience outreach, new capture, paid runs, commit, push, PR, merge and deployment remain separate decisions.
