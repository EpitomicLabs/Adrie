# Hold a picture while the sentence stays on the same thing

Date: 2026-12-30. Size: small. The operator chose the held version of two cuts of one draft (Hold-1, B) and handed over the decisions for the night.
That version was cut by hand. This design makes Adrie do it, switched off until the operator has judged cuts it made by itself.

## Why

Measured on 2026-12-30:

- **Corrected after the build.** The first count took every placed piece for a picture. Pieces of one source that run on without a jump look like one picture. Counted as
  seen, 374 pictures of 27 stored styled drafts last 2.37 s in the middle, and pictures of 4 s and more fill 47% of the time.
- In seven archived reference reels (threshold 0.3, which finds exactly the three known cuts of an eighth) the middle picture lasts 1.93 s and pictures of 4 s and more fill 48%.
  So today's cuts are neither faster nor more even than the reference, and the numbers alone are no reason for this change. The reason is the operator's choice between two cuts.
- The operator's preferred cut holds 4.4 s on average and 6.6 s at most.

What the numbers cannot show is when a picture stays. Today it stays where the main video happens to run on; here it stays because the sentence does.

## Approaches

1. **A question of its own, per phrase (chosen).** Is this phrase still about what the phrase before it is about? One text-only call to the script model, about USD 0.0003 a
   draft. The planner's own prompt, and so today's picture choice, stays as it is.
   First tried inside the picture planner's prompt, which costs no extra call: 55% and, reworded, 56% of the agreed practice labels right, against 90% for the separate question.
2. Merge phrases in code by length or sentence end. No model, but blind to the content, which is the point of the change.
3. Raise the style's longest shot. One number, but it slows lists down too and moves the cards.

## What changes

- `CutRules.hold_seconds: float | None = None`. The longest a picture may be held. None, the default and the value in both built-in styles, is today's behaviour, with
  the planner's question unchanged word for word.
- With a value, `HoldModel` asks the question after the plan is made and stored, in a step with a deadline of its own (25 s), so a slow answer cannot cost the plan.
  `PlanPhrase.hold: bool = False` keeps the answer, also on a revoice with the same words. An answer that leaves a phrase out counts as no answer.
- In `assign_beat` a held phrase adds its time to the picture before instead of taking one of its own, as long as that picture's own scene lasts and the total stays within
  `hold_seconds`. When either ends, the phrase takes the next best picture of the one it held, or today's fallback.
- A card on a held phrase enters over the held picture and lasts its own phrase, as today. A card that fills the screen is itself the picture, so a held phrase keeps it.
- `PlanShot.take: tuple[float, float] | None = None`: long takes are cut into pieces of about 3 s for choosing. A held picture may run through the pieces of its take, starting earlier
  when the chosen piece is near the end, and never over a piece already shown or one a soundbite needs. The stored shots do not say which pieces belong together; neighbours of
  exactly one length are taken as one take, so two real takes of one length read as one.
- Never held: the first phrase of a beat and a soundbite. A held phrase still gets its own best picture from the planner, used when the hold cannot go on.
- `BeatPlan.holds`: whether the question was answered, per beat, so a beat written again asks only for itself. A plan made without it keeps its pictures and gets only the question once a style holds.
- The running main video is held under the same limit, and only while it lasts. A held picture may repeat at most 0.1 s of what was shown, and it never moves a soundbite.
- The four new fields are left out of stored data when unused: the models refuse unknown fields, so an older image must still read what a newer one wrote.

## Not in this change

Returning to the opening picture, cards that outlast their phrase, and any change to built-in styles. A built-in style gets a value only after the operator has judged
automatic cuts of stories other than the one cut by hand.

## Failure and way back

No answer within 25 s, no key or an old plan means no hold, which is today's cut, and the question is asked again at the next write. Setting the value back to None restores today's
cut on the next write. An image older than this change cannot read a plan that holds; it then cuts on phrases without a plan, so clear those plans before such a rollback.

## How it is judged

1. Unit tests: off is byte for byte today's assignment; hold, limit, end of a take, card over a hold, soundbite, missing answer.
2. The answers on stored narrations against blind labels of two agents, text only. Bars, set before: at least 8 in 10 agreed labels right, at most 1 in 10 agreed `new` phrases held,
   at least half of the agreed `same` phrases held. Result on 9 drafts not used for wording: 137 of 155 right (88%), 2 of 53 held wrongly, 86 of 102 held. Passed.
3. Three automatic cuts of stories other than KRL, each beside today's cut with the same voice, for the operator.

## After the build

- **Review by Codex** found seven faults: the question shared the plan's deadline, an incomplete answer passed, one answer replaced the others, a hold repeated frames, shifted a
  soundbite, and ran the main video past its end or its limit. Each got a test that failed first. Deliberate breaks, 44 in the end, first went unnoticed in 12 cases; ten got a test, two were conditions
  without any effect and were removed.
- **The same exam through the product's own path:** 133 of 155 right (86%), 0 of 53 held wrongly, 80 of 102 held. All bars passed.
- **Nine automatic cuts**, same plan and voice: fewer pictures seen in each, 178 to 144 together, such as 25 to 17 in the burglary story (mean 2.11 s to 3.10 s). The count matches
  the cuts found in the rendered burglary and film award videos to within two.
- **Found on the way, in today's product:** a draft cut again with a plan that places fewer shots kept a black stretch where the old clips were longer: 3 of 9 replays, 1.1 to 4.6 s.
  Now the beat is filled to its last frame: 0 of 9.

## After the operator's choice, 2026-12-30

Three automatic pairs: the held version won in the theft and the film-prize story and lost in the flood story. In the flood story 2 of 7 held phrases covered a picture the planner had found in
another video, and that video (4.8 s) was never shown; in the film-prize story 1 of 4 (2.5 s); in the theft story 0 of 7. A small difference in three stories: a reason to try the rule, not proof of it. A held phrase with an unseen, long enough picture from another video therefore takes that picture. Darkness was checked first and is not the
difference: 42% and 45% of the flood story is dark in the two versions. Both built-in styles now hold, 7 s at most.
