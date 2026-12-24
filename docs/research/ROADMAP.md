# Adrie editorial intelligence research

Local research home on `research/editorial-intelligence`, forked at 4f901fea on 2026-12-24. Keep this line independent of master and the approved [Style Harness design](../superpowers/specs/2026-12-08-style-harness-design.md). No publication, PR, deployment or production state. Store only research notes and measurements here. Keep downloads, credentials and private records out of Git.

**Question.** Can Adrie help a first-time viewer understand and remember a short story by choosing the right relationship between consecutive images, while preserving what the source actually establishes?

## Work in order

Current handoff: [Case 001 local cuts plan](../superpowers/plans/2026-12-24-case-001-local-cuts.md). Separate offline planner behavior from the controlled comparison of reveal timing.

| Stage | Experiment | Evidence needed to advance |
| --- | --- | --- |
| 0 · Reference observations | [Editing research](video-editing-taste.md), [first short](venimee-short-editing-study.md), [eight-example comparison](venimee-storytelling-comparison.md) | Observations recorded. Test transfer on unrelated subjects. These examples do not establish universal rules. |
| 1 · Source recovery | [Case 001, Folkative](case-001-folkative.md). Two earlier posts matched through manual candidate discovery and local Adrie modules. | Record exact permalink, account, date and aligned action across distinct frames, or explicitly abstain. Separate earliest located upload from authorship. Record missing items independently. |
| 2 · Story and visual relationships (active) | Write a short factual brief, then plan a question, supporting image, change in understanding and return. Compare with current [phrase planner](../../control-plane/src/adrie_control_plane/assembly/adapters/planner_model.py). | Every claim maps to evidence or attributed speech. Every insert adds meaning. Include a hold and a missing-evidence fallback. |
| 3 · Rough cuts and timing | Compare existing selection with the proposed order and one version missing the key insert. Hold available media, narration, length, style and mix constant. | Local authorized assets only. Log readable frames, shot boundaries, gestures, audio offsets where available, and any unintended reveals. |
| 4 · Comprehension and polish | Test each version with fresh first-time viewers before replay. Ask for the central point, speaker and what the images actually prove. | Report counts, confusion and false inferences separately from preference. Reject misleading versions. Record insufficient evidence if the comparison is inconclusive. |
| 5 · Transfer | Try serious, comic and explanatory stories from other creators. Test a missing source and a story that benefits from stillness. | Carry forward only reproducible improvements. Record failures and limits before proposing any product change. |

## Boundaries and handoff

Default to local Adrie modules and offline analysis. Log manual steps separately from automated results. Network discovery beyond supplied public references, account access, provider spend, real fixtures, live operations and publication remain separate operator decisions. No product implementation is approved by this roadmap. The local checkpoint is `.superpowers/sdd/editorial-intelligence/progress.md`. Keep the tracked case note usable if that ignored file is absent.
