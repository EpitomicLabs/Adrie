# Angell D claim timing implementation plan

> **For agentic workers:** Use superpowers:executing-plans inline after direct assignment. Steps use checkbox syntax.

**Goal** — Check whether an editor can distinguish a useful setup from a misleading implication before scheduling an emphasis.

**Architecture** — Keep complete source support separate from the evidence a viewer has received by each frame. Audit existing annotations on paper with a small offline evaluator. Preserve all cuts and rules.

**Tech stack** — Python standard library in new private scratch, existing JSON and research notes.

**Spec** — [Scope results](case-001-d-scope-results.md), [D and E](case-001-r11-9-review.md), [interpretation protocol](case-001-d-first-view.md).

## Global constraints

No media changes or new material. No viewer or provider access. D remains preferred. Stage 2 stays open. Do not optimize for a forced delay or assume an early cue is misleading. Avoid claiming any viewer inference from timeline data.

## Reviewer findings

The archived lock hashes checked out. The fresh local rule released 13 of 30 labels, four against the key. Nine releases have words after the label. This count alone says nothing about whether those words matter. A diagnostic rerun on successive word prefixes, retaining the full shot end, found one transient release absent in the final decision. “Menurut perkiraan warga, hujan deras” loses that release when “mungkin” arrives. The editor may read ahead. The viewer cannot. Prefix checks here retain original punctuation and synthetic spacing. They test sensitivity, not real-time operation.

The old scorer accepts an exact occurrence start. For “pintu belakang terbuka lebar” it rewards showing the label before the predicate. That could be right for a picture of a door and premature for an assertion that the door opened. Changing the intended message can change the key without changing any input currently seen by the rule.

D gives a concrete contrast. A question can remain unresolved through the guesses. An accent on August follows a role portrait and precedes the relationship text by 28 frames. It is unknown whether a viewer supplies an appointment date. The prior D preference cannot answer this. Reuse existing E as a timing control. Do not repeat its render or ask the operator for a second first impression.

### Task 1 · Specify what the cue communicates

**Files** — New private D-claim-timing scratch with cues.json, keys.json and protocol.md. Keep the archive D-scope read-only.

- [ ] Trace the written exchange, narrator guesses, answer, August reference, education topic and student rights to existing notes. Distinguish narrator, written source, attributed statement and inference. Mark unknown times explicitly.
- [ ] For each cue record the proposed meaning, speaker, visible and spoken spans, available evidence and any earlier competing cue. Separate text onset from completion and yellow accent. Store expected readings and rationale in keys.json only. Freeze hashes before evaluating.
- [ ] Contrast mention versus appointment, education topic versus school location, and a narrator guess versus Angell's written reply. Include a harmless unresolved setup. Use the documented Venimee Planet comment as a continuity control and avoid treating continuity as proof. Keep all known examples diagnostic.

### Task 2 · Compare decisions without editing media

**Files** — Same scratch, test_timing.py, timing.py, report.json. Create docs/research/case-001-d-claim-timing-results.md and update checkpoint and changelog.

- [ ] Write failing tests for a cue earlier than its qualifier, a simultaneous qualifier, missing timing, a deliberately open question and an unsupported appointment. Check that future words cannot enter the visible or audible evidence for an earlier frame.
- [ ] Compare immediate label matching, waiting for every qualifier and separating setup from factual emphasis. Report the earliest available relationship by channel, exposure intervals and review reasons. Require review for missing support even after the last frame. Do not equate visible with noticed. State which decisions depend on a manual meaning label.
- [ ] Run the D and E controls from existing annotations, with text only, audio only and combined. Check D at 449, 450, 472, 499, 500 and 511. Verify E's timing against its own record. Keep phrase onset distinct from the first audible verb. Report false permissions and needless holds separately. Preserve disagreement. No rule fitting to these results.
- [ ] Repeat tests and scoring in a clean sibling, compare report hashes, verify D, E, D-scope and roadmap integrity, and record limitations and next steps.

## Executor handoff

Only upon direct assignment.

```text
Mode: IMPLEMENT_PLAN
Use C:/Users/mfr/Documents/MyTools/ADRIE-RESEARCH on research/editorial-intelligence at 39baf92a. Read ../Adrie-handoff-20261225.txt fully, AGENTS.md, applicable Superpowers skills, .superpowers/sdd/editorial-intelligence/progress.md, docs/research/ROADMAP.md, docs/research/case-001-d-claim-timing-review.md and its linked research notes. Check HEAD, dirty files, archive paths and prior hashes before writes. Preserve existing work. Stop on conflicting drift or contradictory source records.
Execute only the two offline tasks in that plan using executing-plans inline and test-first checks. Use new private scratch and a new private D-claim-timing archive under D:/Adrie-Research-Archive/Editorial-Intelligence. Run python -B -m unittest discover -v and python -B -X utf8 timing.py twice in separate directories, compare report.json bytes, verify input digests and run git diff --check. Write the named English results, checkpoint and changelog. Leave ROADMAP.md unchanged.
No new render, media, audio, external sources, network, provider, contact, import, product edit, master write, commit, push, PR, merge, deployment or publication. Report in Indonesian with findings, manual versus automatic inputs, failed checks, limitations and Next steps. Return to Reviewer with D retained and Stage 2 open.
```
