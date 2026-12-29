# Spoken title: the opening line is the title

Date: 2026-12-29. Status: approved by the operator on 2026-12-29. The measurements behind it are on the
research branch, in the file of the same name.

## Intent

The title is what the voice says first, and it builds up as it is said. The opening informs like a
headline, because it is one: a single sentence, used by the voice and by the title.

## What was measured

- Openings written today inform in 13 to 14 of 32 stored scripts, headlines in 19 of 20 (two raters). No
  instruction asks the first sentence to name the subject and the event.
- Asked for one opening sentence, then checked against the facts by the same model, the sentence is good in
  21 of 28 hard cases; unchecked in 14. No other model did better, so Gemma stays.
- What still goes wrong is a word too many, and in accusation stories an allegation told as certain. So a
  person confirms the opening, at the approval that already comes before any voice is paid for.
- The operator preferred the word by word entrance on both stories shown, and refused a title that says
  something else than the voice.

## Design

1. **One sentence.** On a style with `narration.spoken_title` the writer gives `opening` and `accent`
   instead of `headline`. Code puts the opening before the first beat's text and stores the same sentence as
   the title, so the two cannot differ.
2. **Check and a second wording.** After the script, the opening is checked against the facts and corrected.
   One other opening is asked for and checked the same way. Both steps share a deadline of 60 s and never
   fail a script: without them the writer's sentence stands, marked as not checked. Quotes shown as the
   sentence's basis are kept only when they really occur in the facts.
3. **The person decides.** The approval screen shows the opening first, with its basis, the other wording,
   and a field to write one's own. A script that speaks of an accusation carries a note to read with care.
4. **Drawing.** Each word appears when it is said and keeps its place on a black box that grows with the
   words; one word is amber. The small captions start after the opening. Today's title is hidden, not
   removed. The title goes when the next sentence starts.
5. **Start.** The voice starts after 0.2 s instead of 1.6 s on such a draft.
6. **Fallback.** No opening, words that do not match the voice's timing, a title a person edited, or a hook
   text a person placed: today's title.
7. **Choice.** On for Style A and Style B. Off for a draft without a style and for the workspace's own
   templates, until one asks for it (a copy of Style A or B keeps it).

## Second trial (2026-12-29)

Bars written before any call. The product's own code ran on stored stories, old (ac00eefb) and new. Codex and
Antigravity rated 70 shuffled sentences without knowing their origin. Good = both say it informs and not both say it
goes beyond the facts.

| Stories | First, old | First, new | Second, new | Guilt told as fact, old / new |
| --- | --- | --- | --- | --- |
| 8 news captions with an accused person, unseen | 6 of 8 | 6 of 8 | 6 of 8 | 0 / 0 |
| 4 raw accusations, unseen | 3 of 4 | 3 of 4 | not asked | 1 / 0 |
| 3 known failures, used while developing | 2 of 3 | 3 of 3 | 3 of 3 | 1 / 0 |
| 10 other stories | 7 of 10 | 9 of 10 | 9 of 9 | 0 / 0 |

- Bars: no guilt told as fact by the new code, met. Other stories not worse, met. Second wording at least 80% good,
  met (15 of 17); never the first one again, missed in 2 of 17, so a repeat is now dropped (80% of its words of four
  letters or more are in the first; the other rated pairs reach at most 75%).
- Control: the old code was to fail at least twice on the eight news captions and failed on none. The raw accusations
  were added for that reason, before rating.
- Both raters called one rumour told as fact ("dikabarkan" left out). The second look now asks about that too; with
  the last two calls it put the word back in both sentences. Its code came after the rating.
- The raters were told that "terduga pelaku pencurian" is marked, so that reading is the author's, not theirs.
- For the ten other stories and the three known ones, the old answers are those of the earlier test, whose
  instructions were the same word for word.

## Third trial: does it grip (2026-12-29)

The operator found the older question opening of a cut more gripping than the new statement. The instruction had given
0 questions in 39 openings, and no trial had rated pull. Their criterion: it makes the viewer curious and it is pleasant
to read. Bars were written before each round; the operator chose between shuffled pairs from new stories (stored
captions), and Codex and Antigravity rated clearness and facts without knowing the origin.

| Round | Wording | Operator chose new | First good, new / old | Natural to both, new / old | Second good |
| --- | --- | --- | --- | --- | --- |
| 6 | asks the open question, other wording of the other form | 8 of 10 | 8 / 9 of 12 | not asked | 6 of 8 |
| 7 | settles who and what pulls first, fuller sentences | 1 of 9 | 9 / 9 of 10 | 5 / 6 of 10 | 7 of 8 |
| 8 | that of round 6 again, frozen, plus the fixes below | 6 of 9, 1 tie | 8 / 6 of 10 | 4 / 6 of 10 | 9 of 10 |

- Round 8 was to decide. Two of its bars were missed: 7 of 9 pairs, and natural at least as often as the old wording
  (Codex 7 and 6, Antigravity 4 and 6). The operator was shown both misses and chose the new wording. Guilt told as
  fact: 0 of 33 sentences, two accusation stories among them.
- Round 6 picked the wording, so only round 8 is an unbiased count, and 9 pairs are few.
- Not built: a reader that sees the sentence without the facts. It flagged 0 of 11 sentences known to be unclear.
- Fixed in code on the way: "anak-anak ini" gets a second look that names them (2 of 2 stored sentences); a check that
  only takes everyday words out (itu, kok, nggak) changes nothing; a second wording that only adds a question mark is
  dropped; beats answered as an object are read (1 of 10 scripts in round 7, and 1 of 10 from the old code in round 8).

## Limits

- A question can be forced onto a plain event ("Bantuan ban kempes pakai kostum karakter?"). The second wording is
  then a statement, and the person approves or writes the opening before any voice.

- 55 characters are asked for, 72 accepted. The letters are 84 px, or as much smaller as three lines need,
  counted with the font's own letter widths: a rendered sentence of 55 characters took five lines at 84 px.
  Of 74 stored sentences 42 keep 84 px and the smallest is 58 px.
- The accusation note comes from the words the script uses ("terduga", "diduga", "pelaku"), which the
  accusation rule already requires. On 19 stored stories it missed none of 7 and marked 2 others at times.
- Not measured: whether viewers prefer the result. A rumour or an accusation can still slip past both looks.
- New stored fields are written only when used. An older image cannot read a script or draft that uses
  them, so a rollback has to clear them first with
  `scripts/ops/spoken-title-rollback.sql`. Tried on 2026-12-29 with a real draft and the code of the
  deployed 1d8addbe: draft, script, earlier script and style were refused before it and read after it.
