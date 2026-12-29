# Hold a picture while the sentence stays on the same thing

Date: 2026-12-30. Size: small. The operator chose the held version of two cuts of one draft (Hold-1, B) and handed over the decisions for the night.
That version was cut by hand. This design makes Adrie do it, switched off until the operator has judged cuts it made by itself.

## Why

Measured on 2026-12-30:

- In 32 stored drafts the middle picture lasts 2.33 s and 64 of 100 pictures last under 2.5 s. The rhythm is the style's (0.9 to 2.4 s), whatever is said.
- In seven archived reference reels (threshold 0.3, which finds exactly the three known cuts of an eighth) the middle picture lasts 1.93 s, one in ten stays 6 s or
  longer, and pictures of 4 s and more fill 48% of the time. The reference is not slower. It varies: lists are cut fast, a payoff or a text stays.
- The operator's preferred cut holds 4.4 s on average and 6.6 s at most.

So the length of a picture has to come from what is said. A longer fixed rhythm would miss that.

## Approaches

1. **A question of its own, per phrase (chosen).** Is this phrase still about what the phrase before it is about? One text-only call to the script model, about USD 0.0003 a
   draft. The planner's own prompt, and so today's picture choice, stays as it is.
   First tried inside the picture planner's prompt, which costs no extra call: 55% and, reworded, 56% of the agreed practice labels right, against 90% for the separate question.
2. Merge phrases in code by length or sentence end. No model, but blind to the content, which is the point of the change.
3. Raise the style's longest shot. One number, but it slows lists down too and moves the cards.

## What changes

- `CutRules.hold_seconds: float | None = None`. The longest a picture may be held. None, the default and the value in both built-in styles, is today's behaviour, with
  the planner's question unchanged word for word.
- With a value, `HoldModel` asks the question after the plan is made and stored. `PlanPhrase.hold: bool = False` keeps the answer, also on a revoice with the same words.
- In `assign_beat` a held phrase adds its time to the picture before instead of taking one of its own, as long as that picture's own scene lasts and the total stays within
  `hold_seconds`. When either ends, the phrase takes the next best picture of the one it held, or today's fallback.
- A card on a held phrase enters over the held picture and lasts its own phrase, as today. A card that fills the screen is itself the picture, so a held phrase keeps it.
- `PlanShot.take: tuple[float, float] | None = None`: long takes are cut into pieces of about 3 s for choosing. A held picture may run through the pieces of its take, starting earlier
  when the chosen piece is near the end, and never over a piece already shown or one a soundbite needs. The stored shots do not say which pieces belong together; neighbours of
  exactly one length are taken as one take, so two real takes of one length read as one.
- Never held: the first phrase of a beat and a soundbite. A held phrase still gets its own best picture from the planner, used when the hold cannot go on.
- `DraftPlan.holds`: whether the question was answered. A plan made without it keeps its pictures and gets only the question once a style holds.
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
3. Two automatic cuts of stories other than KRL, each beside today's cut with the same voice, for the operator.
