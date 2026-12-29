# Footage with two roles: this story, or context

Date: 2026-12-29. Size: a project, in one branch (`feat/footage-roles`, on `feat/carousel-photos`).
Status: approved by the operator on 2026-12-29 to build up to a local commit; push, deploy and a voice
each need their own yes. On screen: a small "Kejadian lain", without month or year.

## Intent

Footage does one of two jobs: it shows **this story**, or it adds **context** from a separate event,
so a story can grow into "it has happened before". The viewer must never take one for the other.

## What happens today, measured on `wf_995f40ec66b0d0f2c799d148`

- Another taxi's incident passed as the story and filled 30.0 of 61.7 seconds. It is refused since
  `feat/carousel-photos`. That run would now have no footage.
- Of its 172 candidates, over 20 tell other incidents or complaints with the same taxi company. All
  were refused. The material is found; no role exists for it.
- The poster's own first post was never seen. It holds three photos of the scene and one of the taxi:
  1. a creator's profile is listed for TikTok, Instagram, X and YouTube, not for Threads
     (`footage/service.py`, `CREATOR_PLATFORMS`);
  2. the Threads search drops a post without a video (`threads_search.py`, `_video`);
  3. its caption names neither taxi, place nor number, so the story gate refuses it.
- `relation` is `unknown` for 193 of 284 admitted clips, so it cannot tell the roles apart.

## Goals

1. Every admitted clip has a role: `story` or `context`.
2. A context clip plays only in the footage part, after the event is told, never under a sentence
   about the event. Code enforces this; it is not left to the model.
3. The voice says that it is another incident, and the screen says "Kejadian lain".
4. The poster's own posts about the event are used as `story`, photos included, also on Threads.

## Non-goals and anti-goals

- No month or year on screen (operator, 2026-12-29).
- No claim that a company or a person has a habit. The script tells separate events.
- No change to commentary cards.
- It fails if a viewer thinks the context clip shows the accused person.

## Approaches

- **A. One new value of `relation`, `context` (chosen, then changed).** It took the column for free
  text, which is wrong: see "How the role travels". Every clip without the role counts as `story`.
- **B. A second field beside `relation`.** Clearer name, but a migration and two fields that can
  contradict each other.
- **C. Only a note in the description, as for "Another moment".** Smallest, but only a model reads it.
  The operator could not see or change it, and code could not enforce goal 2.

## Design

1. **Search.** `RelatedEvent.kind` gains `alike`: another incident of the same company, place or kind.
   One such query per card, also when somebody is accused.
2. **Gate for `context`.** The caption must name what both events share, tell an incident, and give a
   place or a date that differs from the event's. When it gives neither, the clip is refused. Someone
   who is only accused in that clip gets no name in the script. At most 2 context clips.
3. **The poster's own posts.** Threads joins the creator listing and its photo posts are read. A post
   by the poster, at most 3 days from the main post, is `story` when it says two of the card's
   `spoken` words. The post above says "nabrak" and "nonjok", which is one case, not a measurement.
4. **Planner.** A context shot is offered only for the `footage` beat. A story shot may go anywhere.
5. **Script.** The facts mark the clip as a separate incident with its place. The footage beat must
   open by saying so. Without a context clip the script may not say that it happened before.
6. **Screen.** While a context clip plays, a small "Kejadian lain" stands beside its credit.
7. **Materials.** Each clip shows "Satu cerita" or "Konteks" and the operator can switch it. The
   next script and cut follow the switch.

## Checks before it ships

- The gate is replayed on the stored candidates. The other incidents of the run above are labelled by
  hand, blind to the rule, by someone other than its author. No clip of another incident may come out
  as `story`.
- A test proves that a context shot cannot reach another beat, whatever the model answers.
- One stored story is cut in two versions, with and without the context part. The operator judges.

## Not checked

- Whether the VPS address can read a Threads profile. From the operator's PC, Adrie's own route read
  the poster's profile signed out (5 posts) and listed the missed photo post.
- Whether the card's model writes a good `alike` search. The replay used one written by hand.
- Whether the vision check accepts the poster's photos. Both need a paid call.
- How Venimee marks another event: not found in the two comparison notes.

## Measured gate

273 captions of the two runs of this story, labelled blind by another agent: 1 story, 31 other
incidents, 241 neither. The rule's author had read many of the captions before.

| Label | As story | As context | Refused |
|---|---|---|---|
| Story | 1 | 0 | 0 |
| Other incident | 0 | 16 | 15 |
| Neither | 0 | 0 | 241 |

- Every context clip names the place or date of its label. Two rules were set after seeing these
  captions: where a place name ends, and "sekitaran". They need a fresh story to count as proof.
- Of the 15 refused, 7 give no place or date, 5 name the place only in a hashtag or tell no incident,
  1 is a company statement, and 2 happened on the event's own day, where the caption alone cannot
  rule out this event.
- 12 of the 16 are about Bekasi, most by date the same train crash, so a story may get two clips of the same other incident.
- On 3,487 stored candidates of 45 stories, 31 change from story to refused. None had been admitted.

## Decisions made while planning

- **How the role travels.** As the opening of the description (`CONTEXT_NOTE`), as "Background" and
  "Another moment" do. Approach A was wrong about the column: `relation` has a CHECK with four values
  (`migrations/editor/0035_footage_relation.sql`), so PostgreSQL would refuse `context`, while the
  SQLite tests took it. The relation keeps its old values and no migration is needed. A stored
  content set has a checksum and an older image refuses unknown fields, so a new field there would
  need a rollback of run data. `footage_role()` reads the note in one place, and code enforces the
  footage part from it.
- **The operator's choice** is kept with the draft, not with the run, and wins over the note.
- **"Kejadian lain"** opens the clip's credit line ("Kejadian lain · @account"). The renderer does
  not change.
