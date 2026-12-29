# Read a found clip's caption before it stands for the story

Status: approved under the operator's hand-over of 2026-12-30. Part one, "the story", came first; part
two, "another incident", after its last exam.

## Why

On a story about a company, the search also finds that company's other incidents. The rules in code
compare words, so a crash of the same bus company passes as this crash. Of 97 clips of real runs with
an agreed label 26 were not about the story; with new titles added, 36 of 171 were another incident.

## What changes

One text question per clip, to `google/gemma-4-31b-it`, before the clip is downloaded: does the
caption tell the story, another incident, the same people at another moment, or neither? A clip stays
when the answer is the same people, or the story with a tie: a detail besides the company, the kind of
case and general words that the caption shares with the story. Anything else is refused as off the
story. An answer that cannot be read refuses the clip as `vision_unavailable`.

It is asked only where words decide and can mislead: a searched clip, on a card whose company or group
has other incidents. It is not asked about a clip found by its picture, about a clip of an angle
beside the event, or about victims' reports in general, which the operator allowed.

## Approaches considered

- **Words in code only.** Three tries missed their bars: a caption can tell another crash with the
  same words.
- **The model's label alone.** It called "a crash of the same company" the story: 2 other incidents
  among 29 new clips, and before that 14 of 16 vague titles.
- **The day the clip was posted.** No help: all 6 vague titles wrongly called the story were posted on
  the story's day or the day before.
- **The label and a tie in code.** Chosen.

## Measured

Three blind raters (Codex, Antigravity, OpenCode); a label counts when two agree and none says the
opposite. The bars were written before the exam.

| | code today | with the reader | bar |
|---|---|---|---|
| another incident among the clips kept | 36 of 171 | 2 of 87 | 1 in 20 |
| kept and right, real runs | 71 of 97 | 64 of 68 | 9 in 10 |
| clips of the story that stay, real runs | 60 of 60 | 58 of 60 | 8 in 10 |

193 later captions, on which this part was never tuned: other incidents among the kept clips fell from
35 of 77 to 0 of 17. The product's own request, with a little reasoning, gave the same decision as the
exam on 250 of 258 clips, and kept 59 of the 60 clips of real stories. Three of 258 got no answer. A
clip costs about USD 0.0002 and 4 seconds.

## What it costs

On those later captions it also refuses 10 of the 24 clips of the story. They belong to stories whose
only subject is the company ("LRT Jabodebek tabrakan"): nothing in such a title tells one crash from
another. Such a run gets fewer clips instead of a wrong one.

## Part two: another incident ("Kejadian lain")

The operator's rule: another incident enters only as the same kind of case. The rule in code asks for
a known place or a day of its own and the same kind of case. Alone it was wrong on 4 of 20 clips in the
last exam and called the story itself another incident twice. The reader alone was wrong on 6 of 23 in
the exam before. So both must agree: the words name another place or day and the same kind of case, and
the reader says "another incident of the same kind". Without an answer the clip is refused.

Five exams were needed. The last one had 230 new captions and a rule locked beforehand: 16 let in, all
16 right. 0 of 16 can still hide a true share of up to about 17 in 100, so the "Kejadian lain" label
stays on screen and in Materials for the operator to check.

## Part three: whose other incident

The first live run admitted 0 of 194 clips: the model shared "armada taksi" instead of the company, whose
name stood in the entry beside it. Approaches: ask the model more strictly (its instructions already
forbid a kind of thing, and it did it anyway), ask it a second time (paid, and no surer), or settle it
in code from the card itself. Chosen: code. Words for kinds of things name no company; the name
is lent by the card's other searches, never a person or an office; and it must stand in the post, or in
a title on this story. A name is matched by its letters, whatever stands between them. The place
label also reads the names after a comma, for an estate's own name is in no list.

## Rollback

The image before. Nothing new is stored and there is no migration.
