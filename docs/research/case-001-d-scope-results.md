# Angell D · Scope and fixed-duration reaction results

[Approved comparison](case-001-d-scope-review.md) · Offline, 2026-12-26

Keep D unchanged. Reject automatic release from this revision. The phrase “air panas” occurs in both availability and nonavailability statements. A label alone never tells the editor whether it stands for a thing, its availability or a claim by a speaker. This ambiguity also affects what the keys measure.

## Language

A separate model agent supplied 12 contrast pairs and six repeated mentions without access to the rules or files. It knew the requested constructions. The three main rule files were locked before reading its responses. The vocabulary control uses the additional doubt words with the earlier sentence guard. Inputs and keys were frozen before scoring. The scorer gets the label and words with synthetic alignment (eight frames per token, six active) and inherited geometry, with 40 frames of extra room. Only evaluation sees the keyed occurrence. No factual verification or audience evidence.

| Fresh 30 | Exact | False release / 14 | Missed / 16 | Both sides correct / 12 | Exact without punctuation |
|---|---:|---:|---:|---:|---:|
| Frozen sentence | 17 | 3 | 10 | 3 | 17 |
| Split every comma | 22 | 4 | 4 | 7 | 17 |
| Extra vocabulary | 17 | 2 | 11 | 4 | 17 |
| Local scope | 19 | 4 | 7 | 6 | 19 |

No wrong occurrence among released confirmations. Local scope found just one of four later confirmations, missing three. Stripping punctuation changed seven comma decisions and zero local decisions on this set. These are paired reruns. In the earlier four role sentences with two targets each, local scope scored 8/8 with a comma, period or semicolon and 6/8 without punctuation. Its dependence on punctuation still matters.

The revision treats some connectors as resets, retains some preceding doubts and exempts nonexclusive negatives. It checks ordinary negation before the target, losing “tidak terbuka” and “belum tersedia” after it. Both are new false releases. “Kukira” and “mempertimbangkan kemungkinan” also escape. Conversely an earlier doubt can suppress a confirmed second mention. A correction after the target may invalidate the entire answer.

| Separate checks, exact | Sentence | Comma | Vocabulary | Local |
|---|---:|---:|---:|---:|
| Old 40 | 37 | 37 | 40 | 40 |
| Seen probes 8 | 2 | 3 | 5 | 8 |
| Author stress 12 | 4 | 2 | 6 | 8 |

The 12 targeted cases were written after seeing the new sentences and before scoring. Local scope released three of six unsafe cases, including “Dia penjaga gawang, tetapi kabar itu palsu.” Comma splitting released five. The vocabulary control released none but missed all six positives. No retuning. These small designed sets cannot establish general error rates.

## Movement

At 30 fps, 50 feasible gaps per tail across fixed exclusive ends 298, 310 and 340. Gaps range from 2 to 13 at 298 and 2 to 20 elsewhere. Start window 263 through end minus 25 reserves 13 movement and 12 subsequent still frames. The following counts measure feasible starts under each policy.

| Policy | aja / 50 | dulu / 50 | Full mouth before next word, aja / dulu |
|---|---:|---:|---:|
| Frozen | 37 | 50 | 0 / 29 |
| Advance up to three frames | 40 | 50 | 0 / 29 |
| Remove half-second guard | 47 | 50 | 0 / 29 |
| Both | 50 | 50 | 0 / 29 |

All 400 decisions retained the answer at 243. At end 298 and gaps 11–13 the advance starts at 273, one to three frames before “aja”. The full mouth appears at 281, five to seven frames after the word starts. Motion ends at 285. With a synthetic mouth at 642–672 instead of 880–942, all three hold. Full visibility does not measure the first perceptible smile. The adverb is a control for the particle branch. Its meaning differs.

Removing the cutoff releases even a 62-frame pause at synthetic end 380. On 23 inherited fixtures only the 20-frame pause case changed, from review to movement. Keep long pauses for review. The original two-frame gap needs no advance. Both rules predict answer 243, full text 244, motion 265, full mouth 273 and stop 277. The [earlier measurement](case-001-d-context-pause.md) puts full mouth at 272 in D. No new viewing, sound or render. Timing and image bounds are supplied, along with the intended answer and image role. The prototype computes text matching and boundary timing only.

## Verification

Private archive D-scope. Six of ten tests failed against the earlier rule. All ten passed in scratch and in a clean sibling after correcting an empty copy attempt. The generated comma and scope files, result.json, report.log and audit.log matched byte for byte. The author ran the checks. Frozen context starts 468976581d74, revision 41e5c4f947ea. D and roadmap digests unchanged.

Copy the Python and text files and inputs.json to an empty directory. Run python -B -X utf8 make.py, python -B -m unittest discover -v, python -B -X utf8 compare.py and python -B -X utf8 audit.py in order. The scorer verifies lock.txt and creates result.json exclusively. evaluate.py supplies old probes by static parsing only.

## Next steps

Retain Angell D and keep Stage 2 open. Return to Reviewer. Define the full assertion and its speaker before testing further word rules. Review short advances separately from long pauses. Independent first-view evidence on August and school location remains pending. Keep the optional Myinstants catalogue parked. Each viewer contact, render, audio, source, provider, import, product change, commit, push, PR, merge, deployment and publication requires separate authorization.
