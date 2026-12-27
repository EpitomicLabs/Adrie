# Stage 2 · Timing a reveal within a phrase

Status: proposed offline experiment following the [D interface check](case-001-d-reveal-review.md). Keep the [roadmap](ROADMAP.md) unchanged.

## What can be tested

Separate the point where the last answer may begin, the first movement that uncovers the expression, full visibility of the mouth and the final hold. An early movement can expose blank rows. A matching movement onset does not guarantee a readable expression.

The old opening script explicitly lists every frame, duration and boundary and forbids an early answer by name. Treat the script, [render plan](case-001-r11-4b-render-plan.md), [motion study](case-001-r11-6-results.md) and rendered cut as evaluation material only. The designer has seen D, so this is a reconstruction check with known targets. No blind or independent success claim.

## Input boundary and comparisons

- Input consists of aligned word text and intervals, a frame rate, the available duration, and manually marked regions in one coordinate system. Declare who supplied the text, meaning and bounds. Never pass targets, selected word indices, source-specific trigger phrases, expected delays, case names or filenames to the rule.
- Start with existing phrase boundaries and then word matching alone. Compare a third policy that can withhold an uncertain answer and explicitly decide when to expose a reaction or leave a safe region alone. Do not call hand-labeled regions vision or crop discovery.
- Preserve the original word times. Separately test a timing translation and a pause inserted after the answer. Change only the image geometry in another pair. Distinguish timing changes driven by words from those driven by image distance.
- Remove the answer text, answer extent and reaction boundary separately. Test an answer repeated earlier as a guess, a paraphrase, conflicting region order, a very short remaining interval and a whole-image shot with nothing to conceal. Keep an anchored comment and a fixed explanatory panel as manual controls inspired by [Venimee](case-001-r11-6-results.md).
- Freeze criteria and cases before measuring. Log premature disclosure, missed answers, unnecessary motion, abstentions, insufficient holds and frame errors separately. Score incomplete evidence independently from safe, complete cases. Keep unknowns explicit. Report whether any improvement comes merely from extra labels. No single aggregate score or inference about audience taste.

## Executor handoff

Use after direct assignment only.

```text
Mode: IMPLEMENT_PLAN
Repository C:/Users/mfr/Documents/MyTools/ADRIE-RESEARCH on research/editorial-intelligence, HEAD 39baf92a. Read the complete ../Adrie-handoff-20261225.txt first, AGENTS.md, applicable Superpowers skills, .superpowers/sdd/editorial-intelligence/progress.md, docs/research/ROADMAP.md, case-001-d-reveal-review.md and this timing plan. Inspect git status --short and verify the original D and roadmap hashes. Preserve existing changes. Stop on conflicting drift.
Run only the offline timing experiment above in fresh private scratch. Use existing local evidence and synthetic controls. Write failing tests before the timing rule, separate inputs from evaluation, freeze the rule before scoring and record hashes. Run python -B -m unittest discover -v in scratch, reproduce in a clean sibling and compare outputs. Check D, roadmap and git diff --check again. Save private evidence outside Git. Update research notes, checkpoint and changelog in English.
No master writes, product or roadmap changes, new media, crops, renders, external access, providers, viewer contact, imports, commit, push, PR, merge, deployment or publication. Report in Indonesian with baselines, failures, manual inputs, limits and Next steps. Return to Reviewer and keep Stage 2 open.
```
