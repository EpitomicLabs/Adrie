# Footage by Angle Implementation Plan

> **For agentic workers:** work test first (superpowers:test-driven-development). Tasks 1 and 2 are
> independent; task 3 needs both.

**Goal:** Footage of a story about people shows them from several angles, with at most two clips of
the event itself while an angle still has clips to judge.

**Architecture:** The card's `related` events become angles with a kind and a link. Pure rules live in
`footage/context.py`; `footage/service.py` queues, labels and stores by them; the script learns the
label. No migration: card and description are already free JSON and text.

**Tech Stack:** Python 3.12, Pydantic, asyncio, pytest.

**Spec:** `docs/superpowers/specs/2026-12-29-wider-footage-design.md`

## Global Constraints

- Applies only when `wide_story(card)`: an incident card and nobody on it accused. Commentary cards,
  accused cards, card-less runs and carousels behave exactly as before.
- Caps: 8 clips, 2 per angle, 2 of the event (more only when nothing else can be judged), 2 from the
  library, 2 older than 30 days, 6 angles, 2 event searches in round one and 1 in round two.
- Nothing is written on the screen for the viewer. The link never leaves the card.
- No new reject reason, setting, dependency or migration.

## Review Focus

- A retry of a run stopped half way: kept clips count under the same place, the label stays.
- Round two finds an accusation: `person` clips that already passed are refused.
- A model that answers in the old shape (no `kind`, no `link`): the run still ends, with event clips.
- A clip without a date: placed by its caption, labelled without a month.
- A thin story: every angle is empty and the event may fill all 8 places.

### Task 1: The card's angles and their rules

**Files:** Modify `control-plane/src/adrie_control_plane/footage/context.py`; test
`control-plane/tests/footage/test_context.py`.

**Produces:**
- `RelatedEvent.kind: Literal["moment", "person", "place", "after"] = "moment"`, `.link: str = ""`
- `wide_story(card) -> bool`
- `planned_angles(card, *, several: bool) -> ContextCard`: on a wide story, drops entries without a
  link, and `person` entries unless `several`; any other card is returned unchanged
- `with_first_angles(refined, first) -> ContextCard`: the first card's angles first, then new ones, 6 at
  most, no query twice
- `angle_of(card, query) -> RelatedEvent | None`: None unless `wide_story(card)`
- `tells_event(caption, card, query) -> bool` (spec 4, the caption part)
- `names_angle_person(caption, card, query) -> bool` (spec 5)

- [ ] Failing tests: defaults for a stored card; unknown kind; `wide_story` for incident, commentary and
  an accused second person; each function above, with "Carmen" alone refused, "Carmen" with
  "Hearts2Hearts" passed from her search and refused from another; the prompts ask for kinds and links
- [ ] Implement, run `tests/footage/test_context.py`, commit `feat(footage): plan footage by angle`

### Task 2: The script knows another moment

**Files:** Modify `control-plane/src/adrie_control_plane/domain/prompts.py`,
`control-plane/src/adrie_control_plane/application/narration_script.py`; test
`control-plane/tests/application/test_narration_script.py`.

**Produces:** `OTHER_MOMENT_NOTE = "Another moment, not the event"` in `domain/prompts.py`. A description is
`Another moment, not the event (March 2026): <what Vision saw>`, or without the brackets when the
month is unknown.

- [ ] Failing test beside the one for `BACKGROUND_NOTE`: the request marks speech of such a clip
  `(another moment)` and holds one line that forbids telling it as part of the event, also when the clip
  has no speech; without such a clip neither appears
- [ ] Implement, run the file, commit `feat(narration): tell other moments apart from the event`

### Task 3: Queue, label and store by angle

**Files:** Modify `control-plane/src/adrie_control_plane/footage/service.py`; test
`control-plane/tests/footage/test_service.py`.

- [ ] `_start_context`: `planned_angles(card, several=len(chosen faces) >= 2)` before `card_objects`
- [ ] `_rounds`: on a wide card at most 1 new event search, `with_first_angles`, and `planned_angles` for
  what round two adds; when `refined` is no longer wide, refuse pending `person` clips as `story`
- [ ] `_gate`: file a video under an angle's search before an event's
- [ ] `_context_gate` and the reopening in `_rounds`: a clip of a `person` search passes by
  `names_angle_person`, within `PERSON_WINDOW`
- [ ] One place key for queues, counts, `_Recording.query` and retries: event clips share `EVENT`; a clip
  older than 30 days before the post is never the event; sections, traces, creators, carousels keep theirs
- [ ] `EVENT` holds 2, and fills up only when no other queue can give a clip
- [ ] Label at admission and for library clips; `_remember` stores the names the caption says and the
  angle's event; the library gives at most 2 on a wide card
- [ ] Each step test first; run `tests/footage`; commit `feat(footage): give each angle its turn`

### Task 4: Proof and records

- [ ] Replay `tells_event` on the stored clips of the last two runs
- [ ] Independent review of the whole branch; full suite; ruff; CHANGELOG and checkpoint
