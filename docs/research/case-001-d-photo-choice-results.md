# Angell D · Can Adrie choose, hold and hold back creator photos?

[Roadmap](ROADMAP.md) · 2026-12-27 · Offline prototype outside the product · [Earlier reuse test](case-001-d-reuse-results.md)

**Stay in research. Holding a photo works. The rule that should keep a photo from giving the answer away does not.** It looked right on Angell, whose words it was designed around. On new stories it caught one of the four pictures that had to wait. Three of those four were expected to be caught. The fourth was a synonym, declared in advance as a likely miss.

Keep D as the reference and Stage 2 open.

## What was compared

Each story ran three ways with the same photo proposals and the same voice timing.

| Version | What it does |
|---|---|
| Today | Photos are never offered |
| Offer | A photo can be picked for one phrase |
| Full | A photo can also stay through neighboring phrases, and waits when its visible words match at least half of a phrase's new words |

## Eight new stories

A separate agent wrote the stories and the answer key without being told the rule. The rule was locked before the stories existed and was not changed after scoring. At 30 frames per second the stories total 3,770 frames.

| | Today | Offer | Full |
|---|---:|---:|---:|
| Frames where a photo gives something away | 0 | 192 | **300** |
| Frames where the background video gives something away, unmarked | 396 | 252 | 60 |
| Phrases showing what the key wanted, of 57 | 24 | 33 | 46 |
| Stories that match the key throughout, of 8 | 1 | 1 | 4 |

**The full version leaks more photo frames than the simple one.** When the rule misses a giveaway, holding keeps the mistake on screen. In the sisters story one early phrase became four, from 72 to 240 frames.

### What went wrong

| Story | What happened | Why |
|---|---|---|
| Lost ring | The photo "Cincin ketemu di dalam roti" opened the story, 60 frames | The voice says "rotinya", the photo says "roti". "Dalam" is on the planner's ignore list and "cincin" had already been said, so nothing matched. |
| Grandfather's race | The background video "KAKEK 71 TAHUN JUARA 1" stayed on for 60 frames, with no request for review | The voice says "tujuh puluh satu" and "pertamanya". Only "juara" matched, one word of three. |
| Fish market | A harmless market sign was held back for one phrase, 72 frames | "Ikan", "setiap" and "pagi" are ordinary words on both sides. |
| Sisters | "Dulu berbagi rahim" was shown from the start, 240 frames | Same meaning in different words. The declared weakness. |

One of nine harmless pictures with text was held back. The one correct catch, a chat screenshot naming the man who paid, matched three words of six. That is exactly the limit, so one more new word in the sentence would have released it.

### What worked

- Every photo choice reached the draft, 87 of 87 across all runs. The product's draft writer accepts a still picture.
- All 13 holds became one clip after joining.
- The picture changed at the right phrase in the bus story, and no photo was forced into the chili story.
- The photo with unreadable text was never shown in the full version. The simple version showed it for 72 frames.

## Angell, a development case only

| Input | Today | Offer | Full |
|---|---|---|---|
| Whole photos | Background shows the role for 243 frames | 31 photo and 158 background frames too early | None too early |
| With the prepared crops, August text covered | None too early, no photos | 31 photo frames too early | None too early |

With whole photos the full version opens on the car selfie, cuts to the Scout exchange at 243 and to the formal portrait at 329. With the crops it opens on the question. This order is plausible, but the rule was written with these words in view. The new stories show how little that proves.

**The portrait comes 31 frames later than in D**, at 329 instead of 298. There are two separate reasons:

1. The rule waits for "tertulis kepala sekolah SD".
2. The product never offers a cut at 298. It closes a phrase on a full stop, but in `kok.”` the closing quotation mark hides it. "Kepala sekolah aja kok." and "Di foto berikutnya," therefore become one phrase. With the quotation marks removed, the phrase starts at 298 and only the first reason remains.

The second reason is a product finding that does not depend on this prototype. [The phrase splitter](../../control-plane/src/adrie_control_plane/domain/planner.py) checks only the last character. How often real narration contains quotation marks was not measured.

## What was imitated

- **Choosing.** Written proposals stood in for the model. No model looked at a picture.
- **One use per draft.** Each phrase received its own copy of the photo entry, which avoids the product's rule that a shot is used once.
- **Joining.** The product writes one clip per phrase. The prototype joined them afterwards. The draft's own record then no longer matches, so from reading the code the product would treat that beat as edited by hand at the next voice change. A real version has to join before the record is written.
- **Style B only**, which does not move pictures and darkens them by 45%.

## Limits

- Eight short invented stories and one set of keys. The counts describe these cases and are not error rates.
- The story writer is a model from the same family. The project's instruction and memory files were loaded into its context automatically. It reported not using them. The prompt described the eight situations, including the synonym.
- The key's preferred picture is one editor's opinion. Giveaway frames are the stronger measure.
- No fresh reviewer checked the prototype. The author reviewed it.
- No picture was rendered or viewed. Nothing here says that viewers would prefer the result.

## Decision

The design asked for no giveaway from known text, one clip per hold, and new stories that follow their keys. Only the second condition was met.

- **Do not tune the word rule.** Handling "-nya" and numbers would repair two of these stories after seeing them. It would not address meaning, and [the earlier attribution test](case-001-d-attribution-results.md) also failed on new wording.
- **Keep the hold, but not without a working guard**, because holding makes a miss last longer.
- **Next question:** can a reader who understands meaning say from which phrase a picture is safe? The product already asks a vision model to choose pictures, so this could become one more answer in the same request. It can first be tested on paper with new stories. These eight are now used up as unseen evidence.

## Reproduction

Private archive `D:/Adrie-Research-Archive/Editorial-Intelligence/D-photo-choice`. Copy the Python files, `angell.json`, `reserve.json`, the three `.lock` files and `go.sh` into an empty folder, then run in WSL:

```text
bash go.sh -B -m unittest discover -v
bash go.sh -B -X utf8 evaluate.py
```

Against empty versions 13 of 14, 6 of 7 and 7 of 7 tests failed first. The two that passed check that something does not happen. All 28 pass now. Two clean copies gave identical results, SHA-256 `4762dc3a8f80004a71fe443054e67886e9ec31ef11551d9036661dd3b4085eee`. `explain.py` and `after.py` were written after scoring and change nothing. The product's own test suite was not run because no product code changed.

## Next steps

1. Operator decision: test on paper whether a reader of meaning can decide when a picture is safe. It needs new stories and one or more separate agents, so it needs its own approval.
2. Operator decision: whether the closing-quotation-mark finding should become a small product fix.
3. Still open: joining inside the product, fetching every image of a photo post, opening a photo by parts, first-view recall, August and school location, attribution and reading time. Myinstants stays parked.
4. Commit, push, PR, merge, deployment, render, audio, sources, providers, viewer contact and product edits each need separate approval.
