# Angell D · Can Adrie's own models say when a real picture is safe?

[Roadmap](ROADMAP.md) · 2026-12-27 · Real pictures, paid test · [The paper test before it](case-001-d-photo-meaning-results.md)

**No. Neither model met the bar, so the product change is not planned.** The two models fail differently. Gemini 3.1 Flash Lite shows some spoiling pictures too early. Qwen 3.7 Flash protects the reveal almost perfectly but also holds back about half of the harmless pictures.

## Setup

- Eight short Indonesian narrations with 35 pictures from the local reference reels and six prepared Angell crops: 18 photos, 11 video shots, 6 cards.
- A separate Codex worker chose the pictures and wrote the narrations and the key. The first key was sent back once, because several "clear" answers were only previews of an ordinary scene. The operator accepted the second key, moved one card to arguable and accepted its replacement.
- 33 pictures count: 11 with a definite wait, 3 that should never be shown and 19 harmless. Five of them turn on small text.
- The request, picture sizes, client and data policy are those planned for the product. Each model ran alone, twice. Key, pictures, prompt and bar were locked before the first answer.

## Result

| | Bar | Gemini, both runs | Qwen, run 1 | Qwen, run 2 |
|---|---:|---:|---:|---:|
| Clear pictures shown too early | 0 | 3 | 1 | 0 |
| Harmless pictures held back | 1 in 10 | 8 of 18 | 11 of 19 | 9 of 19 |
| Definite waits right or one phrase late | 8 in 10 | 7 of 9 | 10 of 11 | 11 of 11 |
| Stories without a usable answer | 0 | 1 | 0 | 0 |
| Passed | | no | no | no |

## What went wrong

- **Gemini missed decisive text.** It answered for the shoe card and the comment card as if the small line and the like count were not there, and did not report a large on-screen claim that the narration never makes. For one story it returned a bare list instead of the requested object, with the same text all four times. That story counts as failed. Read by hand, its answer also shows one picture a phrase too early.
- **Qwen read all five small-text pictures correctly in both runs.** Its single early answer was one phrase early.
- **Both confused "safe" with "matches the voice".** Most reasons for holding a harmless picture say that its content is mentioned only later, or never. Qwen answered "never" for four and five harmless pictures in the two runs, for example because a subtitle or a person in the picture is not named by the narrator. Both held back Angell's scout uniform photo, which does not give away her job.
- Gemini gave identical answers twice. Qwen changed 5 of 35.

## What this does and does not show

- The perfect score on paper did not carry over. That test used written descriptions and larger models.
- Seeing the picture is not the main obstacle for Qwen. Understanding the question is. The prompt did say that a picture which only raises a question or sets the place is safe, and this was not enough.
- The bar counts a harmless picture as held back even when it is delayed by one phrase. A picture is often chosen for the phrase it matches, so some of these delays might not be visible in an edit. This was not measured and does not change the verdict.
- 35 pictures from nine sources are a screen, not an error rate. One worker proposed the key, and the pictures come mostly from one creator's edits.
- No picture was chosen or placed, and no draft was made.

## Record

Recorded cost USD 0.038 for 34 answers, two of them repeats of the failed story. Up to four more requests broke off when the test script reused a closed connection. Their cost is unknown, about USD 0.001 each at the usual size. The script was fixed after six answers had been saved and before any was compared with the key. Prompt, request and scoring did not change.

Private archive `D:/Adrie-Research-Archive/Editorial-Intelligence/D-photo-real` holds pictures, narrations, key, answers, scripts and locks. All 23 script tests pass. Two clean copies scored identically, results SHA-256 `21acfc5a92eb10cb335c11af0456e442e77f1e4938f8b0f400bf7f1e6f29cdb1`. No product code, download or render.

## Next steps

1. Operator decision: stop here, or one new small test. The most promising one asks what new fact a picture gives away and which phrase says it, and lets plain code treat "no new fact" as safe. It needs new pictures, because these have now been used, and its own approval.
2. Until then creator photos stay as they are in Adrie, and the approved product design is on hold.
3. Separate decisions: the closing quotation mark in the phrase splitter, fetching every photo of a post, and opening a photo by parts.
4. Still open: first-view recall, August and school location, attribution and reading time. Myinstants stays parked. Commit, push, PR, merge, deployment, render, sources, providers, viewer contact and product edits each need separate approval. D stays the reference and Stage 2 stays open.
