# Spoken Title Implementation Plan

> **For agentic workers:** work test first (superpowers:test-driven-development). Task 1 is done. Tasks 2,
> 3 and 4 are independent and run at the same time in one worktree: change only the files of your task.

**Goal:** The sentence the voice opens on is also the title, confirmed by a person, drawn word by word.

**Architecture:** One sentence lives in the script (`opening`) and inside the first beat's text. The writer
and a check fill it, the approval may replace it, the timeline turns its spoken words into a `title_build`
caption clip, and the composition draws that slot.

**Tech Stack:** Python 3.12, Pydantic, Temporal, pytest; React 19, Remotion, Bun.

**Spec:** `docs/superpowers/specs/2026-12-29-spoken-title-design.md`

## Global Constraints

- A style without `spoken_title`, and a draft without a style, behave exactly as before.
- The opening never fails a script, a voice or a draft: every failure falls back and is logged.
- 55 characters asked, `OPENING_MAX` 72 accepted. Lead-in 0.2 s. Deadline of the extra calls 60 s.
- No migration, no new dependency, no new setting. New stored fields are written only when used.

## Review Focus

- The person approves another sentence: the voice, title, captions and sound cues all follow it.
- The first beat is only the opening: no empty caption clip.
- A re-voice, a restart, a style change and a style undo on a draft that has a spoken title.
- The provider is slow or answers nonsense for the check or the second wording.
- A sentence with numbers, quotes, an ellipsis or an audio tag against the voice's own word timings.

### Task 1: Shared data (done)

`domain/narration.py`: `OPENING_MAX`, `OpeningChoice(text, accent, basis, checked)`,
`NarrationScript.opening / accent / opening_choices / accusation`, `NarrationDecision.opening`,
`folded(text)`, `first_sentence(text)`, `with_opening(script, opening, accent=None)`.
`CaptionWord.accent`, `NarrationRules.spoken_title`. `narrate_document(..., opening=None, accent=None)` is
already passed by the activity and the preview and not used yet.

### Task 2: Write, check and approve the opening

**Files:** `application/narration_script.py`, `activities/narration.py`, `application/narrations.py`,
`infrastructure/narration_store.py`, `workflows/narration.py`, `domain/style_templates.py`, their tests.

- [ ] `build_script_request(..., spoken_title=False)`: swaps the headline line and contract for the opening's
- [ ] `opening_check_request`, `other_opening_request`, `parse_opening_check`
- [ ] The activity: draft, check, second wording, `with_opening`, choices, accusation, within the deadline
- [ ] `decide` with an opening; `claim(..., opening=None)` stores it in the same transaction
- [ ] Editing the first beat after completion moves the title along, or drops it
- [ ] Style A and B switch it on; Style B's starter opens on the news before its metaphor

### Task 3: Put the title on the timeline

**Files:** `assembly/narration_timeline.py`, `domain/style_apply.py`, their tests, `test_style_preview.py`.

- [ ] A `title_build` caption clip `clip_title_narration_<beat>`, one cue, one word per spoken word
- [ ] The beat's own captions start after it; the old title is hidden and comes back on a fallback
- [ ] Lead-in 0.2 s, also when the draft is written again; no narrator card over the title
- [ ] A style change keeps the title's own look

### Task 4: Draw it and let the person choose

**Files:** `packages/remotion-composition/`, `dashboard/src/`.

- [ ] `title_build` in the composition, as approved in the trial
- [ ] The approval screen: opening, basis, other wording, own wording, accusation note
- [ ] Studio names the new clip and its style in English and Indonesian
