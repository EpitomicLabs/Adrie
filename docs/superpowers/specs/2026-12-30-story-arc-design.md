# Settle the story before writing it, and end on what is now known

Date: 2026-12-30. Size: small. Step 5 of the research roadmap; the operator handed over the decisions for the night. Switched off until the operator has compared two versions.

## Why

- Today's prompt asks the last part for "why this matters to the viewer, with no new fact", and Style A's own prompt for a short opinion. In 11 to 12 of 14 stored stories two blind raters
  called the ending general: a warning, a moral or a call to care that would fit another story.
- The reference reels end on the person, thing or words they opened with, seen differently.

## Approaches

1. **The writer settles four things first, in the same answer (chosen):** the question the opening raises, the evidence in order, the one fact that changes the view, and the ending. No
   extra call.
2. A call of its own for the arc, then the script. Clearer to test, but one more call and a longer wait. Kept for when the first is not enough.
3. Only forbid general endings. Cheapest, but it says what not to do and leaves the last part empty.

## What changes

- `NarrationRules.story_arc: bool`, off by default and in both built-in styles, left out of stored data while off.
- With it on, the request holds the arc instruction, the last part's guide becomes the change and the ending, and the answer holds `arc`. The parser ignores that field; nothing stores it.
- A part that tells another incident still tells it, and then ends the arc.
- **A script that is too short** is shown to the writer with what to add. Today's second try only names the number of words, and the writer starts over. This applies only with the arc on: the new
  wording was not tested with today's prompt.

## How it was judged

Two blind raters, 14 stored stories, bars written before each run. In the first exam the arc passed three bars and missed the length (6 of 14 under 0.8 of the wanted words). With the new second
try, same stories, new letters:

| | today | arc |
|---|---|---|
| too short, at most 2 | 1 | 2 |
| general ending by both raters, at most 1 | 11 | 0 |
| preferred by both | 2 | 10 |
| statements without a basis, each rater | 40 / 26 | 31 / 21 |

Not proven: stories the wording has not seen, since all stored ones are used, and how it sounds as a video. In both arms 13 of 14 scripts hold a statement both raters call baseless. That is an
open fault of the script as a whole, not of the arc.

## Failure and way back

An answer without `arc` is used like any other. Setting the value back to false restores today's request word for word. An older image refuses a style that has it on, so set it back before a rollback.

The exam wording is what the product sends: for the 11 of the 14 stories whose draft has a style the request is the same word for word. The other three have no style, and a draft without
one keeps the project prompt and no arc.

## After the operator's choice, 2026-12-30

The operator preferred the version with the arc on a Style A story. On in Style A. Off in Style B: both raters preferred its two exam stories without the arc, and its own prompt closes on
the opening metaphor.
