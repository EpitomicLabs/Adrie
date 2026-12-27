# Angell D · What survives when a channel disappears?

[Assignment](case-001-d-channel-loss-review.md) · [Paper schedules](case-001-d-integrated-paper.md) · [Prior checks](case-001-d-integrated-check-results.md)

Keep D. In the B paper fallback, a listener can still hear “aja kok” after its caption disappears. A muted viewer then has only the role. In A, the original written line carries the understatement even when muted. A sentence can preserve a fact and lose its delivery in just one channel. This supports an editor-facing warning about missing access. It cannot establish that any version is funnier.

## Reading the experiment

The [documented D reveal](case-001-d-reveal-review.md) is a reference. A and B here are the integrated paper exports. No audio or picture was changed or replayed. A derived schedule description changes one field or a combination of fields. Source records stay fixed. Removing a source line models the availability of that line independently of facial motion. Such changes are counterfactuals, potentially impossible with a particular crop. No schedule is a new viewing copy.

| Change | Remaining evidence and limits |
|---|---|
| B caption shortened to “Kepala sekolah” | Role in text, understatement only in the adapted voice. Muting removes access to the latter. |
| A source line removed | Narrator still carries the role and understatement. The creator's precise “Iya, iya. Kepala Sekolahnya aja kok” disappears from view. The record remains with the editor. |
| A source line and adapted reply removed | Neither verbal cue survives the answer beat. A smile and reaction alone do not state the role. A later SD label can still disclose it. The experiment does not score whole-story recall. |
| A smile reveal withheld | The written and spoken answers remain. The shift in expression disappears. Humor stays unknown. B starts with an existing smile, so it never had this change to lose. |
| A reaction removed | The 13-frame break between phrases stays. Its ten scheduled reaction frames are freed. Room tone, audibility and silence are unknown. |
| A gap reduced to zero | All ten scheduled effect frames fall outside the gap. This is a conflict simulation with a fixed relative cue, without retiming any audio. |
| Credit removed or speaker words removed | Provenance and attribution are separate. Removing one leaves the other. Credit alone cannot identify the speaker. |

In A the scheduled full answer lasts 52 frames, 19 before the smile movement, 12 during and 21 afterward. This uses the planned movement span. It does not measure when a viewer notices the face. D's recorded landmarks are answer complete at 246, smile reveal starting at 265 and full smile visible by 272. In D the [reaction starts at 161](case-001-r11-8b-results.md), 82 frames before the spoken role. Its nearest setup is the guesses. The fit measurement uses A/B's proposed 159–168 interval only. Muting leaves scheduled fit intact.

The [Venimee observations](case-001-r11-6-results.md) explain why these distinctions matter. Mundur gives the action room after words leave. Angell's written answer persists into the expression. Punch retains the object while its presentation changes. Shoes keeps printed evidence available. None provides a minimum reading time for this case.

## Locked comparison

A separate model agent authored and sealed 18 synthetic pairs with shared instructions and no checker access. The main author wrote the 20 Angell controls and key, then locked the logic before opening the reserve. Both methods receive the same manually supplied role and understatement anchors and accessible strings. All before states were positive on both questions and recognized by both methods. Results quantify decisions on the after state only. The baseline uses case-insensitive substring presence. The prototype also normalizes tokens, handles limited variants and can withhold a decision. No general understanding or human labels were tested.

| Set and method | Both decisions correct | Missed losses | False loss warnings | Unknown when lost / retained |
|---|---:|---:|---:|---:|
| Angell substring | 18/20 | 1/7 | 1/33 | 0 / 0 |
| Angell prototype | 20/20 | 0/7 | 0/33 | 0 / 0 |
| Reserved substring | 9/18 | 6/17 | 5/19 | 0 / 0 |
| Reserved prototype | 11/18 | 2/17 | 1/19 | 2 / 3 |

Unknowns count against exact matches. On the reserve, role had zero misses, one false warning and one unknown. Understatement had two misses, zero false warnings and four unknowns. The 20 authored channel-loss sets matched exactly. No reserved score covers gesture, timing, credit or attribution. Some controls repeat the same words while changing other fields. The pair counts are descriptive.

- “Saya penjaga gedung. Kuncinya cuma satu.” keeps the role. The checker assigned “cuma” to the person instead of the number of keys.
- “Aku cuma bendahara kelas.” replaced “bendahara desa”. It lost the original role but the checker kept the qualifier about a different role.
- “Saya bukan hanya pelatih basket, saya juga wasit.” still asserts the first role. The negation shortcut dropped it.
- The conditional guide example produced two unknowns. The three remaining unknowns concerned reworded understatement. The garden and choir labels allow modest descriptions of work without an explicit job title. That distinction is debatable. Labels were preserved.

## Nine post-lock diagnostics

See boundary.py and boundary.log separately from both scores. Replacing both speaker cues with “Kata narator,” triggered no loss. The presence flags cannot establish identity. “Kepala sekolah. Foto ini aja kok.” also passed the meaning check. An unrelated spoken sentence kept the voice-presence flag even when both verbal meanings disappeared. A one-frame lead produced a 1/12/21 exposure record without an editorial verdict. The other diagnostics remove expression, leave a reaction without role wording, remove only one speaker channel while changing the other, combine mute with a hidden answer and move the reaction past the gap. No adjustments followed.

The automatic portion reads prepared rows, word times and mask annotations, compares channel availability, counts interval intersections and checks limited text patterns. Humans or models supplied meanings, source links, style assumptions, anchors, test mutations and the decision to examine this beat. The source-record flag checks a prepared parent relationship. Credit, narration and attribution flags check presence. No factual or publication clearance follows.

## Reproduction

Private archive at `D:/Adrie-Research-Archive/Editorial-Intelligence/D-channel-loss`. In two empty folders copy all files listed in key.lock and final.lock plus both locks, reserved.sha256 and boundary.py. Omit generated results.json. Run the following in each.

```text
python -B -m unittest discover -v
python -B -X utf8 evaluate.py
python -B -X utf8 boundary.py
```

The stub exited 1 with 24 failures including subtests. The first evaluation stopped before reading examples because the reserved digest contained no filename. Only the evaluator's digest reader changed. preflight.lock and final.lock preserve the identical checker hash. All three final commands exited 0 twice. All five test methods passed, including 20 paired subtests. Scores, diagnostic logs and results matched byte for byte. The SHA-256 of results.json is `ACBBAF55282A77553A8555330A5E47C813CB2CA52F772CE7BCF9EB1318CF7D10`.

## Next steps

Return to Reviewer. Keep D and Stage 2 open. Review the two observed failures first, especially a change of speaker with intact text and a qualifier attached to a different object. Check prior scope and source-link work before any new experiment. Preserve independent first-view recall of August and school location, phone reading, and the unresolved humor question. Leave Myinstants parked. Render, audio, new sources, R12, contact, sharing, providers, import, product edits, commit, push, PR, merge, deployment and publication each need separate authorization.
