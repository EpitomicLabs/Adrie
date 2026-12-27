# Angell D · Does a second editorial read help?

[Stage 2](ROADMAP.md) · [Attribution](case-001-d-attribution-results.md) · [Omissions](case-001-d-channel-loss-results.md)

## Decision

Keep D. Test the review step before proposing a product architecture. The [existing planner](../../control-plane/src/adrie_control_plane/assembly/adapters/planner_model.py#L98) already asks a model for phrase-level choices and reasons. Its stored answer carries a phrase ID, base shots, an overlay and a reason. The [prior interface experiment](case-001-d-reveal-review.md) found no separate smile boundary within the reply. A sound suggestion or an earlier smile in a written explanation is not an executed action. Do not repeat the host test or treat its silent fallback as a model baseline.

| Proposed responsibility | Local evidence | Still unproven |
|---|---|---|
| Interpret the story | [Two model readers](case-001-d-context-input-results.md) noticed that the narration turns evasive replies into guesses. They assigned the August claim differently. | Whether a model can separate who reported the date from who described the role without prompts supplying the answer. |
| Check observable constraints | [Export checks](case-001-d-integrated-check-results.md) catch four known corruptions. [R11.4A](case-001-r11-4a-results.md) filtered 17 ideas neither critic selected but its ranking trailed noun matching. | Whether a sound decision survives incomplete or stale annotations. Passing checks cannot certify meaning. |
| Challenge the first decision | R11.4A critics agreed on seven of nine first choices. In the attribution experiment links improved no aggregate reserve result over records. | Agreement is not evidence that a second reader corrects more errors than it introduces. Manual links were not a model comparison. |

## One proposed experiment

Use the same short sequence before and after review. Keep the narrator's guesses separate from the written replies. At the SD portrait ask what a cut would add versus holding. At the August return preserve the difference between a dated mention and appointment. The [Venimee study](case-001-r11-6-results.md) motivates testing whether leaving a cue visible lets another action carry meaning. It supplies no required duration.

Compare a first paper decision, the same decision after observable checks, and the checked decision after one separate model read with the same evidence. Preserve first decisions before the critic runs. Require a specific adverse inference and supporting evidence for a proposed change. Keep is valid. Reapply the same checks to both branches. Count an introduced false claim even if the new wording sounds better. Include known-good decisions as controls and report deliberately introduced errors separately from natural ones. If the first pass has no errors there is no estimate of repair effectiveness on natural errors.

## Executor prompt

Only on direct assignment.

```text
Mode: IMPLEMENT_PLAN
Use C:/Users/mfr/Documents/MyTools/ADRIE-RESEARCH, research/editorial-intelligence, HEAD 39baf92a. Read ../Adrie-handoff-20261225.txt fully first, AGENTS.md, applicable Superpowers, Ponytail and Karpathy guidance, .superpowers/sdd/editorial-intelligence/progress.md and its plan, docs/research/ROADMAP.md, case-001-d-second-read-review.md and its linked research notes. Check both worktrees read-only, D and prior result hashes. Stop conflicting writes on drift.
Use only existing redacted local evidence and private new D-second-read scratch and archive. Use separate in-session model contexts for the first editor and critic, no external model service. Disclose shared model family, leaked context, manual inputs and missing independence. Never show the decision key or preferred edit to either reader.
- [ ] Freeze a factual brief, permitted actions, evidence references, keyed hard violations and deliberately ambiguous cases before responses. Use the original Angell question, reveal, hold, dated return and missing-evidence fallback. Add a small reserved synthetic contrast set. Keep creative preferences outside the factual score.
- [ ] Keep voice fixed. Save the first paper decisions, observable checks and checked baseline before critique. Mix valid controls and seeded errors anonymously, with origins logged separately. Allow keep, change or review. Require evidence and a specific reason. Use identical evidence and checks on the revised branch. Avoid forced edits. Do not treat paper suggestions as rendered behavior.
- [ ] Test the scorer first. Report corrected violations, new violations, unnecessary interventions, unresolved cases, coverage and paired differences separately for natural decisions, controls and seeded faults. Flag any new unsupported claim. Compare a caption-only change, conflicting attribution, wrong modifier, early disclosure, missing visual evidence, August and location. Document unscorable taste and remaining manual work.
- [ ] Inspect reused scripts. Run python -B -m unittest discover -v and python -B -X utf8 evaluate.py in two clean copies using saved decisions. Compare output hashes, recheck D, git diff --check and new notes. Distinguish scoring reproducibility from model repeatability. Write English docs/research/case-001-d-second-read-results.md, checkpoint and changelog with Next steps. Return to Reviewer in Indonesian.
No media, render, narration, new sources, network, contact, providers, imports, private records, product or roadmap changes, master writes, commit, push, PR, merge, deployment or publication. Keep D and Stage 2 open.
```

## Next steps

Keep D and Stage 2 open. On direct assignment test the incremental value and cost in errors of a second editorial read. Keep speaker, modifier, August, location, phone readability and independent recall unresolved. Myinstants stays parked. Separate authorization for render, sound, sources, R12, contact, sharing, providers, imports, product work, commit, push, PR, merge, deployment and publication.
