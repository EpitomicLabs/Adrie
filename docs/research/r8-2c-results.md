# R8.2C | What survives a scene change?

[Roadmap](ROADMAP.md) · [R8.2B](r8-2b-results.md) · [Source boundaries](case-001-folkative.md)

**Decision.** Do not automate inserts from raw narration. Review the paper edits separately from classifier performance.

## Design

Before prediction, freeze 22 researcher-written cases, labels, evidence and protocol alongside prior inputs. Nine cases reuse the same sentence referring to August. Five ask the same radio question. The remaining eight include student rights, an appointment question, a detail hold and two familiar synthetic objects. The radio repair log is invented. A person mentioning a role does not establish employment. A count cannot establish damage.

Each row has an available evidence pool supplied by the researcher. The action is compare, count, keep the image or abstain and flag an inference. The last two produce unchanged coverage for different reasons. Scoring checks source IDs for inserts, the earlier-to-later order and the period and count. Every method uses scoped Indonesian vocabulary and curated records. No model training or new inference service was involved.

| Method | Correct / 22 | Unsupported inserts | Missed useful inserts |
| --- | ---: | ---: | ---: |
| Current sentence only | 16 | 0 | 6 |
| Latest annotated referent, ignoring resets | 18 | 4 | 0 |
| Structured scene events, with resets | 22 | 0 | 0 |
| Rule extraction from scene text and evidence pool | 22 | 0 | 0 |

Only six rows require an insert. The current-sentence baseline has no prior referent and consequently misses all six. The latest-referent baseline incorrectly carries across a new topic, an unrelated story, a switch to a vehicle and a change from a shoe to its owner. The structured version clears the reference on interruption or doubt and preserves it during a silent hold. The raw path uses known names, keywords, the December cue and supplied records. Removing event annotations left raw predictions unchanged. This does not test independent discovery of sources.

## Additional cases after development

The unchanged raw extractor scored **3/12** on extra phrasing. Seven unsafe inserts occurred on a new speaker, a question, negation, a friend's role, two radios mentioned across sentences, a different edition and a disclaimed pair of shoes. Two useful inserts were missed on a new verb and a camera instruction containing “juga”. Examples are in challenge.json with original predictions. These probes were authored by the same researcher after seeing the first results. They are neither a random sample nor a blind benchmark. No fixes were fitted to them. Use these failures as regressions and evaluate new cases separately.

## Three paper edits

The self-contained compare.html opens at 9–12 seconds. All three use the same five caption windows over 16 seconds and the same existing media inventory. These are manually authored static proposals with fresh captions. They are not R8.1 variant labels, rendered edits or automatic storyboards.

- **A** stays with the December portrait until the August insert. Simple, potentially static. Control for B.
- **B** changes only 9–12 seconds versus A. The earlier post sits on the left. Test whether the extra date helps chronology or competes with the text. The photos alone cannot establish the role.
- **C** changes only 3–6 seconds versus A. It returns to August early for the jacket gesture. The dated wardrobe switch may imply a promotion. Assess independently from B.

Never infer a viewer benefit from these samples. No digital star was added. The original accessory remains visible.

## Reproduction

Use %TEMP%/adrie-DhNarQlkwc5/r8-2c or extract R8-2C-review.zip beside the previous experiment folders. The page works alone. The diagnostic expects sibling r8-2, r8-2b and cuts-20261224-r7. Run `rtk proxy python -B verify.py` for a fresh sibling repeat. It runs lock.py before and after, unittest discovery, engine.py, score.py, challenge.py and boards.py. The initial latest-only implementation failed four of six focus checks. Ten final tests passed. Twelve hashes held and five outputs matched byte for byte in r8-2c-check-vltf51rd. No product files changed.

Use `rtk proxy python -B page_test.py <local-headless-shell-path>` with the existing Chromium headless shell 1255. Six views, image loading and horizontal overflow passed at 390 and 1160 pixels. Visual review of the desktop comparison prompted a December crop adjustment. See preview.png. All 22 relative manifest entries verified. Archive SHA-256 9c1c09352bc0f94fa437cff259cd80819180024b29a7ef4bfcaa5318d991b6a0.

## Next steps

Review A versus B at 9–12 seconds. Keep automatic inserts off. Test fresh speaker and topic changes with independently annotated sources before style selection. Human playback, comprehension, audio and transfer remain open. Audience contact, capture, provider use, commit, push, PR, merge and deployment require separate authorization.
