# Angell R11.2 | A critic for the cut, not the sentence

[Stage 2](ROADMAP.md) · [Editorial note](case-001-r11-2-editorial.md) · [R11.1](case-001-r11-1-results.md) · [Pilot](angell-narration-search-library.md)

**The prototype flags frame 450, but it did not discover the problem on its own.** It returned BRIDGE with the reason that the new source shows her changing clothes after talk of a job. The expected answer was not in its input. However, a person had to describe the blazer action by hand, and the rule that connects a stated job with changing clothes was written after the assignment had named this frame. It shows that the inference can be expressed and checked. It does not show editorial judgment.

Keep human review. On fresh lines the claim check improved only from 22 to 26 of 40. The pilot, its sound and all earlier files are unchanged.

## What frame 450 needed

One input was changed at a time (ablate.py).

| Input | Result at frame 450 |
| --- | --- |
| Everything supplied | BRIDGE, job change |
| Blazer action described as still or gesturing | No warning |
| Clothing outside the crop | No warning |
| Joke text removed, job statements kept | Same warning |
| Job statements removed, joke kept | Same warning |
| Both removed | No warning |
| Archive label removed | Same warning, because the line still gives a date |
| Label and date in the line both removed | Warning plus hidden chronology |
| R11.1, or this critic without earlier beats | Accepts the beat |

So it needed three things from a person: that Angell is in both pictures, that the clothing is visible, and that she is putting it on. It also needed earlier words about a job or taking over. It read those words itself.

The joke is not required, so the critic cannot say that the joke makes the cut worse. The distance from the joke to the question at 554 is **not recognized**. One frame or 600 give the same HOLD.

## What was built

Standard library Python in the scratch folder. No models, network or picture analysis.

- **claims.py, 160 lines.** Uses the frozen R11.1 word lists and adds relations: who holds the job, what is owned, where the school is, and words such as masih, lagi, sekarang, punya and satu-satunya.
- **critic.py, 101 lines.** Takes beats in edit order. Returns relation, possible false inferences with reasons, claim status, evidence, action and what is uncertain.

| Supplied by a person | Worked out by the prototype |
| --- | --- |
| Picture, who is in it, crop, clothing, action, legible text, label, length | Relation between the two pictures |
| Line, attached evidence, speaker | Subject, relation and object of each clause, status, exact source |
| Source dates and what each source states | Whether the date order is hidden |
| Edit order | Questions still open, whether a job was already stated |

The 13 pilot beats use only these fields. There is no field for an expected decision or risk, and a test enforces that. Frame numbers, case IDs and expected answers do not occur in the logic. The two short texts from her pictures remain in the inherited word lists.

## Reviewer findings

Reproduced on frozen R11.1 first, then turned into tests.

| Finding | Now |
| --- | --- |
| Missing evidence taken from the picture | Missing evidence goes to review. The picture never changes a claim |
| Missing speaker treated as Angell | Goes to review |
| One prediction credited for several clauses | One-to-one matching, with extra and missing clauses listed |
| Severity missing from the miss list | Listed, with every other mismatch |
| Relation words discarded | Checked as relations |
| "Kepala SD" unread | Read as role and level |

## Lines

Known: 102 earlier rows, 40 development, 48 formerly reserved, 25 probes. Reserved: new, by a separate author. Challenge: written after the lock to attack the code.

| | Known 215 | Development 28 | **Reserved 40** | Challenge 20 |
| --- | ---: | ---: | ---: | ---: |
| Correct status, R11.1 → R11.2 | 193 → 215 | 12 → 28 | **22 → 26** | 8 → 11 |
| Unsupported accepted | 0 → 0 of 45 | 2 → 0 of 8 | **1 → 0 of 12** | 3 → 3 of 10 |
| Other lines wrongly accepted | 9 → 0 | 4 → 0 | 0 → 0 | 0 → 0 |
| Safe lines flagged | 9 → 0 of 110 | 4 → 0 of 10 | **11 → 9 of 18** | 4 → 2 of 6 |
| Useful details found | 31 → 38 of 38 | 2 → 5 of 5 | 0 → 4 of 7 | none |
| Incorrect inserts | 0 → 1 | 1 → 0 | 0 → 0 | 0 → 0 |
| Exact clause split | 74 → 87 of 88 | 23 → 28 of 28 | 25 → 29 of 40 | 16 → 18 of 20 |
| Clause status, one to one | 94 → 120 of 123 | 13 → 35 of 35 | 26 → 34 of 60 | 7 → 12 of 22 |
| Exact evidence | 21 → 37 of 37 | 6 → 12 of 12 | 7 → 10 of 19 | 2 → 5 of 6 |
| Wrong evidence attached | 0 → 0 | 5 → 0 | 2 → 1 | 4 → 4 |
| Sent to review | 61 → 51 | 14 → 10 | 23 → 21 | 12 → 10 |

