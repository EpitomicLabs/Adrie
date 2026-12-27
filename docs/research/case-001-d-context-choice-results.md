# Angell D · Does added context change the right decision?

[Review](case-001-d-context-choice-review.md) · 2026-12-26 · offline diagnostic

The extra labels mostly restricted sound proposals. They did not outperform a simple shortcut at finding the correct gap where a reaction was wanted. Purpose helped select marked clauses, but the prototype accepts a negated solution. Keep it out of unattended editing.

## D, already known

The same archived words were run twice with different manual descriptions. For the opening, game, host, playful and writing produced [159,169), the same ten-frame reaction as [text alone](case-001-d-cue-choice-results.md). The written challenge settles at 161, the selected start in D. The writing label supplies no completion time and did not fix that lead. For the closing, action, host, neutral and still selected hak siswa at [659,690). With a synthetic sign-off the proposal retained that occurrence at [659,691), extending one frame into the gap. Text alone switched to the sign-off. The still label describes relative calm, not measured immobility, and is ignored by the phrase path.

These are two evaluations of the full transcript under different beat descriptions. A person chose which output to use. No automatic segmentation or integrated timeline was produced. Only range proposals were tested. The [earlier timeline limits](case-001-d-timeline-check-results.md) still apply.

## Matched diagnostics

Twelve script pairs per task, 24 decisions each. Members share exact text and timing. The author wrote the rules, then the synthetic scenarios and keys after locking the implementation. This is an exposed design exercise. Labels are directing preferences. Cases are dependent. Do not infer a general error rate.

| Reaction policy | Exact / 24 | Correct gap / 11 wanted | Proposed on 13 hold or review |
|---|---:|---:|---:|
| Always silent | 8 | 0 | 0 |
| Frozen text | 9 | 4 | 6 |
| Playful and final feasible question | 9 | 8 | 11 |
| Context | 17 | 7 | 3 |

A hold is a decision for silence. Review means unresolved. Counting them together gives 11 for text, 10 for the playful shortcut and 17 for context. The context path got all five review cases right but still proposed sound on three of eight intended holds. Two were the same routine turn-taking prompt. The other was an unresolved investigation of missing public funds mislabeled playful for the stress test. Two wrong gaps came from choosing an earlier exchange and the wrong question within an exchange. One wanted reaction was suppressed for visual action and one was referred for speaker uncertainty. No reaction was played.

Nine pairs changed the desired decision. Context got both sides right in five. Among pairs differing only in purpose, tone, visual label or speaker, the respective counts were 2/3, 1/2, 1/2 and 1/2. Removing those fields one at a time gave 7, 9, 9 and 10 exact decisions out of 24. Missing inputs often force review by construction. This is dependence on required fields, not measured importance. Different descriptions of action may imply a gesture that carries the joke like [Mundur](case-001-r11-5-results.md) or one that benefits from sound. The label cannot tell which. A stable written reference like Planet does not establish that the viewer finished reading.

| Emphasis policy | Exact / 24 | Correct occurrence / 17 wanted | Proposed on 7 hold or review |
|---|---:|---:|---:|
| Frozen final clause | 2 | 0 | 5 |
| Last two tokens | 7 | 7 | 7 |
| Context | 19 | 14 | 2 |

The contextual candidate follows explicit problem or action markers. It chose different occurrences of akses air when the purpose changed. Of ten pairs with different keys, eight were fully correct. Six of eight purpose-only contrasts were fully correct. Missing purpose or speaker left five exact judgments, all reviews. Removing visual or tone made no difference because the phrase path ignores them. Three desired selections went to review, including two implicit clauses in the same story. Both false proposals emphasized uang tunai in “Bukan solusinya uang tunai.” The rule checks negation after the marker, missing the denial before it. The two errors share a script. Many examples use the candidate's own verbal markers, an advantage that limits interpretation.

## Audit trail

Manual inputs include purpose, speaking role, tone, visual category, preferred reaction question or abstention, intended word span and effect duration. The program reads no keys, IDs, target indices or frame targets in the decision function. It takes timed words plus four context fields and duration metadata. It computes question selection, fit, centering and accent bounds. The evaluator checks exact occurrences and gap ordinal, not acoustic or typographic quality. No source verification, automatic intent inference, measured emotion, media, new viewer evidence or product change.

Private archive D-context-choice. Seven of ten initial checks failed on a constant hold. Ten passed twice. The prior rule hash was verified. Inputs and keys were frozen separately before scoring. A post-score audit counts matched pairs and collapsed abstentions without modifying outputs. In two empty copies use all Python files, JSON except report.json, and text and Markdown inputs. Run python -B -m unittest discover -v, python -B -X utf8 probe.py and python -B -X utf8 audit.py. Summary, audit and report.json matched byte for byte. Report SHA-256 5d7551d8cfbe3985d8d1572d468555316f68c604e0f1b5848d1f671b6806136c.

## Next steps

Return to Reviewer. Retain D, preserve E and keep Stage 2 open. Reject unattended decisions. Prioritize an independent check of context annotation and speaker attribution on existing materials before adding rules. Separate the decision to use a reaction from where to place it. Keep first-view independence, August and location unresolved and Myinstants parked. Separate approval for viewers, sources, media, providers, imports, product, commit, push, PR, merge, deployment and publication.
