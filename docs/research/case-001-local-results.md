# Case 001 local cuts: results

[Roadmap](ROADMAP.md) · [Case record](case-001-folkative.md) · [Plan](../superpowers/plans/2026-12-24-case-001-local-cuts.md) · 2026-12-24 · Base 39baf92a

These are the R2 results. The Reviewer accepted them as a technical experiment; [R3](case-001-r3-results.md) revises B and C.

**Three silent 16-second cuts exist and pass the technical checks.** The offline planner ran and picked nothing. No one has viewed the cuts as an audience, so nothing here shows that C is better than B.

## Files

Outside Git, in `C:/Users/mfr/AppData/Local/Temp/adrie-DhNarQlkwc5/cuts-20261224-r2/`:

| Cut | File | SHA-256 (first 12) |
| --- | --- | --- |
| A, planner baseline | `case-001-A-planner-baseline.mp4` | `d201a78ed8bf` |
| B, answer-first control | `case-001-B-answer-first.mp4` | `fdbe10d1afc9` |
| C, delayed-reveal hypothesis | `case-001-C-delayed-reveal.mp4` | `29aba845e6e3` |

The same folder holds `scripts/` (timing sheet, planner runner, renderer, checks), `planner-plan.json`, `planner-assignment.json`, `planner-run.log`, `frame-hashes.json` and `review/` (ffprobe output and contact sheets). The sibling folder `cuts-20261224-r1/` is a superseded first pass with awkward caption line breaks and a tighter quote crop. The system temp folder can be cleaned, so copy anything worth keeping.

## What the planner did

The real `Planner.plan` ran with fresh in-memory state, `model=None`, real shot detection, an empty transcript and synthetic word timings for the captions. The host functions `_phrase_windows` and `_assignments` then turned its plan into frames. A follows that assignment.

| Measure | Result |
| --- | --- |
| Model recorded | none |
| Phrases | 8 |
| Phrases with a base shot, a card or a soundbite | 0, 0, 0 |
| Shots found in the August video | 6, evenly split at 2.95 s (no scene cut) |
| December portrait | never fetched |
| Host fallback | all 8 phrases: the main video runs on from source frame 0 to 479 |

- The planner returned a plan, so A is the real baseline and not A-proxy. The plan is empty. The picture in A comes from the host fallback and from the runner naming the August video as main.
- The portrait went in under its true role, `creator_photo`. The planner reads only the main video, `footage` videos, and post or comment cards. Calling the portrait a post card would have made it a candidate, but that label is false.
- Phrase P5 is "kepala sekolah. Agustus 2026,". The splitter joined the end of the December claim to the start of the August one, because the sentence ended less than 0.9 s into the phrase. With a model, one picture would have to serve both dates. This depends on the synthetic timings.
- Adrie's own caption, motion and style layers were not applied. All three cuts share one caption look.

## What was edited by hand

All of B and C: shot order, crops, answer label and quote excerpt. The captions, credits and typography of all three cuts are also hand-made.

| Frames | A | B | C |
| --- | --- | --- | --- |
| 0–89 | August video, full frame | December portrait with the answer label | December portrait, no label |
| 90–179 | August continues | August, jacket going on, text band covered | same as B |
| 180–269 | August continues | December portrait with the answer label | same as B |
| 270–479 | August continues | August continues, with an enlarged excerpt of its own text | same as B |

Shared captions:

1. "Angell Simanullang ini posisinya apa di sekolah?"
2. "Ketua regu Pramuka? Atau kakak pembina?"
3. "Di unggahannya, Angell menyebut dirinya kepala sekolah."
4. "Agustus 2026, Angell sudah menulis soal siswa di desa: pendidikannya harus benar-benar diperbaiki."

The answer label reads "KEPALA SEKOLAH, menurut unggahan Angell, Desember 2026". Every frame credits TikTok @angellsimanullang with the month and year of the source on screen.

The portrait is the lower half of `photo-0.jpg`, which holds neither the question nor the answer. Its proportions were restored from 300 × 300 to those of 1170 × 1450.

## Checks

| Check | Result |
| --- | --- |
| ffprobe, each file | one H.264 video stream, 540 × 960, 9:16, 30 fps, 480 frames counted, 16.000 s, no audio |
| Full decode, each file | exit 0, no errors |
| B against C before encoding | frames 0–89 differ, the other 390 are identical by SHA-256 |
| Cuts found in the encoded files | A none; B and C at 3, 6 and 9 s |
| Frames 0, 89, 90, 179, 180, 269, 270, 479 | correct picture, caption and credit in each cut |
| Playback | every eighth frame reviewed, 60 per cut: no distortion, blank frame or early answer in C |
| Planner and assignment tests | 34 passed, 2 existing Starlette deprecation warnings |

**Not done:** normal-speed viewing. The executor reads still frames and cannot watch a video play. Phone-size legibility, sound and viewer comprehension are also untested.

## Editorial observations

These are one reviewer's readings of the frames.

- **A gives the answer away from frame 0.** The August video carries its own text, "Sekarang Aku jadi Kepsek muda", while the caption asks what the role is. An offline planner has no view of text inside the picture. A also never shows the December post and never changes shot.
- **A shows more personal detail.** The same text names the subject's former high school. It is their own public post and not an identity record, but B and C leave it out.
- **B is clear and weakens its own question.** The answer sits above the question, so the second question at 3 s no longer asks anything.
- **C keeps the question open for 6 s.** It leaves an empty band at the top, and the cut from scout uniform to blazer could suggest a promotion. The small month in the credit is the main guard against that reading.
- **B and C leave out a relevant fact.** The August text already claims the principal role. Both cuts cover that line before the reveal and do not mention it later, so a viewer may think the role was new in December.
- **The last section is dense.** Caption and excerpt total 29 words in 7 s. The excerpt also stops at a comma and shows slivers of the neighbouring lines at its edges.
- **A cannot be compared with B or C as a timing test.** It differs in shots, crop and labels. Only B against C isolates reveal timing.

## Open questions

1. Do first-time viewers of C still understand the role, and do they infer a promotion?
2. Does C hold attention better than B, or does the 6 s wait lose people?
3. Should the ending say that the August post already named the role?
4. What would the planner choose with a model? That needs a paid call and its own approval.
5. Should a creator's photo be a planner candidate, and should text inside the picture be checked for spoilers? Both are product questions and nothing was changed.
