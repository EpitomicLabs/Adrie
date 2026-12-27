# Stage 2 review · Can a plan keep the answer hidden?

D remains the Angell reference. The recent in-chat session had prior research exposure and cannot count as independent first-view evidence. No answers are copied into the repository. The [first-view protocol](case-001-d-first-view.md) remains available for a separately authorized fresh session.

## Existing evidence

The [R2 control](case-001-local-results.md) used eight phrases, no model, an empty transcript and a 16-second silent timeline. Its empty assignments triggered host fallback to the August video. Do not rerun it or treat its zero assignments as a performance estimate for D.

The [planner input](../../control-plane/src/adrie_control_plane/assembly/adapters/planner_model.py#L138) includes full narration and labeled beats. The [answer contract](../../control-plane/src/adrie_control_plane/assembly/adapters/planner_model.py#L98) offers ordered base shots, a card, fit and free-text reasoning. The [clamp](../../control-plane/src/adrie_control_plane/assembly/adapters/planner_model.py#L157) retains a phrase ID, recognized choices and rationale. The model could describe an intended reveal in prose. This interface alone has no dedicated control over which rows of a single image are shown at a given instant. Pre-split assets or downstream behavior could change that. Inspect those before proposing a product change.

D's opening depends on [one image](case-001-r11-4b-results.md). An editor who reveals the entire image immediately can choose the same source as an editor who preserves the joke. The observed answer begins at 243, becomes fully visible at 246 and stays through 297. The [smile](case-001-r11-6-results.md) starts uncovering at 265, is fully visible by 272 and completes its motion at 277. These are manual comparison landmarks. Matching them alone cannot measure humor.

## Proposed offline check

1. Trace available structured decisions through the current offline assignment path. Separate actual code behavior, assumed candidate preparation and hypothetical alternatives. Do not assume the raw still is a legal shot ID.
2. With the same source identity, compare D's staged disclosure, an immediate reveal, an early smile, a missing answer and a held answer. Compare an explicit crop candidate control where the ID itself encodes the crop. Test whether distinctions survive the actual interface. Keep rationale text visible in the audit and distinguish prose from executed actions.
3. Remove one annotation at a time. A missing visual boundary should lead to review or a safe hold. Never infer a crop from a filename. Include an unrelated control where revealing the whole image is harmless. Use the [Venimee comparisons](case-001-r11-6-results.md) for counterexamples to always cropping or always moving.
4. Report which decisions the system could express, which a human supplied and which remain unresolved. No model run, new render or audience result is implied.

## Executor handoff

Only after direct assignment.

```text
Mode: IMPLEMENT_PLAN
Work in C:/Users/mfr/Documents/MyTools/ADRIE-RESEARCH, research/editorial-intelligence. Read the full ../Adrie-handoff-20261225.txt, AGENTS.md, applicable Superpowers instructions, .superpowers/sdd/editorial-intelligence/progress.md, docs/research/ROADMAP.md, this review and its linked evidence. Check git status --short, branch and HEAD against 39baf92a. Preserve existing changes. Stop on relevant drift.
Execute the four offline checks above. Keep executable research in a new private scratch directory. Use real local interfaces where feasible, test-first checks and no live model. Label all proxies. Run python -B -m unittest discover with actual scratch tests, repeat in a clean sibling, verify D against the R11.8B record, check the roadmap hash and git diff --check. Record findings in English research notes, checkpoint and changelog. No participant answers outside chat.
No master writes, product changes, roadmap changes, render, crop export, media changes, providers, network, new inputs, imports, viewer contact, publication, commit, push, PR, merge or deploy. Report in Indonesian with evidence, limitations, manual versus automated decisions and Next steps. Return to Reviewer. Keep Stage 2 open.
```

## Offline verification · D opening

**Result.** In the tested configuration the phrase boundary matches the start of the answer. There is no separate phrase boundary when the smile begins to open. These two decisions require different evidence. The first is tied to a spoken word. The second changes which part of the same picture the viewer can see during that phrase.

### Scope

Used the original R11.4A aligned word data for f0–297 inclusive, mapped to one synthetic main beat at 30 fps. The first fixture used D's 720 × 1280 delivery dimensions and failed validation. The local EditDocumentV2 schema requires a 1080 × 1920 canvas. Corrected only the fixture. No image was resized or rendered. This is an interface test with synthetic IDs and a minimal document, without actual candidate extraction, model inference, style execution or audience measurement.

Both [built-in styles](../../control-plane/src/adrie_control_plane/domain/style_templates.py) use 0.9–2.4 s bands. The [actual window builder and assignment path](../../control-plane/src/adrie_control_plane/assembly/narration_timeline.py#L462) produced the following intervals. Ends are exclusive.

| Frames | Meaning | Where the manual edit differs |
|---|---|---|
| 0–31, 31–85 | Opening question | One source photo can serve both phrases. |
| 85–128, 128–171 | Two guesses | The second challenge finishes opening at 161, before the next window. |
| 171–243 | Lead-in and attribution | The last answer remains concealed. |
| 243–298 | Answer and understatement | D completes the answer at 246, starts exposing the lower face at 265, exposes the full smile at 272 and stops at 277. |

Shifting all word times one frame either way moved the answer boundary with them. This does not establish that the planner recognized the punchline. Both styles have the same band and are not independent replications.

### What survived

- **Candidate eligibility.** The [service](../../control-plane/src/adrie_control_plane/assembly/planner_service.py#L243) enumerates video shots and two card roles. A creator photo by itself is outside those card roles. An unknown shot and card ID were dropped by the real clamp. With our main video present, the assignment continued that video. No source image was silently registered.
- **One prepared card.** With the same legal ID, the staged, immediate, early-smile, missing-answer and held-answer intentions all produced identical assignments. Five distinct rationale labels survived merging. The extra hypothetical reveal field was ignored, even with the rationale held constant. Removing any of its four boundaries made no difference. These were injected test inputs, not supported controls. The current path did not emit a missing-boundary warning. In manual review, hold the last verified safe view if the answer boundary is uncertain. If the face boundary is missing, retain a verified readable answer without revealing additional rows. If neither is known, request review.
- **Separate candidates.** On actual windows, distinct prepared answer and smile card IDs yielded distinct assignments, but either occupied all 55 frames starting at 243. The [lower-level assigner](../../control-plane/src/adrie_control_plane/domain/planner_assign.py#L84) accepted three manually supplied card windows starting at 0, 243 and 265. The host skipped the beat when a split at 265 was injected against the unmodified phrase segmentation. The prepared candidates were abstract IDs. No crops were generated. The lower-level control only switches cards and cannot demonstrate a smooth reveal.
- **Shot versus card.** Repeating one footage shot ID across six phrases produced one b-roll placement. Repeating the same card ID produced six card assignments. An unrelated hypothetical step-count panel can use a full card throughout. This control tests timing only. In the Venimee Shoes example the panel needs reading time. In Planet the comment remains as the background changes. Neither warrants always hiding part of the picture.
- **Downstream limits.** [Style application](../../control-plane/src/adrie_control_plane/domain/style_apply.py#L295) uses card placement and fit, subject to track, style and lock conditions. A [pre-existing source crop](../../control-plane/src/adrie_control_plane/domain/style_apply.py#L244) can be copied in another path. No assertion about every renderer or editor capability follows. The minimal test document lacks a b-roll track, so assignments are not evidence of final visible cards.

### Reproduction

Private evidence under D-reveal-check in the research archive. Copy test_reveal.py and test_windows.py into fresh sibling directories of cuts-20261226-r11-4a in the original case scratch root. With the cached R2 WSL Python environment and PYTHONPATH pointing to this research worktree's control-plane/src, run python -B -m unittest discover -v and python -B test_reveal.py. Both directories passed 12 tests. Compare probe.json, excluding test log elapsed time. All judgments about acceptable disclosure, intended reactions and evidence sufficiency are manual. The tests measure the contract only.

### Next steps

Keep Stage 2 open and D unchanged. The next proposed offline test should withhold the answer and smile timestamps from a decision rule. Give it only word alignment and marked image regions. Compare word onset alone against a separate decision to hold, reveal or request review. Include a whole-image control, missing evidence and conflicting cues. Keep actual image understanding separate from annotation-driven timing. No product change is justified by this check.
