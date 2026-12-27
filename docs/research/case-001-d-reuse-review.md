# Angell D · Does a reused picture survive withdrawal?

[Stage 2 review](case-001-d-stage-two-review.md) · [Evidence fallback](case-001-d-integrated-results.md) · [Existing assignment test](case-001-d-reveal-review.md)

## Decision

The next useful automation check is a revision to an existing plan with unchanged narration. A hidden picture and a withdrawn claim record require different editorial responses. The first permits a supported paraphrase. The second requires reviewing the affected line. The research plan already models that distinction. The product path has a separate question about assets that were once eligible.

## Static trace at 39baf92a

- [Narration activity](../../control-plane/src/adrie_control_plane/activities/narration.py#L497) passes the document, materials and voices to the planner. [Plan storage](../../control-plane/src/adrie_control_plane/infrastructure/narration_store.py#L239) retrieves the previous plan by document ID.
- [words_key](../../control-plane/src/adrie_control_plane/domain/planner.py#L141) uses token text. [PlannerService](../../control-plane/src/adrie_control_plane/assembly/planner_service.py#L118) remaps unchanged beats by overlap. With a stored plan and no fresh beat it can return before collecting current candidates. A model-less prior plan with a model now available is a separate retry path.
- When a fresh beat does exist, [candidate filtering](../../control-plane/src/adrie_control_plane/assembly/planner_service.py#L178) prunes missing IDs on reused beats. The [existing reuse test](../../control-plane/tests/assembly/test_planner_service.py#L191) covers a timing change and verifies no model call. It does not assert what the styled document contains after removing a source.
- [Timeline assignment](../../control-plane/src/adrie_control_plane/assembly/narration_timeline.py#L503) considers stored asset references as well as document references. [Style operations](../../control-plane/src/adrie_control_plane/domain/style_apply.py#L395) also depend on tracks, enabled beats and locks. [Resolution](../../control-plane/src/adrie_control_plane/assembly/narration_timeline.py#L434) can use plan assets missing from the current document. A cached ID alone cannot establish a surviving clip, actual pixel visibility or a broken file.

This is a hypothesis about reuse under controlled inputs. No live withdrawal or application-level defect was established. A creator photo on its own is outside the planner's card roles. Use a synthetic eligible card as an explicit stand-in. Preserve the distinction between an asset no longer offered, an operator-managed placement and a missing factual witness.

## Executor prompt

Only after direct assignment.

```text
Mode: IMPLEMENT_PLAN
Use C:/Users/mfr/Documents/MyTools/ADRIE-RESEARCH, research/editorial-intelligence, HEAD 39baf92a. First read ../Adrie-handoff-20261225.txt fully, AGENTS.md, applicable Superpowers, Ponytail and Karpathy guidance, .superpowers/sdd/editorial-intelligence/progress.md with linked plan, docs/research/ROADMAP.md, case-001-d-reuse-review.md and its linked notes and code. Check both worktrees read-only, D and previous evidence locks. Stop conflicting writes on drift.
Use fresh private D-reuse scratch and archive outside Git. Use existing local dependencies and synthetic in-memory documents, assets, stores and model doubles only. No real databases, workspace fixtures, credentials, calls or media. Inspect imports and test helpers first.
- [ ] Freeze expected distinctions before implementation. Compare a stored eligible card and a fresh no-card control with unchanged words, timing-only change, removed material plus removed document reference, and one fresh neighboring beat with the target unchanged. Include a no-b-roll or locked-placement control. Keep evidence withdrawal separate from display eligibility. Avoid repeating the earlier mask experiment.
- [ ] Test first. Trace the real local planning and assignment functions through style operations and application to a synthetic document if available. Record calls, candidate refresh, retained references, selected IDs, actual proposed clip intervals, tracks and main-video fallback. State exactly which boundaries are simulated, including any inability to test upstream invalidation. Distinguish deliberate reuse from unsafe carryover. Do not patch product code or claim rendered output.
- [ ] Run python -B -m unittest discover -v and python -B -X utf8 evaluate.py in two fresh copies with the existing local interpreter and source path. Record exact commands and exits, compare outputs, inspect prior hashes and git diff --check plus untracked notes. Write English docs/research/case-001-d-reuse-results.md, checkpoint and changelog with Next steps. Return to Reviewer in Indonesian.
No product or roadmap changes, master writes, media, render, new sources, contact, network, providers, import, commit, push, PR, merge, deployment or publication. Retain D and Stage 2.
```

## Next steps

On direct assignment run a synthetic offline comparison of plan reuse and source withdrawal. Keep D and Stage 2 open. Preserve independent first-view recall, August and location uncertainty, missing evidence, attribution and reading time. Myinstants stays parked. Contact, sharing, render, crops, audio, sources, R12, providers, imports, product edits, commit, push, PR, merge, deployment and publication need separate authorization.
