# Angell D · A withdrawn picture can come back from the stored plan

[Review and plan](case-001-d-reuse-review.md) · [Stage 2 review](case-001-d-stage-two-review.md) · [Assignment check](case-001-d-reveal-review.md)

## Result

Yes, in the synthetic draft. When a beat is voiced again with the same words, the planner returns its stored picks without looking at the current materials, and the timeline places the card again from the plan's own copy of the asset reference. This happened with the item gone, with the asset not ready, and with both. The words were unchanged throughout.

This does not touch Angell's photos today. A creator photo is not a planner card, so D's pictures cannot travel this route. The test uses a comment card as a stand-in.

## What was run

The product's own draft write at 39baf92a: `NarrationActivities._write`, the planner, `narrate_document`, the style operations and their apply step. Every store, the asset fetch, shot detection, key frames and the model were in-memory doubles. Nothing was rendered. "Shown" means that a visible clip of the card exists in the written draft.

The editorial policy and the expected code behavior were written down and hashed before any probe code. Seventeen cases ran.

| Case | Card in the draft | Model calls | Wanted |
|---|---|---:|---|
| First write, card offered | yes | 1 | yes |
| Card never offered | no | 1 | no |
| Nothing changed | yes | 0 | yes |
| Same words, new timing, card still offered | yes | 0 | yes |
| **Same words, new timing, card withdrawn** | **yes** | 0 | no |
| **Same, only the inventory item gone** | **yes** | 0 | no |
| **Same, only the asset not ready** | **yes** | 0 | no |
| Withdrawn, clip and reference also removed from the draft | no | 0 | no |
| **Same, then the style is applied again** | **yes** | 0 | no |
| **Withdrawn, a neighboring beat rewritten, this beat untouched** | **yes** | 1 | no |
| Withdrawn, neighbor rewritten and this beat retimed | no | 1 | no |
| Withdrawn, this beat's words changed | no | 1 | no |
| Withdrawn, stored plan had no model | no | 1 | no |
| No b-roll track | no | 0 | no |
| Withdrawn, but the operator locked the clip | yes | 0 | ask |
| Card still offered, operator deleted the clip | no | 0 | no |
| Same, then the style is applied again | yes | 0 | ask |

All 17 predictions held. The draft met the wanted outcome in 10 of the 15 cases with a fixed answer. These counts describe chosen cases. They are not a failure rate.

## Two different causes

- **The stored plan puts it back.** With the same stored plan minus its card pick, the card did not return in the two cases tried, the withdrawn retiming and the reapplied style. So the pick is the cause there, not a leftover clip.
- **The old clip was never removed.** When only a neighboring beat changes, the planner does prune the missing card from its plan. The untouched beat is not cut again, so its earlier clip stays. A check inside the planner would not fix this one.

A deliberate reuse and an unsafe one look the same from the outside. Both make no model call, and neither fetches anything.

## How likely is this in use?

By reading, not by test:

- No operation was found that withdraws a run's picture once it is in the inventory. Import decisions are final. Withdrawal here is a simulated input, not a button that misbehaves.
- The nearest real situation is an operator deleting a planned card and later applying a style again. That starts a new narration. It clears the script and voices but keeps the plan, so the card can return if a beat gets exactly the same words. A newly written script usually will not match.
- The render step refuses a draft whose clip points to an asset that is not ready. A missing asset would therefore stop the render. A picture that is only taken off the list, with its file still ready, would pass that check.

## Picture and evidence are separate

The planner receives words, materials and the draft. It has no input for the status of a claim. Withdrawing the evidence behind a sentence cannot reach this step at all, so the sentence would be voiced and shown as before. That decision has to be made before the script is approved. The earlier [A, B and C comparison](case-001-d-integrated-results.md) covers it on paper.

## Limits

- One synthetic draft, one card, three beats. Footage shots were not tried, although they follow the same reuse path.
- Who removes an item, and whether anything else is told, was not tested.
- After the first full run the fixture gained a hook title. Without it an untouched beat was reported as edited by hand. The key stayed locked and all 17 outcomes were the same before and after. Four checks were added at that point: the ablation, the untouched beat, the edit label and agreement between both built-in styles.
- No pixels, viewers, live drafts or databases were involved.

## Reproduction

Private archive `D:/Adrie-Research-Archive/Editorial-Intelligence/D-reuse`. Copy protocol.md, key.json, key.lock, final.lock, go.sh, reuse.py, test_reuse.py and evaluate.py into an empty folder. In WSL run `bash go.sh -B -m unittest discover -v` and `bash go.sh -B -X utf8 evaluate.py`. go.sh uses the cached offline interpreter and this worktree's control-plane/src.

The empty stub failed 7 of the first 8 checks. Both clean copies passed 12 checks with exit 0 and gave identical results and score logs. Results SHA-256 `8967e8060d924571c5bcba356f403aebbeabaa43cb2981520103e043695c9b8d`.

## Next steps

Return to Reviewer. Keep D and Stage 2 open.

- Decide whether the product should compare reused picks with the current materials. It is a small change, but it is product work and needs its own approval and tests. The leftover clip needs a separate decision.
- The larger Stage 2 gap is unchanged: Angell's own photos are not planner candidates, so the planner cannot choose the pictures that carry this story.
- First-view recall with an unexposed viewer, August and location uncertainty, attribution and reading time stay open. Myinstants stays parked.
- Push, PR, merge, deployment, render, audio, sources, R12, providers, imports, viewer contact, sharing, product edits and publication each need separate authorization.
