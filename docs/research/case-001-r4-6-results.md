# Case 001 R4.6 — Integrated motion

[Roadmap](ROADMAP.md) · [Case](case-001-folkative.md) · [R4.5 control](case-001-r4-5-results.md) · Local base 39baf92a

The folder `C:/Users/mfr/AppData/Local/Temp/adrie-DhNarQlkwc5/cuts-20261224-r4.6/` contains compare.html, comparison.jpg, boundaries.jpg, scripts and six silent MP4s. Windows temporary storage is not durable. Keep the adjacent R4.5 folder for the two controls. All options reuse the same two sources, portrait push-in, headline timing, caption copy and cut points.

| Contrast | Isolated change | B and C SHA-256 prefixes of new files |
| --- | --- | --- |
| R4.5 both → sync | Let captions settle before emphasizing the date and closing idea | bf8981de397f / da501b7ba64e |
| sync → full | Dark blurred edge fill instead of flat margins | 20f3493a4bb0 / fca39b087f78 |
| plain → full | Add the two timed accents against the same backdrop | plain: 3d8b51da8985 / 710021fe4a18 |

File names follow `<variant>/case-001-r4.6-<B or C>-<variant>.mp4`. B discloses the role at the opening and C at second six. Compare within the same letter. The plain option retains the headline accent.

The caption settles at local frame 4. Color first changes at 5 and reaches yellow at 9. Both phrases remain visible. For the backdrop, sample 48 rows from inside the visible image, reduce and blur them, then darken the extension. The hidden source text is outside the sample. No synthesis of factual details. The compositor checks the visible image against the unfilled rendering before caption emphasis. The August band still occupies the same space.

## Evidence

The timing test first failed on the unchanged control (0 versus 18 expected). The final raw comparisons passed for both openings. The timing contrast changes only frames 270–278 and 438–446. The backdrop changes all 480 frames. Full versus plain changes frames 275–317 and 443–479. B/C only differ in the first 90 frames inside the label mask. Each pre-treatment image matched R4.4 rev1 hashes.

FFprobe, complete FFmpeg decode and OpenCV readback passed on all six files, each 540 × 960, 30 fps, 480 frames, 16 seconds and no audio. Decoded bright yellow pixels passed the caption threshold for all 72 fully colored frames plus four ramp frames (277, 278, 445, 446), and zero plain frames. Inspected the C comparison and boundary sheets. The backdrop softens the change in color at the margins. It does not recover missing image detail. Eight local player paths and four jumps were checked with a mock media element. Browser playback and first-view impact are unverified.

## R5 handoff

For the claim at 9 seconds, test whether a dated source comparison communicates that the role was already mentioned in August. A graphic may link the August and December posts, but must not imply a promotion date. At the closing line, prefer holding the subject to substituting unrelated students as evidence. The present work uses manual decisions outside the product. Do not treat a render check as evidence of autonomous selection.

## Next steps

- R5: test visual associations with a hold control and an explicitly illustrative insert. Keep chronology and source attribution. Include a case where no insert is warranted.
- Continuous 1x review and audience comprehension remain open. Outreach, external services, capture, paid runs, commit, push, PR, merge and deployment remain separate operator decisions.
