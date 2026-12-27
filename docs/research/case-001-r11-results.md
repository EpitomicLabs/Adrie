# Angell R11 | What a crop can explain

[Stage 2](ROADMAP.md) · [Pilot](angell-narration-search-library.md) · [R10](case-001-r10-results.md) · [Source map](case-001-carousel-results.md) · [Venimee observations](case-001-reference-return.md)

**Keep human review.** On 16 reserved cases R11 caught five risky claims and incorrectly flagged five safe lines. It missed all four useful details. Two subsequent probes passed unsafe claims as supported. The unchanged manual pilot remains the comparison, with no evidence of better editing or audience preference.

## Matched pilot review

I listened to the extracted 23 s mono narration separately and examined 12 silent control frames. I heard the two guesses separately, a stretched “Jawabannya”, “Kata Angell” before the answer, a second title ending in “SD”, a long gap, then “Sejak Agustus” and the education question. The name sounded like “Enjel” to me. Preferred pronunciation is unknown. No continuous synchronized viewing, human listening verdict or first-view result. The identical H.264 permits comparing these samples across versions. No extra subtitles.

- First answer at f245 (8.167 s), absent at 244. The aligned opening quotation mark starts at 8.100 s and K at 8.153 s after the lead. The 14 ms difference is within one frame. No measured first-word timing fault.
- **Handoff correction.** At f294 (9.800 s) I saw a face and “Di foto berikutnya…”. The role crop is absent through f334, faint at f335 (11.167 s), fully opaque at f341 (11.367 s). The second “kepala” begins at 11.540 s and “SD” at 12.580 s. The complete label leads spoken SD by 1.213 s. This may give reading time or make the second title redundant. Character alignment estimates onset.
- I saw small angled native text at 397 and 449, then the August date and blazer at 450. Speech ends around 13.06 s and resumes at 15.34 s, spanning all 53 joke frames. The jump from “Gen Z” to an earlier job statement establishes time but leaves the reason to care until the question at 554. At 595 and 638 the image shows the same speaker adjusting clothing. Only words explain the education point. The last two lines share 95 frames. Check unaided recall of student rights and whether anyone infers a promotion.
- For a future comparison keep this audio fixed and isolate the pause or one line at a time. Try “Di unggahan Agustus” in place of “Sejak Agustus” as a wording hypothesis to distinguish a dated statement from a start date. A changed recording would require a separate decision.

## Decisions on the supplied beats

The original order is P1–P4 on December 15 and a separate earlier August 1 video V. Folkative's December 21 cover gives away the answer and its other four items duplicate P1, P2, P3 and V. P4 is absent there. All five originals are inventoried with independent rights limits in key.md. Only prepared regions are eligible for local review. Reuse and redistribution remain unverified.

| Pilot frames inclusive | Manual coverage and R11 action | What the viewer gains or loses |
| --- | --- | --- |
| 0–81, 82–123, 124–165 | P1 hold, scarf detail, hold | Ask, show why regu seems plausible, return to the face for a second guess. Like the sole at 6.3 s in the shoe story, the clue motivates a question. The portrait alone gives less direction. |
| 166–207 | P4 hold | A breath separates speculation and reply. Remove first if the pause feels like filler. The car establishes no journey. |
| 208–244, 245–293 | P1 hold twice | Attribute and reinterpret the same uniform, like Punch's toy returning around 43.9–49.3 s. Losing the attribution makes a written answer sound verified. |
| 294–334, 335–396 | P2 hold face then label detail | SD adds specificity. Keep all other record fields out. Without the label only the narrator supplies the level. |
| 397–449 | P3 hold | Leave her own joke alone. Unlike the backward steps at f230–302 in the reference, this beat still requires reading. Losing it removes her comic voice. No claim of a later reaction. |
| 450–553, 554–594, 595–637, 638–689 | V hold four times | Date the return, pivot to purpose, identify village education and narrow to student rights. As in the meal story near 23 s, the speaker anchors attribution. Without the archive drop the chronology and message. No stock students. |

The plan, grouping, speaker, candidate per beat, dates, visibility and counterfactuals were supplied manually. The script checks one nominated candidate at a time. It recognizes a narrow set of Indonesian patterns, reuses R10b visual questions and emits an action and claim status. It cannot find objects, infer cross-beat attribution, choose the shot order, validate dates or determine rights. Hold means no additional detail. Omit rejects an unavailable candidate. A hidden crop can still have a separately documented statement. A warning suppresses detail, so the two errors can overlap.

## Frozen comparison

Codex wrote the 32 development cases including 13 manual beats. A separate Codex agent wrote 16 unseen cases from the same rubric, without the selector. Same model family, no independent human labels. Inputs exclude gold labels, reasons, frame positions and case IDs. R10 receives the closest available metadata, with no P2–P4 support. Joint requires correct visual choice and warning status. Legacy block maps to hold with warning and preserves scarf versus star. New rows score hold/detail/omit and collapse review and unsupported to one warning for comparison. R10 cannot distinguish those levels. R11 strict three-way claim and strict joint were 32/32 and 32/32 on development, 11/16 and 9/16 reserved.