Known and development scores show fitting. Known includes 77 yes/no labels without three levels. Zero of 12 still allows a true rate up to about 22 percent (one-sided 95 percent bound).

Changing only the evidence: both verdicts right in 3 of 5 reserved pairs, against 2 for R11.1.

## Cuts

R11.1 has no opinion about cuts, so simple baselines stand in. "Attention" means OMIT, REVIEW or BRIDGE. N/A means the baseline cannot say it.

| Reserved, 48 cuts | Always hold | Always warn | Last beat alone | Last two beats | **Whole case** |
| --- | ---: | ---: | ---: | ---: | ---: |
| Attention right | 23 | 25 | 34 | 44 | **45** |
| Attention missed, of 25 | 25 | 0 | 11 | 1 | **0** |
| Needless attention, of 23 | 0 | 23 | 3 | 3 | **3** |
| Exact action | 2 | N/A | N/A | 37 | **42** |
| Exact relation | N/A | N/A | N/A | 39 | **46** |
| Risks missed, of 26 | N/A | N/A | 18 | 6 | **1** |
| False risks | N/A | N/A | 0 | 2 | **1** |
| Useful relations missed, of 19 | N/A | N/A | N/A | 6 | **1** |
| Incorrect inserts | 0 | N/A | N/A | 1 | **0** |
| Unnecessary bridges | 0 | N/A | N/A | 0 | **0** |
| Exact evidence | N/A | N/A | 43 | 43 | **43** |
| Sent to review | 0 | N/A | N/A | 12 | **12** |

**Earlier context matters.** It changed the output in 12 of the 22 reserved cases longer than two beats, raised exact actions from 37 to 42 and cut missed risks from 6 to 1.

**Why these numbers look better than they are.** Gold and code follow the same written rubric, and a person supplies the hard part: what is in each picture. The score says the code follows the rubric on new cases. It does not say the rubric matches viewers.

| Other cut sets, whole case | Development 40 | Challenge 18 |
| --- | ---: | ---: |
| Exact action | 40 | 14 |
| Exact relation | 40 | 14 |
| Risks missed | 0 of 19 | **4 of 12** |
| False risks | 0 | 1 |
| Incorrect inserts | 0 | 2 |

## Dangerous failures

**Lines accepted that should be stopped** (challenge):
- "Angell bilang ia kepala sekolah untuk kedua kalinya." A new way to say "again".
- "Di selfie itu Angell menulis kepala sekolah." Right words, wrong picture.
- "Angell menulis soal hak siswa di foto formalnya." Two true sources merged into one false statement.

**Cuts accepted that should be stopped** (challenge):
- "Belum jelas sejak kapan ia menjabat", then the blazer. A job mentioned inside a caveat does not count as stated.
- "Sebelum lanjut, …" over the undated August video. Any "sebelum" is taken as a date.

"Dari situ, …" as a hidden cause was also missed, though the line went to review for another reason.

**Reserved.** The missed risk is a remark by someone else over Angell's picture with nobody named. The false one is "Ini bukan momen ganti jabatan, ya.", a good bridging sentence that was read as a claim. Nine safe lines were flagged, mostly for everyday words such as "ngobrolin", "kemarin", "swafoto" and "konfirmasi". That is the old weakness: the critic stops when it meets an unknown word.

**Pilot.** One false warning at frame 294, one missed problem at 554, and no way to value a pause at 166.

**Not covered at all:** strength of an inference, two pictures on screen together, sound, rhythm, humour, or an action that starts later within one video.

## Labels under dispute

None was changed after predictions.

- Author, lines: 3, 4, 17, 18, 27 and 40 for kind, 5, 26 and 38 for status or split. Cuts: 6, 21, 27, 29, 31, 36, 37, 41 and 43.
- Mine: the key is unclear on whether "Angell cerita soal X" is an assertion or a report. The author and I chose differently, which costs kind points on both sides.
- Known row probes4, "Berapa harga jepit rambutnya?", says hold. The new key would show the hair clip. It counts as the one incorrect insert, and the regression test skips it by name.

