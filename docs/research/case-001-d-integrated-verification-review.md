# Angell D · Review of the integrated paper comparison

[Paper results](case-001-d-integrated-results.md) · [Sound constraint](case-001-d-cue-choice-results.md) · [D and E](case-001-r11-9-review.md) · [Reading and motion](case-001-d-visual-load-results.md)

Retain D. Do not render the entire A proposal to answer either question. Its changes include motion, sound, title onset, archive trim, wording and emphasis. A preference would leave their contributions unresolved. D and the integrated report matched the recorded SHA-256 values. All ten integrated lock entries matched. No new listening, playback or audience data.

## Two decisions

1. Preserve the gradual challenge and reaction at 161. D finishes displaying the line on that frame. A cuts directly to the complete challenge at 158 to permit the sound at 159. That gives one frame (33 ms) of fully revealed text before the cue. The rule buys speech margin by changing the picture. No evidence establishes that the viewer has read the challenge. As in Venimee's Shoes, keeping information available matters. The proposed schedule cannot measure attention.
2. Preserve D's wording and timing for now. D highlights the month at 472 while the predicate is absent until 500. E already tested early availability at 450 with matching words and unchanged audio. The operator preferred D without giving a reason. A would put “Pada” on screen over “Sejak” at 460 and remove the month accent. This changes the temporal meaning and may distract. Neither the role nor the date proves when the job began. Independent recall remains the useful test. Ask for the story first, then what the month referred to and what the viewer knows about location. Record previous exposure separately.

## Decision for the planner

Four corruptions passed despite coverage. The missing art and delayed answer break visual evidence, lost attribution changes who appears to make the claim, and altered onset metadata misdescribes the audio. The last fault alone does not change the soundtrack. Preserve the frozen original. Test whether checks can use the actual supporting fields across changed timings, rather than copying the original row indices from spot.py.

## Executor prompt

Only after direct assignment.

```text
Mode: IMPLEMENT_PLAN
Work offline in C:/Users/mfr/Documents/MyTools/ADRIE-RESEARCH on research/editorial-intelligence at 39baf92a. Read ../Adrie-handoff-20261225.txt fully first, AGENTS.md, applicable Superpowers, Ponytail and Karpathy guidance, .superpowers/sdd/editorial-intelligence/progress.md and linked design/plan, docs/research/ROADMAP.md, case-001-d-integrated-review.md, case-001-d-integrated-results.md, case-001-d-integrated-paper.md and case-001-d-integrated-verification-review.md in docs/research. Check both worktree statuses and HEADs read-only, D hash, D-integrated report and lock entries. Stop conflicting writes on drift.
Use two fresh private scratch copies and a new D-integrated-check archive beside D-integrated under D:/Adrie-Research-Archive/Editorial-Intelligence. No original edits. Inspect scripts before running. Use local data and synthetic plan mutations only.
- [ ] Freeze a key before implementation. Reproduce the four misses from audit.py on the frozen checker. Include unchanged A/B, C review, altered valid timings, split holds, and paired corruptions. Keep unseen variants sealed until scoring and disclose authorship.
- [ ] Test first. Add only a research checker for printed art during the hold, spoken metadata against timed words, reply disclosure before the expression and visible prior attribution. Derive checks from evidence, boundaries and actual rows. No fixed answer frames, row indices or case IDs. Report unknowns. Preserve story generation and the original 17 checks.
- [ ] Run python -B -m unittest discover -v and python -B -X utf8 probe.py in each fresh copy. Compare original report bytes. Run a separate python -B -X utf8 evaluate.py twice in fresh locations. Compare deterministic outputs, report misses and false alarms by class and split. Recheck locks and D, run rtk git diff --check and inspect new notes. Record English docs/research/case-001-d-integrated-check-results.md, checkpoint and changelog with Next steps.
No media creation, rendering, new audio, sources, private records, contact, network, providers, import, product or roadmap edits, master writes, commit, push, PR, merge, deployment or publication. Return to Reviewer in Indonesian with evidence, remaining weaknesses and Next steps. Keep D and Stage 2 open. No editorial quality claim from tests.
```

## Next steps

Keep D and Stage 2 open. On direct assignment, verify the four missed corruptions against fresh controls offline. Keep independent first-view recall, phone reading, date and location unresolved. Separate gates for render, contact, sharing, audio, sources, R12, providers, import, product work, commit, push, PR, merge, deployment and publication.
