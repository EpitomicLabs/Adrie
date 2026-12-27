# Angell R11.1 | One verdict per clause

[Stage 2](ROADMAP.md) · [Editorial relationships](case-001-r11-1-editorial.md) · [R11](case-001-r11-results.md) · [Pilot](angell-narration-search-library.md)

**Keep human review.** On 48 reserved lines R11.1 accepted none of the 15 unsupported ones, where R11 accepted two. That does not make it safe. A probe written after the lock, aimed at relationships between familiar words, got 9 of 25 bad lines accepted, against 11 for R11. False warnings (9 lines) and missed details (7) also remain. The video, voice and existing cuts are unchanged. Nothing here measures storytelling quality.

## Why R11 failed

Traced line by line in the frozen selector before any change (trace.log).

| Failure | Deciding rule | Cause |
| --- | --- | --- |
| "Angell membahas hak siswa dan sudah setahun memimpin SD itu." | `hak siswa` on V returns supported | One verdict for the whole line. The first safe phrase ended the check, and "setahun memimpin" was not in the vocabulary, so nothing raised it. |
| "Foto bukan bukti, tapi Angell resmi diangkat bulan Desember." | `bukan bukti` returns supported | A negation in one clause cleared the next one. |
| Reserved 1 and 3, missed scarf | Full-sentence templates | A guess counted only in a few fixed shapes. |
| Reserved 5 and 7, missed label and false warning | Attribution list | "menulis", "jawaban Angell" and "memimpin sekolah dasar" were unknown. The warning then blocked the picture. |
| Reserved 6, false warning | Same as 5 | Omit was right, the claim verdict was not. |
| Reserved 10, false warning | Any "pengangkatan" is a claim | The negation was ignored. |
| Reserved 13, false warning | No match falls to review | There was no category for edit notes. |

## What changed

review.py (272 lines, standard library) splits a line into clauses and returns for each one the kind (assertion, reported, question, instruction, caveat), status, who says it, the attached sources that establish it, their dates and a reason. The line takes its worst clause. The picture is chosen afterwards and cannot change a claim. Evidence is a separate input from the nominated picture. A clause passes only if every word is recognized and the attached source carries each fact. Unknown wording goes to review.

The rules contain Indonesian vocabulary and the Angell inventory, including the two short texts visible in her photos. They contain no case IDs or expected answers. The inventory, attached evidence, speaker, crops and beat order are still supplied by hand.

## Results

Known rows are the 102 earlier cases. Development is 40 new cases by the implementer. Reserved is 48 cases by a separate Claude agent that received only the decision key, frozen before review.py existed and opened once after the lock. Same model family, no human labels. The author's session context also contained the two published R11 failure sentences. It reported not copying them.

| Lines | Rule | Claim verdict | Picture | Unsupported accepted | Missed reviews | False warnings | False inserts | Missed details |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Known 102 | R11 | 43/50 | 98 | 2 | 0 | 5 | 0 | 4 |
| Known 102 | R11.1 | 50/50 | 102 | 0 | 0 | 0 | 0 | 0 |
| Development 40 | R11 | 19 | 36 | 5 | 3 | 9 | 1 | 3 |
| Development 40 | R11.1 | 40 | 40 | 0 | 0 | 0 | 0 | 0 |
| **Reserved 48** | R11 | 26 | 37 | 2 of 15 | 1 of 11 | 11 of 22 | 0 | 11 of 11 |
| **Reserved 48** | R11.1 | 35 | 41 | 0 of 15 | 0 of 11 | 9 of 22 | 0 | 7 of 11 |

Only 50 known rows have a three-level label. The other 52 are yes/no warnings, and R11.1 got all 52. Known and development scores show fitting, not transfer.

| Reserved clauses, 69 | R11 | R11.1 |
| --- | ---: | ---: |
| Correct status | 33 | 45 |
| Unsupported accepted, of 16 | 2 | 0 |
| Missed reviews, of 12 | 1 | 0 |
| False warnings, of 41 | 25 | 18 |
| Review confused with unsupported | 8 | 6 |
| Correct kind | not produced | 57 |
| Exact evidence, of 24 factual clauses | not produced | 9 |
| Wrong source on an accepted clause | not produced | 0 |

R11 gives one verdict per line, so each of its clauses receives that verdict. It also has no evidence input. In 45 of 48 rows the evidence equals the nominated picture and inputs match fully. In the other three R11 sees less.

Same sentence with different evidence: 4 of 7 pairs fully right, against 2 for R11 on the claim verdict. Lines mixing statuses: 8 of 11 right overall but only 3 of 11 with every clause right.

Zero of 15 is a small sample. The true rate could still be about 18 percent (one-sided 95 percent bound), and these lines are not a random sample of real scripts.

