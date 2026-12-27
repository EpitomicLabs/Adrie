# Case 001 R4.1 — Opening portrait motion

[Plan](../superpowers/plans/2026-12-24-case-001-r4-motion.md) · [Static controls](case-001-r3-results.md) · [Roadmap](ROADMAP.md)

Local folder: `C:/Users/mfr/AppData/Local/Temp/adrie-DhNarQlkwc5/cuts-20261224-r4/`. Temporary files include scripts, reproduction, hashes, measurement data and review sheets. This is manual research rendering outside the product.

| Output | SHA-256 prefix | Scale at 30 | At 60 | At 89 |
| --- | --- | --- | --- | --- |
| case-001-r4-B-motion.mp4 | bd695fc75a72 | 102.008% | 104.060% | 105.968% |
| case-001-r4-C-motion.mp4 | 3f439f729f58 | 102.007% | 104.064% | 105.971% |

## Verification

- R3 digest prefixes 6203f228dd1d and a2ec76af69ab matched. Reproduction matched the full raw hash file byte for byte. The motion assertion failed on R3 with one distinct opening frame out of 90.
- R4 uses a centered fractional Lanczos resize of the same 240 × 138 source crop at scale 1 + 0.06 × frame / 89, inside a fixed 440 × 314 aperture at (50,300). Frame zero uses the unchanged R3 still.
- Both openings passed with 90 distinct raw frames. Only frames 1–89 changed relative to each control. Restoring the aperture restored all pixels. Masking x=84–456 and y=110–142 made B/C identical. Frames 90–479 matched R3 before encoding.
- Both silent MP4s decoded without errors and contained 480 frames at 30 fps, 540 × 960, 16 seconds. Optical flow and partial affine fits on decoded portraits showed increased scale on all 89 steps in each cut. An independent review confirmed the checks.
- Inspected frames 0, 1, 30, 60, 88–91, 179–180, 269–270, 359–360 and 479. Faces stayed visible. C withheld the role until the reveal. The small source looks soft and margins remain large. The August text stays covered. The second portrait remains still. No continuous human playback review or evidence of improved attention.

## Next steps

- Compare each R4.1 cut at 1x against its matching R3 control. Human viewing and first-view comprehension remain untested. Viewer outreach requires separate authorization.
- R4.2 proposal: test portrait size and placement with motion and wording fixed. Measure image softness and face visibility before adding any more movement.
- No product changes, paid runs, live capture, commit, publication, PR, merge or deployment. Each operational gate remains separate.
