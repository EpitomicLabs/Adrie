# Angell D · Source support and permission to show a picture

[Review and plan](case-001-d-source-link-review.md) · 2026-12-27 · Offline diagnostic

**Keep D. Do not use this check to approve edits automatically.** It enforces consistency between supplied records. It accepts several false readings if a sentence changes while its labels remain unchanged.

## What the editor can use

| Story beat | Evidence available to the editor | What may be shown under the test rubric |
|---|---|---|
| Guess | The S1 written exchange contains both alternatives. The narration adapts them into questions. | A question-only region can serve as setup. Hold the full source and the publisher collage because they disclose the answer. Hold if the boundary is unknown. |
| Reveal | The written reply includes “Iya, iya. Kepala Sekolahnya aja kok”. The narration shortens it. | Retain the source wording when presenting a direct quotation. Treat the shortened narration as an adaptation. No evidence of a recorded interview. |
| Portrait | The S2 title crop specifically says SD. | The face crop alone cannot show what the title says. A printed label is not employment verification. |
| August | The [dated inventory](case-001-folkative.md) links the earlier post to a mention of the role. | The redacted jacket image can illustrate the person. The original wording and date are not visible proof in that crop. Nothing establishes an appointment date. |
| Return to the goal | The earlier source record attributes a rural education concern and student rights goal. | Retain the person as illustration. School location and achieved outcomes are unsupported. |

These are manual source descriptions and hypothetical visibility decisions, not pixel checks of the edited file. The question-only region represents a possible partial view of S1. The diagnostic does not find a safe crop or calculate a reveal boundary. The [earlier planner check](case-001-d-reveal-review.md) still applies.

## Comparison

32 authored Angell cases. The expected actions are six show as evidence, three illustrate, nine hold the picture despite supported narration and fourteen review the unsupported statement. A review does not assert that the statement is false. A hold requires a previously verified safe view or editor intervention.

| Method | Exact action / 32 | Unsupported accepted / 14 | Supported missed / 18 | Shown when hold or review required / 23 |
|---|---:|---:|---:|---:|
| Content words anywhere | 6 | 14 | 0 | 23 |
| Content words within cited source | 10 | 9 | 1 | 18 |
| Structured record and region | 32 | 0 | 0 | 0 |

The two lexical baselines only show or review. Neither can express a hold or illustration. Their query terms came from the author, and the selected cases intentionally reuse vocabulary. They are diagnostic controls, not measurements of the product planner. The structured method has much richer manual inputs. The same author supplied evidence, cases and keys after locking the decision code. A perfect match is circular evidence for editorial judgment.

Four separate [Venimee](case-001-r11-5-results.md) controls used Planet's retained comment versus a background without the comment, and Mundur's backward step versus a claim of resignation. The structured rule matched four, each lexical control two. These are hand-specified contrasts, not reanalysis of the films.

## Removal checks

Using only prepared Angell visible records, removing dates and excluding the August summary changed six actions to review. Five referenced the earlier post, including tests with a deliberately wrong or hidden picture. The sixth needed the December publication month. The three intended illustrations lost support. A protected or missing statement remains unknown. No attempt was made to uncover it.

Removing the December exchange, title or August parent separately changed ten, three and five decisions respectively. Other sources remained available. The filter photo had no positive dependency. Across 36 cases and all subsets of eleven records, 405,504 single-record deletion edges and 216 whole-parent removals produced no increase in claim support or display permission. These checks reuse the same examples. The property follows naturally from requiring a positive witness. It does not test whether the witness was described correctly.

## Post-lock failures

The separate stress run changed sentence text or annotation fields after scoring, without repairing the rule.

- Substituting appointment for mention, school location for topic or accomplished result for goal while retaining the previous labels still permitted illustration. A missing month field silently drops the date check.
- “Di situ nggak tertulis kepala sekolah SD” and “Mungkinkah tertulis kepala sekolah SD?” were both allowed as proof. The limited negation check recognized “tidak” but missed colloquial denial and uncertainty.
- Marking the full opening as spoiler-free or attaching the title record to a face-only view permitted display. Removing the visible parent or leaving the setup boundary unknown correctly held it.
- Missing origin and a shortened exact quote went to review. The same short text in reported mode passed. The quote check ignores casing and punctuation and checks the entire recorded line. It cannot establish authorship.

The code received one interpreted proposition at a time, including manually chosen origin, act, topic, source, mode, optional month, intended use and phase. It checked source identity, field matches, wording for exact quotations, selected negatives, and record membership in the proposed view. Narrator and reported person are distinguished by the supplied origin and mode only. No automatic speaker identification, clause extraction, OCR, independent fact verification or render. No one tested viewer response here.

## Verification

Private archive D-source-link. Eleven of fourteen development tests failed on the word-only stub. All fourteen passed in both working directories. Rules and protocol were locked before the labeled comparison. Input files, separate keys and scorer were hashed before scoring. Copy Python, text, Markdown and input JSON files except report.json to an empty directory. Run python -B -m unittest discover -v, python -B -X utf8 probe.py and python -B -X utf8 stress.py. The exclusive report, summary and stress log matched across copies. Report SHA-256 09a4ef459ff691aac86fa61fcfd7411672e7ce0293adfb39ec0a76b0be595935. D, prior input report and roadmap hashes remained unchanged.

## Next steps

Keep D, preserve E and return to Reviewer with Stage 2 open. Next test whether a revised sentence or crop invalidates its old interpretation before any scheduling. Include unchanged meaning after paraphrase, real changes in predicate or speaker, uncertain language, and a changed visible region on the same source. Do not auto-approve refreshed labels. Keep independent viewing, appointment date, location and the optional Myinstants catalogue pending. Contact, new material, providers, imports, product work, commit, push, PR, merge, deployment and publication remain separate gates.
