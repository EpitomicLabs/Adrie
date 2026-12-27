# Case 001 R3: controlled editorial revision

[Roadmap](ROADMAP.md) · [Case record](case-001-folkative.md) · [R2 results](case-001-local-results.md) · 2026-12-24 · Base 39baf92a

**Revised B and C exist and pass the technical checks.** They differ only in the opening label, for the first three seconds. No viewer has seen them and nobody has watched them at normal speed yet, so nothing here shows which one works better.

The Reviewer accepted R2 as a technical experiment and asked for this revision before any audience test. R2's observations stay in their own document. Cut A stays in the R2 folder as the historical planner baseline. It was not rerun.

## Files

Outside Git, in `C:/Users/mfr/AppData/Local/Temp/adrie-DhNarQlkwc5/cuts-20261224-r3/`:

| Cut | File | SHA-256 (first 12) |
| --- | --- | --- |
| B, answer first | `case-001-r3-B-answer-first.mp4` | `6203f228dd1d` |
| C, delayed reveal | `case-001-r3-C-delayed-reveal.mp4` | `a2ec76af69ab` |

`scripts/`, `frame-hashes.json`, `render-and-verify.log` and `review/` are in the same folder. The system temp folder can be cleaned, so copy anything worth keeping.

## The edit

| Seconds | Frames | Picture | Caption | Change from R2 |
| --- | --- | --- | --- | --- |
| 0–3 | 0–89 | December portrait | "Angell Simanullang ini posisinya apa di sekolah?" | C now has a label too |
| 3–6 | 90–179 | August video, jacket going on | "Ketua regu Pramuka? Atau kakak pembina?" | none |
| 6–9 | 180–269 | December portrait, answer label | "Di unggahannya, Angell menyebut dirinya kepala sekolah." | none |
| 9–12 | 270–359 | August video | "Peran itu sudah ia sebut di unggahan Agustus 2026." | new |
| 12–16 | 360–479 | August video, same take | "Ia juga menulis: pendidikan di desa harus diperbaiki, mulai dari hak siswanya." | new wording |

- **Opening label.** B shows "KEPALA SEKOLAH". C shows "POSISINYA APA?" in the same slot, font size and color. The line below is the same in both: "menurut unggahan Angell, Desember 2026". The December photo post does carry this question in its own text.
- **Ending.** The cropped quote is gone. The caption is the only thing to read besides the small source credit. It runs at 9 words in 3 s, then 12 words in 4 s. R2 put 29 words in the same 7 s.
- **August role.** Both cuts now say that the August post already named the role. This answers R2's open question 3.

## Checks

| Check | Result |
| --- | --- |
| ffprobe, each file | one H.264 video stream, 540 × 960, 9:16, 30 fps, 480 frames counted, 16.000 s, no audio |
| Full decode, each file | exit 0, no errors |
| B against C before encoding | frames 0–89 differ; 90–479 are identical by SHA-256 |
| Where the opening differs | only inside the label line, x 84–456 and y 110–142 |
| Against R2 before encoding | B changed only in 270–479; C only in 0–89 and 270–479 |
| Picture cuts in the encoded files | 3, 6 and 9 s in both; the caption change at 12 s has no picture cut |
| Frames on each side of every change | 0, 89, 90, 179, 180, 269, 270, 359, 360, 479: picture, caption and credit correct |
| Attribution | TikTok @angellsimanullang with the source's own month and year in every section |
| Privacy | the band with the August text is plain background in every August frame, checked by pixel, so the former school's name never shows; no identity record is used |
| Chronology | no caption gives an appointment date, a promotion, verified employment or a reaction to December |
| R1, R2 and source files | all 61 unchanged by SHA-256 |

**Playback limit.** The executor read still frames: every sixth frame, 80 per cut, plus the ten above. It cannot watch a video play. Reading speed, the feel of the cuts and phone legibility still need a person.

## Confounds that remain

- **Exposure.** B shows the answer for 6 s in total and C for 3 s. A viewer may remember B's answer better because it was on screen longer, not because it came first.
- **Repeated question.** C asks the same thing twice in the opening, in the label and in the caption. B asks once and answers.
- **Label size.** C's label has 4% fewer lit pixels than B's and is slightly narrower. The number of characters is the same.
- **B's second question.** "Ketua regu Pramuka? Atau kakak pembina?" is a real question in C. In B the answer is already known, so it may read as a joke or as confusion.
- **Uniform to blazer.** The cut at 3 s can still suggest a promotion. Until 9 s, only the small date in the credit says that the blazer came first.
- **Empty band.** The top of the August sections is blank in both cuts, because it covers the text in the source.

## Research findings carried from R2

These describe current behavior. No product code was changed.

1. **Six candidate shots, zero selections.** The planner found six shots in the August video and selected none for the eight phrases, because no model was set and the transcript was empty. The host then played the main video straight through.
2. **`creator_photo` is excluded before any model sees it.** The planner gathers the main video, `footage` videos, and post and comment cards. A photo with the `creator_photo` role is never fetched, so a model could not choose it either.
3. **Text inside the picture can disclose later information.** The August video names the role from its first frame. The offline planner does not read text inside the picture.
4. **Synthetic phrase timing can cross story and date boundaries.** One phrase was "kepala sekolah. Agustus 2026,", which joins the December claim to the August one. The word timings were evenly spaced and invented, so real speech may split differently.

## Ready for R4?

Technically yes. R3 gives a silent, motion-free pair with fixed copy, timing and layout to use as the control.

Before R4 starts:

- The Reviewer watches both cuts at normal speed and accepts the copy.
- R4 gets its own plan. Apply the same motion to B and C, or change only one cut and stop treating the pair as a timing test.
- Decide the order. Roadmap stage 4 tests comprehension with first-time viewers. If motion comes first, keep R3 as the version without motion, so its effect can be told apart from reveal timing.
