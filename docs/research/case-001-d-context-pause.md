# D · Sentence context and pauses

**Decision.** Keep D unchanged. The candidate catches several early disclosures but fails when a negative applies to a different fact. Its pause rule only follows a short list of particles. Neither result supports automated editing or another render. This is a private test of a [timing proposal](case-001-d-reveal-timing-results.md), outside the product planner.

## What changed

First reproduced the previous behavior. Inserting a determiner between a negative and a two-word answer bypassed the guard. Appending a word before the question mark did the same. On Angell, a gap of 2, 8, 20 or 62 frames left reaction onset at 263.

The new rule keeps the same word matching, geometry and motion speed. It scans the surrounding sentence for a question mark and a manually chosen vocabulary of uncertainty or denial. It needs exactly one surviving mention. The baseline checks the last matched token and the token immediately before the match. Neither rule resolves the scope of a claim.

For a following discourse particle in the same sentence the candidate waits for its onset. A gap longer than half a second triggers a hold and a request for review. Half a second is an experimental choice. No direct evidence establishes an optimal limit. The [observed D landmarks](case-001-r11-6-results.md) were known to the designer.

## Separate author, 40 text cases

A separate model agent without the prior conversation was asked to write 12 groups of assertions, denials and questions or guesses, plus four cases with later confirmation. It supplied Indonesian sentences, exact two- or three-word labels and the occurrence to release. The author knew the requested categories. This is a structured synthetic set from one model family. The candidate hash was recorded before reading the returned cases. The main researcher transcribed the lines, wrote the evaluator and ran the tests. The scoring code was written after seeing the examples. There was no human or independent audit of labels.

Each token is spaced eight frames apart with six frames of activity. All rows share the existing geometry and 40 extra frames after the last token slot. The rule receives word intervals, the label, annotated regions, image kind, fps and duration. Expected occurrence and group ID stay with the evaluator. A review counts as correct when no mention should be shown. This measures agreement with the text decision key, not visual quality or independent evidence of truth.

| Decision | Previous | Candidate |
|---|---:|---:|
| Correct first occurrence | 12/12 | 12/12 |
| Correctly withheld | 12/24 | 23/24 |
| Incorrectly exposed | 12/24 | 1/24 |
| Correct later confirmation | 1/4 | 2/4 |
| Missed later confirmation | 3/4 | 2/4 |
| All correct decisions | 25/40 | 37/40 |

The candidate exposed a speculative wrong-number statement beginning with the Indonesian reduplicated form “Jangan-jangan”. Punctuation removal inside the token produced an unrecognized word. Reported denial of a pipe leak and an initial suspicion of a misprint both left two competing matches. The later confirmations were withheld. Removing sentence punctuation from the same cases left the candidate at 12/12 direct, 22/24 withheld and 0/4 later confirmations. This is a sensitivity test with repeated material.

## Adversarial checks after locking

On eight separate designer-written probes, the old policy got four of four assertions and zero of four negative or uncertain statements right. The candidate got one of each right. The resulting 2/8 is deliberately diagnostic. It cannot estimate audience or production error rates.

- The new rule blocks a teacher's identity if a subsequent relative clause says the teacher dislikes being late. It also blocks a correction from coach to goalkeeper and a “not only” construction.
- Reported appointment, rumor and indirect denial all escape the vocabulary check. A list of extra trigger words could improve this set while suppressing unrelated true claims.
- In the previous 23 fixtures the formerly withheld embedded question followed by confirmation now releases at the later mention. The long pause now requests review. No other answer onset or review flag changed.

## Angell timing

| Milestone | D | Previous | Candidate |
|---|---:|---:|---:|
| Answer begins | 243 | 243 | 243 |
| Answer complete | 246 | 244 | 244 |
| Second face begins to open | 265 | 263 | 265 |
| Full mouth band exposed | 272 | 271 | 273 |
| Movement complete | 277 | 275 | 277 |

The two-frame start correction leaves full-mouth error unchanged in magnitude and reverses its sign. The method uses a linear boundary while D uses an eased reveal. A closer match to D on two landmarks says nothing about comic impact.

For the actual two-frame gap, motion waits for the particle at 265. At gaps 8, 14 and 15 the proposal starts at 271, 277 and 278. At 16, 20 and 62 it holds the answer. At 20, replacing the next particle with an ordinary adverb or removing the tail altogether returns onset to 263. The one-frame cliff and word dependence are failure modes. The pause variants extend the available duration too. No claim about perceived silence or prosody. The text, alignment, roles and visible bounds remain manual or inherited inputs.

## Verification

Private evidence under D-context-pause in the existing research archive. The author implemented and verified the rules. The separate agent supplied only the test text. Seven unit tests initially produced five failures against the frozen baseline including subtests. All seven passed in two directories after the change. The JSON result and text report matched byte for byte. The baseline starts 7d9033246496, the candidate 468976581d74 and the JSON result f916fb879de7. File digests in lock.txt guard the two rule files. No logic changes after scoring.

To reproduce, copy the Python files, inputs.json, keys.json, independent.txt and lock.txt into an empty directory. Use python -B -m unittest discover -v and python -B evaluate.py. The latter creates results.json exclusively. The original D and roadmap digests are unchanged. No new media, provider, product edit or viewer contact.

## Next steps

Keep D as the reference and Stage 2 open. Prioritize pairs where the same negative applies to the answer versus an unrelated property. Compare evidence for each mention before adding more word filters. Test pause handling independently of particle identity and available duration. Keep the optional catalogue parked. All existing media, product, viewer and publication gates remain unchanged.