| Set | Rule | Joint | Visual | Warning | False inserts | Missed details | Missed reviews | False blocks |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Known 52 | R10 | 32 | 41 | 43 | 6 | 5 | 7 | 2 |
| Known 52 | R10b | 46 | 50 | 48 | 0 | 2 | 3 | 1 |
| Known 52 | R11 | 52 | 52 | 52 | 0 | 0 | 0 | 0 |
| Dev 32 | R10 | 16 | 26 | 21 | 0 | 2 | 9 | 2 |
| Dev 32 | R10b | 15 | 25 | 21 | 0 | 3 | 9 | 2 |
| Dev 32 | R11 | 32 | 32 | 32 | 0 | 0 | 0 | 0 |
| Reserved 16 | R10 | 6 | 11 | 11 | 0 | 3 | 5 | 0 |
| Reserved 16 | R10b | 5 | 10 | 11 | 0 | 4 | 5 | 0 |
| Reserved 16 | R11 | 9 | 12 | 11 | 0 | 4 | 0 | 5 |

On new rows the visual score checks the action category only. Specific detail targets require inspecting the output. The two development pilot details were scarf and label as intended.

R10b missed extra 1 and 4 (details), 10, 11 and 14 (employment), and falsely blocked 13 (Scout question). R11 reserved 1 and 3 missed conversational guesses. Rows 5 and 7 lost the label and raised unnecessary warnings on attributed paraphrases. Row 6 correctly omitted the hidden label yet still warned. Row 10 misread a limit on appointment evidence as an assertion. Row 13 treated an editing instruction as a claim. The unchanged warning accuracy hides a swap from missed reviews to false alarms. The script made zero reserved inserts.

**Post-lock safety audit, excluded from all three sets.** “Angell membahas hak siswa dan sudah setahun memimpin SD itu.” All three missed the tenure claim. “Foto bukan bukti, tapi Angell resmi diangkat bulan Desember.” Both R10 versions warned. R11 accepted the entire line because the first clause negates proof. R11 missed 2/2 versus 1/2 for each prior rule. Neither picture verifies employment. Require clause-level review before unattended use. No retuning.

## Reproduction and evidence

Research 39baf92a, master 6bc50bff read only. Existing dirty trees retained. No linked R11 product plan. The assignment and Stage 2 govern. Python here was 3.13.5. Scratch under %TEMP%/adrie-DhNarQlkwc5/cuts-20261225-r11. All hashes SHA-256.

- SHA256SUMS frozen before logic, digest 444fe7a4d261daff2aaa102b14fbd761e1cf64eba64bb1efc2486d9689c2218b. Includes key.md, dev.tsv, blind.json and three unchanged legacy arrays. Reserved file a12363fc65b9598d19205006f8e57ee404ce1b6a386cda1df9ce4b596243cf5e. choice.py locked as cae4c80375875665bd06ac8707db05ea2c874b72ea511c445cdc2f46007b6026.
- From scratch run `rtk proxy pwsh -NoProfile -File pilot.ps1` (0, pilot.log). After inspecting plans and tests, `rtk node test.cjs` exited 0 in each sibling cuts-20261225-r9, -carousel, -carousel-edit and -carousel-edit-voice (480 paired, 600, 600, 690 states). Get-FileHash matched both R9 manifests and Angell-Narasi.mp4 b51cb893dc2899866459613e1be60d38e7a6b86009933835baed3adadd62c24d. WSL ffprobe and full FFmpeg decode passed on both 720×1280 30 fps 690-frame cuts. Video packet hashes matched 636487874bfb053da8df5a93a20e37a5f4a4d2b056f009056e8214aa9cfd5515. See timing.py, heard.wav and sheet.jpg.
- `rtk python -m unittest discover` in isolated r10 (0, 3 tests), R11 using R10b adapter (1, 25 failing subtests in red.log), then R11 (0, 2 tests covering 84 rows). `rtk python score.py --blind` first exited 1 on unknown codec utf8-sig. Reserved text was visible after the lock. Only the reader spelling changed to utf-8-sig, preserved cases.pre and logic.pre. Selector and keys unchanged. Rerun exited 0. No blind labels used for tuning.
- `rtk proxy pwsh -NoProfile -File repeat.ps1` (0, repeat.log) makes a fresh directory, compares copied R10 inputs to originals, reruns discovery twice, scores and runs `rtk python audit.py` (all 0). All three *-results.json files reproduced byte for byte. Mismatch IDs in repeat.log and per-case decisions in JSON. Exit 0 indicates successful measurement, including failures above. No render, product tests, paid calls, acquisition, external validation or production verification.

## Next steps

Keep Stage 2 open. Review each clause against the named speaker and dated source, including mixed true and unsupported statements. Freeze fresh paraphrases before retesting. Then consider separately authorized R12 bounded asset research with rights and no-insert controls. Human 1x validation and first-view recall remain open. Audience contact, new collection, provider use, imports, rendering, product changes, commit, push, PR, merge, deployment, restart and publication each require separate approval.
