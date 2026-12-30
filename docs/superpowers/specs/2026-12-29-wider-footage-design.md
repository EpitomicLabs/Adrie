# Footage by angle: views beside the event

Date: 2026-12-29. Size: a project, in one branch (`feat/wider-footage`). Status: approved by
the operator on 2026-12-29 to build up to a local commit; push, deploy and a run each need their own yes.

## Intent

When a story is about people, its footage should give many views of them and not repeat the main
video (operator, 2026-12-29). The reference is Venimee: the next image is chosen "by what the viewer
still needs to understand", and an image that only repeats what was said adds nothing
(`docs/research/venimee-storytelling-comparison.md` on the research branch).

## What happens today, measured

Read from the stored footage runs on the VPS on 2026-12-29:

- 23 runs have an incident card. They kept 46 clips; **2** came from a search outside the event.
  Their cards hold 1.7 related events on average and never more than 4 of the allowed 6.
- In the last run (`wf_eb3a615eb1a6b5c0c8aa22a1`) 5 of 7 searches name the meeting itself. Round two
  adds up to 3 more of that kind.
- Wider clips were found there and never judged: 127 passing clips were still waiting at the end.
- A clip that names only another person of the card is refused, also when the operator picked that
  person's face. No search is about them alone.
- A wide search still returns the event: "IShowSpeed Indonesia" gave 5 event clips among 15.
- The cap of two clips older than 30 days was never reached in 44 runs, so it is not the cause.

## Goals

1. An incident card plans the event and 4 to 6 angles beside it, of at least three kinds.
2. Each angle carries one sentence that links it to the story. No link, no search.
3. The event fills at most 2 places while an angle still has clips to judge.
4. A clip that is not of the event is marked as such for the planner and the script.

## Non-goals and anti-goals

- No generic pictures (a city, a crowd, a flag) that show nobody of the story.
- No change to commentary cards, to runs without a card, or to subtitle, copy and face checks.
- No change to the order of an edit: which clip goes where stays with the planner and Stage 2.
- It fails if clips again "do not fit the context" (operator, 2026-12-24), if older footage reads as
  the event, or if someone beside the story looks like its suspect.

## Approaches

- **A. Search by angle (chosen).** Plan the searches by kind, give each kind its turn, keep the text
  rules. Costs a longer card and a change in how clips are queued.
- **B. Loosen the text rules only.** Smallest change, but it lets back in the clips that did not fit,
  and the event would still win most places.
- **C. Write the story's beats first, then search for each beat.** Closest to Venimee, but it turns
  the order of the stages around while Stage 2 is still open. A's links are a step towards it.

## Design

### 1. The card

`RelatedEvent` gains two fields with defaults, so stored cards still load: `kind` and `link`.

| `kind` | What it shows | For the last run, as an illustration |
| --- | --- | --- |
| `moment` | the subject at another time, on the same theme | speaking Indonesian to a girl in Singapore |
| `person` | who another person of the story is | Carmen on stage with Hearts2Hearts |
| `place` | the journey or place around the event | the other days of the Asia Tour in Korea |
| `after` | what followed, or what others answered | he keeps asking where they went |

`link` is one sentence in the post's language: what the clip tells the viewer that the main video
does not. An entry without a link is dropped on a new card; an unknown `kind` becomes `moment`. The
link is the model's reasoning, not a fact: it stays in the stored card for review and never reaches
the figure reader, the planner or the script.

The prompt asks for 4 to 6 entries of at least three kinds. A `person` entry is only for a public
figure; its query names that person and what they are known for (group, show, team). Every other
query names `people[0]`.

### 2. When it applies

Only on an incident card on which nobody is accused of anything (`ACCUSED` in any person's role).
9 of the 23 incident runs had an accused subject. Those keep today's searches, rules and order. When
round two finds an accusation, the run falls back to today's rules and its `person` clips are
refused.

`person` entries are searched only when the operator chose two faces or more: that choice is what
says the story is about several people. Their clips must show one of the chosen faces, as every clip
must now, so another member of the same group does not pass for the one in the story.

### 3. The searches

Round one: up to 2 event searches and all angles. Round two learns names from the titles as today,
but adds at most 1 event search (today 3) and fills the angles up to 6. Round one's angles stay on
the card: their clips are judged by them. A video that both an angle's and an event's search found
is filed under the angle first, then tested by section 4.

### 4. Which clip belongs to what

A clip from an angle's search counts as the **event** when its caption names `people[0]` and another
person of the card, or says a word of the event that is not in the place, the names or that angle's
own words. A clip from an event search is the event. Either way, a clip published more than 30 days
before the post is never the event: it is another moment. Two cases were settled while building: an
account's own upload, found by no search, is the event only when its caption tells it; and a clip that
Vision says shows the main video's own scene gets no note, whatever its date.

The caption part was replayed on the 121 passing clips of the last two runs and agreed with a check
by hand-written words on 119. Both runs tell one story, so other stories are not checked.

### 5. The text rule

Unchanged for clips that name `people[0]`. New: a clip that names only another person passes when it
came from that person's `person` search and also says one word of that search that is not a name of
theirs ("Carmen" with "Hearts2Hearts"). A first name alone never passes. The two-year window for
clips that name the subject applies to these too.

### 6. Whose turn it is

All event clips share one queue, whichever search found them; each angle has its own. The same key
is used to queue, count, displace and restore a clip on a retry. The event may fill 2 places and
gets more only when no angle has a clip left to judge, so a thin story can still fill up. The caps
of 8 clips, 2 per angle and 2 older clips stay.

Clips from the workspace's library join before the searches and could fill all 8 places. On these
runs they share one queue with 2 places too.

### 7. The label

A clip that is not the event gets a description that opens with "Another moment, not the event",
its month when known, and then what Vision saw. The planner reads the start of that field. The
Materials panel does not show it today, and this change adds nothing to the page.

The script needs its own change. Today it knows only the note on victims' reports
(`narration_script.py`, `_is_background`). It gains the new note: speech from such a clip is marked
"(another moment)", and one line tells the writer that some footage is from other moments and must
not be told as part of the event.

### 8. The library

Today a kept clip is stored under every name of its card and under the card's event
(`_remember`). A clip of Carmen alone would come back in a later run as footage of all three people
at the meeting. An angle's clip is stored with the names its caption says and with its angle's event.

## Checks

- Tests first for the card fields, the text rule, the event test, the queue order, the fallback, a
  retry, the library and the accused case. Stored cards of old runs must load.
- The replay above, again on the finished code.
- One new run on the operator's link, compared with the last one: clips kept from angles, kinds
  covered, and the operator's own judgement of fit.

## Limits

- Whether the model writes useful links is not checked: it needs a real call, first made by that run.
- No viewer has confirmed that wider footage makes a better edit. That stays a research question.
- Vision still accepts a clip that shows its subject only partly, as today.
- A date is missing on 26 of 1,682 stored clips; such a clip is placed by its caption alone and its
  label has no month.
- More angles mean more searches: up to 8 in round one and 4 in round two, against 8 and 6 allowed
  today. The last run used 7 in all, so a run can reach the platforms more often than it does now.

- The viewer sees no label. The operator decided on 2026-12-29 against a month or year on the screen
  for older clips; the note guides the planner and the script only.

## Calls made while writing, accepted by the operator with the design

- Several chosen faces switch on the searches for the other people; one chosen face does not.
- Reused clips from the library are limited to 2 on these runs.
- An independent reading against the code (Codex, 2026-12-29) led to sections 2, 4, 6, 7 and 8.

## Left to the builder

Names of helpers, the exact prompt wording, and where the event test lives.
