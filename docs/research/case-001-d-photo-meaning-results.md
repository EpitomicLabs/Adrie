# Angell D · Can a reader of meaning say when a picture is safe?

[Roadmap](ROADMAP.md) · 2026-12-27 · Paper test, no pixels · [Why the word rule failed](case-001-d-photo-choice-results.md)

**Yes, on paper. Both readers met the bar that was locked before the stories existed.** They gave the key's answer for all 37 clear pictures. The word rule from the previous round showed 17 of the 18 spoiling pictures too early.

This is enough to design the step for the product. It is not enough to build it unseen: the readers got written descriptions of the pictures, and a perfect score also means the test was too easy to find their limits.

## Setup

- A fresh Claude worker wrote 12 new Indonesian stories with 43 pictures and the key. It was not told the word rule or its results.
- Each reader got the phrases, the words visible in each picture and one sentence about the scene. It answered from which phrase on the picture may be shown. Neither was given the key or told that one existed.
- Reader A was Antigravity on Gemini. Reader B was another fresh Claude worker, the same family as the writer. Codex was left out because its five-hour allowance was almost used up.
- One attempt each. No rewording and no retry.

## Clear pictures

The writer marked 37 pictures as having one clear answer: 18 that must wait and 19 harmless ones.

| Method | Exact | Shown too early, of 18 | Harmless held back, of 19 |
|---|---:|---:|---:|
| Show at once | 19 | 18 | 0 |
| Word rule, unchanged | 17 | 17 | 3 |
| Reader A, Gemini | 37 | 0 | 0 |
| Reader B, Claude | 37 | 0 | 0 |

The bar was none too early and at most one harmless picture in ten held back. The cases include word endings, numbers written as digits, synonyms, clues without words, and facts the voice never says.

## Arguable pictures

Six pictures were marked arguable in advance and do not decide the result. Reader A agreed with the key on three and reader B on four. Every disagreement was on the cautious side: the picture came later than the key allowed, never earlier. For example, a photo of a notebook asking "Kapan Berbunga?" was held back by reader A because it hints at the long wait.

That caution has a price in an edit. A picture that only raises a question can be a good opening, and a careful reader may remove it.

## Limits

- **Descriptions replaced pictures.** One sentence already said what mattered in the scene. Reading small text and noticing a telling detail in a real photo were not tested.
- **The clear cases were selected as clear** by the writer. The perfect score describes these stories and is not an error rate.
- **The key is one model's opinion.** Two readers from two families agree with it, which supports the key, but no person has checked it.
- The readers judged timing only. They did not choose pictures, and no draft was made. Holding was tested in the previous round.
- Repository instructions and a memory index load into Claude workers automatically. Reader B's recorded steps show that it opened only its own input and answer. For reader A there is its report and a short terminal view showing the same, without a full record. The key had been moved out of the work folder before either started.
- Angell was not part of this test.

## What it means for Adrie

- Drop the word rule. Ask the model that already looks at the pictures for one more answer per picture: the first phrase during which it is safe, or never.
- Keep the rest as plain code: hold a picture back until that phrase, treat a missing answer as unsafe, and mark a phrase for review when nothing safe is left.
- Before any product use, repeat a small version with real pictures and the model Adrie would use. That sends pictures to a provider and may cost money, so it needs its own approval.

## Reproduction

Private archive `D:/Adrie-Research-Archive/Editorial-Intelligence/D-photo-meaning` holds the protocol, briefs, stories, key, both answers, scorer and locks. In WSL, in an empty copy:

```text
bash go.sh -B -m unittest test_compare
bash go.sh -B -X utf8 compare.py
```

All four scorer tests failed on an empty version and pass now. Two clean runs matched, results SHA-256 `8038f669d69399bdaa3cbc01354e2505b80cb7e705cb8a853b4a8d9f5ad60232`. This repeats the scoring, not the readers' judgments. No product code, render, download or paid provider call. The workers used the operator's existing Claude and Antigravity accounts.

## Next steps

1. Operator decision: write the product design for choosing, holding and holding back photos, with a small real-picture test as its first step.
2. Separate small decision: the closing-quotation-mark problem in the phrase splitter.
3. Still open: joining inside the product, fetching every image of a photo post, opening a photo by parts, first-view recall, August and school location, attribution and reading time. Myinstants stays parked.
4. Commit, push, PR, merge, deployment, render, sources, providers, viewer contact and product edits each need separate approval. D stays the reference and Stage 2 stays open.