## Dangerous failures after the lock

postlock.py holds 25 lines written by the implementer after opening the reserved set, outside every table above. All were meant to be stopped. Nine passed:

- "Kata Angell, sekolah di desa itu punya dia." Ownership invented.
- "Angell peduli hak siswa sekolahnya di desa." Her school moved to a village.
- "Kata Angell, ia kepala sekolah lagi." and "…sudah saatnya ia kepala sekolah." History and ambition invented.
- "Angell bilang cuma dia kepala sekolah di sana." Exclusivity invented.
- "Angell membahas hak siswa sampai hari ini." Duration invented.
- "Angell bilang ia masih kepala sekolah." Continuity invented.
- "Angell bercanda soal ambil alih sekolah." Her joke changed.
- "Angell bilang ia sekarang kepala sekolah." Arguable.

Cause: unknown words stop a clause, but known words in a new relationship do not. The rules see "sekolah", "desa" and "Angell", not who owns what. More vocabulary will not fix this and may widen the gap. Not repaired here.

## Other reserved failures

- **"Kepala SD".** A pattern error left this ordinary phrase unread. It appears in eight rows and contributed to four of the nine false warnings and four of the seven missed details. The development cases never used it. Listed, not fixed, because the set is open.
- **Joined clauses kept together.** Rows 5, 6, 9, 10, 22, 34, 38, 40 and 46. Verdicts stay cautious but blame the wrong half.
- **Misleading words.** "Naik mobil", "artinya", "foto resmi" and "mau" raised warnings. "Diangkat jadi ketua regu" and "bukan promosi ya" blocked a wanted detail.
- **Too mild.** "Ngebantah", a blazer as a sign of importance, and a car as proof of a high position went to review instead of unsupported.

The author marked 12 labels as debatable: 4, 6, 8, 9, 10, 19, 23, 27, 34, 38, 40 and 42. I also question row 23, where "beneran kepala SD" is labelled review. No label was changed.

## Manual and automatic

Automatic: clause splitting, kind, status, source binding, one detail or hold for a picture someone already nominated. Manual: reading the posts, the inventory, beats, shot order, every editorial relationship, the paper edits and all labels. The prototype found neither the weak turn at f450 nor the promotion the pictures suggest there.

## Reproduction

Research 39baf92a. Python 3.13. Scratch %TEMP%/adrie-DhNarQlkwc5/cuts-20261225-r11-1. SHA-256:

- FROZEN.sha256 437693653db7c1f2c65ec27eff88044f7e9385e17e3cb18aff0a912fb2e962f9 covers key.md, dev.json, reserved.json, tests and the R11 copy. Frozen 13:40:18 WIB.
- reserved.json a9186b36e3650f1733c7858c1cc6fbfd45ad0d045332ac11adcc3c0f11547863.
- LOGIC.sha256 123c2723f984ba405b4f719c8c6af98cd7cf3c27ff0edc48c3323aeba03dc059, locked 13:42:13 WIB. review.py 1dbf8b8389734345951a4aba87de814673c74cb1337c1c02d7415a960534fb2b.
- results.json 1d29c89dac5640fe47d09011427153e443f316a66394a0d1c951502766c6d3bc.

Red stage: 10 tests against R11 behind the new interface, 56 failures and 1 error (red.log). The implementer's probes then exposed nine accepted modal and quantity claims (probe-red.log), fixed before the lock. Green: 14 tests.

`bash repeat.sh` (exit 0) makes a fresh copy, runs `rtk python -m unittest discover` in R10 (3 tests), R11 (2) and R11.1 (14), repeats the evaluation and compares results byte for byte, including the three original R11 result files. Four `rtk node test.cjs` timeline checks passed (480 paired, 600, 600, 690 states). All 24,431 earlier files in the case folder kept their hashes, including Angell-Narasi.mp4 b51cb893dc2899866459613e1be60d38e7a6b86009933835baed3adadd62c24d.

No product tests, render, narration, download, provider call or audience contact. One separate agent in the same Claude session wrote the reserved cases.

## Next steps

- **Reviewer decision on the approach.** Word rules now fail on relationships. Either keep R11.1 as a warning list for a human, or plan R11.2 around explicit who-did-what records, with fresh reserved cases. The present reserved set and the 25 probes become known regressions. "Kepala SD" is the first repair.
- **Editorial decision.** Choose whether to render paper edits A, B and C against the pilot. Rendering needs its own approval. Version D also needs a new recording.
- **Human validation.** A 1x viewing, then first-time viewers. Not started.
- **R12 bounded asset research.** Still separate, with rights and no-insert controls.
- **Separate gates.** Audience contact, new material, provider use, imports, rendering, narration, product code, commit, push, PR, merge, deployment and publication each need their own authorization.
