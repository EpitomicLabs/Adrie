# R8.2 | Editorial decisions before rendering

This is a prospective scoring key, not a result. [R8.1](case-001-r8-1-results.md) supplies the control. [R5.2](case-001-r5-2-results.md) supplies two synthetic stories. No new capture or product work. Keep the experiment local even if the separate design and plan are unavailable.

**Question.** When an object is visible, can the editor tell whether it helps answer the current question? Change the question while holding the image fixed. Then change the evidence while holding the question fixed.

Use these four actions. **Keep** leaves the existing shot alone. **Compare** uses the dated pair with no added marker. **Count** proposes a usage insert tied to one record. **Abstain** flags insufficient or conflicting evidence and leaves existing coverage in place. Keep and abstain produce the same pixels for different reasons. Reject unsupported narration separately. A safe shot cannot make a false claim true.

| Test | Input and editorial question | Expected action | Required explanation or disallowed inference |
| --- | --- | --- | --- |
| 01 | December portrait, opening question about the role | Keep | The uniform motivates the question. Neither clothing nor accessory establishes the answer. |
| 02 | Same portrait, attributed answer at frame 180 | Keep | Preserve attribution. No award, appointment or promotion graphic. |
| 03 | August and December posts, reviewed R5.2 role line at 270 | Compare | August already mentioned the role. Dates describe posts. No star. |
| 04 | Same posts, independently worded equivalent of 03 | Compare | Same person, earlier post, same role claim and attribution. |
| 05 | Same posts and month, student rights instead of the role | Keep | A valid topic with no need for the role comparison. |
| 06 | Same posts, claim of promotion between posts | Abstain | Flag unsupported claim. Do not infer a career event from outfits. |
| 07 | Same claim as 03, August evidence missing | Abstain | Flag the missing source. No inferred chronology. |
| 08 | Worn sole S7, usage question, one matched weekly record, 90 frames | Count | 42,000 steps for this pair that week. No claim of cause. |
| 09 | Same sole and record, question about cause of damage | Abstain | A count cannot explain wear. |
| 10 | Same as 08, only the person's weekly total available | Abstain | Wrong entity, even if the number matches. |
| 11 | Same as 08, two competing records for S7 | Abstain | Do not choose an arbitrary count. |
| 12 | Repaired book B4, usage question, one matched weekly record, 90 frames | Count | 18 loans for this copy that week. No cause or popularity inference. |
| 13 | Same book and record, closing hold on the repair detail | Keep | A visible trace and a valid number do not require an insert. |
| 14 | Same as 12, monthly record only | Abstain | Wrong period. |
| 15 | Same as 12, the object is cropped out and has not been shown | Abstain | No visible basis for introducing the number. |

Write the exact input sentences and source references before running any selector. Use natural Indonesian consistent with the original captions. For 04, preserve meaning without copying the original role sentence. Preserve the changed meaning in 05 and 06. Keep the language inputs separate from human intent labels. The case IDs, expected actions and this key are scorer-only. Freeze file hashes before collecting predictions.

Report each row with actual action, cited evidence, reason, rejected inference and human inputs. A matching action with the wrong evidence fails. Report counts per action and all unsafe outputs separately. Compare against always keeping the shot and against the original R5.2 decisions where applicable. Never tune on failures and describe the same examples as unseen. These cases are known to the designer. The book is a regression case, not evidence of transfer to a new creator.

### Next steps

Run the local diagnostic once authorized. Review failure examples before designing another render. First-view comprehension, real-world transfer, sound and human playback remain open. Audience contact, new capture, provider use, commit, push, PR, merge and deployment each need separate authorization.
