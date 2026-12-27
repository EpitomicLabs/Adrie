# Angell D · Which decisions can Adrie carry through?

Reviewer checkpoint · 2026-12-26 · research/editorial-intelligence at 39baf92a

Keep [Stage 2](ROADMAP.md) open. This is a read-only contract review of the research checkout and prior evidence. No model, new product run, render, viewer recruitment or media change. D is an operator preference, not a ground-truth timeline. Venimee remains the primary editorial reference.

## Evidence quality

A subsequent moderated chat followed the [first-view protocol](case-001-d-first-view.md) in part. The original prior-exposure session remains separate. A free retelling included the unexpected school role, rural education and student rights. The month emerged on an open invitation to add details. The follow-up linked it to mentioning the role. A later prompted answer about job onset was ambiguous and its explanation added no evidence. Keep job onset unresolved. The prompted location answer separated the issue from the school site. Surprise associated with the reaction was elicited after a direct question. Do not count prompted details as free recall or infer that the reaction caused the opening surprise. No raw replies or identities stored here.

Readiness and playback completion were reported. Prior exposure, absence of hints and uninterrupted playback were not separately confirmed in the transcript. Treat this as one qualitative account, with independence unverified. It cannot establish D versus E preference, automated performance or general comprehension.

## Six decisions, different evidence

| Decision in D | Available path or check | Limit on the inference |
|---|---|---|
| Stage the written exchange before the principal reveal | [Script contract](../../control-plane/src/adrie_control_plane/application/narration_script.py#L44) requests text on listed beats. [Planner input](../../control-plane/src/adrie_control_plane/assembly/adapters/planner_model.py#L138) already receives full narration. | A successful match to supplied narration cannot show discovery of the story or attribution. No fresh automatic script for D. |
| Choose the still and preserve the later answer | [Earlier assignment test](case-001-d-reveal-review.md) collapsed five intentions with one card ID. [R11.4A](case-001-r11-4a-results.md) manually labeled candidates. Its research selector agreed with two critics on 1 and 2 of 9 moments versus noun matching on 4 and 3. | Distinguish the research selector from the product planner. The old silent R2 fallback is not a D baseline. |
| Time the written answer separately from the smile | [Timing study](case-001-d-reveal-timing-results.md) used hand-marked bounds. Actual phrase spans 243–297. | A phrase boundary at 243 does not supply a second reveal at 265. No need to repeat the assignment test. |
| Keep both rights words emphasized from 659 through 689 | [Cue construction](../../control-plane/src/adrie_control_plane/assembly/narration_timeline.py#L791) emits per-word offsets. [Fallback renderer](../../packages/remotion-composition/src/AdvancedTimelineComposition.tsx#L601) tests each word interval separately. | With ordinary nonoverlapping times for hak and siswa they cannot both be active together. A custom slot or prepared timings are separate interventions. Inspect actual cue pagination before asserting output. |
| Move the mask over the smile and preserve the portrait hold | [Motion study](case-001-r11-6-results.md) measured the authored edit. Venimee Planet and Shoes preserve stable reading targets while Mundur separates text and action. | Measuring motion in D does not demonstrate automatic choice of where to move, or whether to move at all. |
| Place the selected reaction during the pause | [Script cue](../../control-plane/src/adrie_control_plane/application/narration_script.py#L47) specifies a library ID, beat and word index. [Placement](../../control-plane/src/adrie_control_plane/assembly/narration_timeline.py#L955) uses word start, then beat start, then a window or no placement. [Clip construction](../../control-plane/src/adrie_control_plane/assembly/narration_timeline.py#L299) handles duration and edge fades. | D's [chosen effect](case-001-r11-8b-results.md) starts at 161, between the end boundary 158 and next onset 171. A beat could happen to begin at 161. That would not establish selection of a reaction pause or a particular meme. |

## Reviewer decision

The main gap to test is what happens between an intended story beat and an executed timeline. Freeze the script and exclude questions of creative generation in the next diagnostic. A successful replay with an injected answer proves transport only. A missing control is not evidence the entire product cannot express it. Test both a word-aligned success and a pause-dependent case. Use the conditional story decision as the unit, not overall visual similarity. Keep the Stage 2 evidence requirements on source, hold and missing-evidence fallback.

## Executor handoff

Only after direct assignment.

```text
Mode: IMPLEMENT_PLAN
Repository C:/Users/mfr/Documents/MyTools/ADRIE-RESEARCH, research/editorial-intelligence at 39baf92a. Read ../Adrie-handoff-20261225.txt fully first, then AGENTS.md, applicable Superpowers skills, .superpowers/sdd/editorial-intelligence/progress.md, docs/research/ROADMAP.md, docs/research/case-001-d-automation-review.md and its linked evidence. Inspect drift, prior locks and D hash. Preserve dirty work, master, roadmap and all existing media.
Run an isolated offline diagnostic in new private D-timeline-check scratch and archive under D:/Adrie-Research-Archive/Editorial-Intelligence. Use executing-plans and TDD inline. No product changes. Reuse the existing aligned words and read-only local timeline code. Freeze a separate target sheet for D and synthetic controls before scoring. Mark every supplied beat, ID, boundary and phrase. Do not use D target times as generated inputs except an explicitly labeled injected positive control. No actual library or provider calls.
Trace caption grouping and word activity for the closing line through the existing Python cue builder and default renderer predicate. Check cue-relative offsets and gaps at 638, 658, 659, 664, 665, 667, 688 and 689. Distinguish computed predicate from a rendered result and document the slot override boundary. Test SFX metadata placement with adjacent word indices, absent and out-of-range indices, missing alignment, known and missing beat windows, a word-aligned control and an injected beat-start control. Compare returned start, clip end and intersections with spoken words. Separate inferred beat boundaries from observed ones. Do not run the activity that copies library assets. Record which decisions were automated, manually prepared, unrepresentable on the tested path or unknown. Retain prior planner findings without rerunning R2. Stop on conflicting source evidence or drift.
Use the cached offline Python environment. Run python -B -m unittest discover -v and python -B probe.py in two fresh work copies, compare report.json bytes and run git diff --check. Write English docs/research/case-001-d-timeline-check-results.md, checkpoint and CHANGELOG.md. No network, secrets, real service fixtures, viewer contact, media creation, render, audio generation, source acquisition, provider, import, product or master writes, commit, push, PR, merge, deployment or publication. Return to Reviewer in Indonesian with results, manual inputs, failures, limits and Next steps. Keep Stage 2 open.
```
