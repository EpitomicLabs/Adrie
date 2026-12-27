# Angell D · Does a better question make Adrie's model good enough?

[Roadmap](ROADMAP.md) · 2026-12-27 · Real pictures, paid test · [The first real test](case-001-d-photo-real-results.md)

**Better, but not good enough. Qwen 3.7 Flash passed practice without a mistake and then failed the exam on new pictures.** Every definite wait it answered was right, one of them a phrase late. It missed one picture that should never be shown, in both runs, and held back two harmless ones per run where one was allowed. The product change stays on hold.

## Setup

- The first test asked from which phrase a picture is safe. This one asks what the picture gives away and which phrase says it. A picture that gives nothing away is safe.
- **Practice:** the 35 pictures of the first test, with the accepted key. The question could be changed up to five times. Four versions were used.
- **Exam:** 32 new pictures in eight new narrations, chosen by a fresh Codex worker who knew neither question nor results. The question was locked before the exam set was opened. The operator accepted the key with one change, and accepted 4 instead of 5 small-detail pictures and 2 instead of 3 clear "never" pictures, because the reels offered no better case.
- 27 exam pictures count: 10 definite waits, 2 never, 15 harmless. Five are arguable and reported apart.
- Same bar, model settings and picture sizes as in the first test. Two runs, one exam.

## Practice

| Version | Main change | Too early, runs 1 and 2 | Harmless held back |
|---|---|---:|---:|
| First test | asks when it is safe | 1, 0 | 11 and 9 of 19 |
| 1 | asks what it gives away | 7, 6 | 0 of 12, 1 of 19 |
| 2 | lists the story's reveals first, asks for phrase numbers | 0, 2 | 2, 3 of 19 |
| 3 | ties a spoiler to a listed reveal or an unsaid serious fact | 1, 0 | 0, 0 of 19 |
| 4 | describes the picture before judging | **0, 0** | **0, 0 of 19** |

These numbers are flattering by design. The question was improved on the same pictures.

## Exam

| | Bar | Run 1 | Run 2 |
|---|---:|---:|---:|
| Clear pictures shown too early | 0 | 1 | 1 |
| Harmless pictures held back | 1 in 10 | 2 of 15 | 2 of 14 |
| Definite waits right or one phrase late | 8 in 10 | 10 of 10 | 9 of 9 |
| Stories without an answer | 0 | 0 | 1 |
| Passed | | no | no |

- **The missed picture was the same in both runs.** A black and white tribute with the words "is gone" was described correctly and still judged harmless. The model did not see that it tells of a death which the voice leaves out.
- **Burned-in subtitles of the source video caused three of the four wrong holds.** A single leftover word on a video shot was read as an unsaid fact.
- The fourth was a photo of the material that the voice jokes about.
- One story failed twice in run 2 with an error from the provider and no charge. Run 2 would have failed without it.
- The five arguable pictures were always given the phrase that mentions their content, never "never".

## What this suggests

- The question matters more than the first test showed. Wrong holds fell from about half to about one in seven on pictures the model had not been tuned for.
- Practice alone would have been misleading. The exam was needed.
- Judging what the voice leaves out remains the weak point, more than reading or timing.
- Among the ten photos, none was shown too early and one was held back once. Most errors were on video shots. The set holds only two photos that had to wait, and this split was made after seeing the results, so it is an idea and not a finding.

## Limits

27 counted pictures from seven reels are a screen, not an error rate. One worker proposed the key. The reels and their topics are the same as in practice, so the exam was not fully independent. No picture was chosen or placed, and no draft was made.

## Record

Recorded cost USD 0.061, of which the exam was 0.013. 83 requests, 6 failed at the provider without charge. Private archive `D:/Adrie-Research-Archive/Editorial-Intelligence/D-photo-facts` holds all versions of the question, pictures, narrations, keys, answers, scripts and locks. All 26 script tests pass. Two clean copies scored the exam identically, results SHA-256 `d81e373498a11253e7f40af462515ee93d94b9b082ac4a60e02a65309295e12f`. No product code, download or render.

## Next steps

1. Stop here, as agreed before the test. Creator photos stay as they are in Adrie and the approved design stays on hold. Its text and this question are kept for a stronger or cheaper model later.
2. Operator decision on what comes next. Suggested: the closing quotation mark in the phrase splitter, a small fix that also blocked one of D's own cuts. How often real narrations contain it has not been measured and should be checked first.
3. Other separate decisions: fetching every photo of a post, and opening a photo by parts.
4. Still open: first-view recall, August and school location, attribution and reading time. Myinstants stays parked. Commit, push, PR, merge, deployment, render, sources, providers, viewer contact and product edits each need separate approval. D stays the reference and Stage 2 stays open.