## Authorship and contamination

Key, development set and challenge: the implementer. Reserved set: one separate Claude agent that worked only from the key and validator. Same model family, no human labels.

Its session context still contained the R11.2 assignment. It reported seeing R11.1 totals, the known weaknesses, four of the relation words and the phrase "frame-450 problem" without details. It saw no earlier sentences or code. It named lines 5, 6 and 11 as possibly influenced.

After the freeze and before the lock I changed the scorer once, so that closing punctuation is not a segmentation error, and added four tests. Key, sets and labels stayed the same. Some "previous picture" and "order" pairs change several descriptive fields, because another picture brings its own clothing and text. evaluate.py lists them.

## Reproduction

Research 39baf92a. Python 3.13. Scratch %TEMP%/adrie-DhNarQlkwc5/cuts-20261225-r11-2. Times are WIB.

| Step | Time | SHA-256 |
| --- | --- | --- |
| key.md | 14:05 | c6808871aa45324f63de3160dc8b74b8741c409b722a239f7bbdb1795b24fc68 |
| reserved_claims.json | 14:13 | 9915a512ee864e5af4f6a401a2ba3e2b666135e3a7f1a3f50fb03f4bcb1dc9da |
| reserved_cuts.json | 14:13 | 74747c2c02040af7c08109870c26cfbfb1c7e011d926da39351d92cdabebc04c |
| FROZEN.sha256 | 14:13 | eb0d2e264cac6b18402d16c3e228527de8a432e257dfe70d22ce8fbb7d8f7dfa |
| LOGIC.sha256, lock | 14:20 | 254a465136428283a30d43e4364b3e5378ac5d0152fb4902cf4514422efdfc68 |
| results-reserved.json | 14:20 | 47eb77af29a5d1b7b5dfd3b923207ec88d4cb083d3550fac36bdab1c687ccf4e |
| POSTLOCK.sha256 | after the lock | f3d20057462122b489d208649d57d966fd134e0d6fa352af56e223d2f506d68e |
| results-postlock.json | after the lock | c169ee1e68fd2a80ecf7f57bfe0d97cda5780e42789f96e7255345b7c4cab4c5 |
| results-known-dev.json | after the lock | 5f3a81d36c43bc3a43890de19c00a8838faf811393066df944d32afeeffab6da |

| Check | Result |
| --- | --- |
| Red stage, claims on frozen R11.1 | exit 1, 43 failures, 1 error |
| Red stage, cuts on an always-hold stub | exit 1, 44 failures, 1 error |
| `python -m unittest test_claims test_cuts` | exit 0, 24 tests |
| `python evaluate.py known dev`, `reserved`, `postlock` | exit 0 |
| `sh repeat.sh`, fresh folder | exit 0, 24 tests, 14 outputs byte-identical |
| `rtk python -m unittest discover` in the repository | **exit 5, 0 tests found.** The root has no unittest tests, so this is not a pass |
| `rtk git diff --check` | exit 0 |
| Four `node test.cjs` timeline checks | exit 0 |
| 24,431 files older than R11.1 | 0 changed |
| R11.1 frozen files, logic and results.json | unchanged |
| Angell-Narasi.mp4 | unchanged, b51cb893dc2899866459613e1be60d38e7a6b86009933835baed3adadd62c24d |

Mismatches: misses.log and results-*.json. No product tests, render, narration, download, provider call or audience contact. The code had a self-review only.

## Next steps

- **Reviewer.** Decide whether the critic is useful as a checklist for a human editor. More rules will not close the gap on unknown words. The next honest test is whether two people describe the same pictures in the same way and agree with the rubric.
- **Editorial experiment.** Pilot against version E with identical sound. Rendering needs its own approval, and so do viewers.
- **Open repairs, if work continues.** One source per statement, a job mentioned inside a caveat, "sebelum" as a date, setup and question as a pair.
- **Human 1x viewing and first-view recall.** Not started.
- **R12 bounded asset research.** Separate.
- **Separate gates.** Rendering, narration, audience contact, new material, provider use, imports, product code, commit, push, PR, merge, deployment and publication each need their own authorization.
