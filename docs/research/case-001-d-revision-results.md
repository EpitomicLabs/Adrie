# Angell D · When does an edit invalidate an earlier decision?

2026-12-27 · [Prior source check](case-001-d-source-link-results.md) · [Stage 2](ROADMAP.md)

**Do not let this rule approve a revised cut.** Checking the prior source record again still allowed a question to turn into a statement. Checking the actual revision caught that change but missed four others across layout, movement and context.

## Comparison

Start from previously permitted cases, never from rejected decisions. In 38 constructed Angell revisions, nine could reuse the local decision under the author's assumptions and 29 needed some review. Each flag suspends scheduling. Text flags cover wording or attribution, visual flags cover view evidence, and window flags cover timing or adjacent context. Score whether to stop separately from which flags to issue.

| Policy | Correct stop or reuse / 38 | Missed stops / 29 | Unnecessary stops / 9 |
|---|---:|---:|---:|
| Reuse all | 9 | 29 | 0 |
| Recheck everything on any change | 29 | 0 | 9 |
| Run prior source rule again | 12 | 26 | 0 |
| Compare selected dependencies | 32 | 4 | 2 |

The old rule receives the edited wording and changed claim fields it understands, with the old visible-region record. It does not consume geometry or scheduling. Only the new diagnostic has field-level checks for those inputs. This comparison is not a benchmark against a production invalidation system. The selective method matched the exact requested review areas in 32/38. It flagged both equivalent rewordings because it checks words and punctuation, not semantic equivalence. The author assumed unchanged voice timing in those two controls. A new recording would need independent alignment.

Four additional [Venimee controls](case-001-r11-5-results.md) matched the selective keys. Planet can change background while retaining the same comment, but losing that comment changes the reading task. Mundur's physical step cannot establish resignation, and removing the lead-in can lose the wordplay. These are synthetic contrasts from existing notes.

## Where the detector failed

| Change | Why permission was reused | Review needed |
|---|---|---|
| Break before “hak siswa” | Whitespace normalization removed the layout change | Inspect wrapping and legibility even when words stay identical |
| Preceding line denies the role | Stored context tag remained unchanged | Recheck the referent of “jabatan itu” in the next line |
| Moving mask briefly shows the answer | The checker reads one static rectangle | Check the path until the reveal, including intermediate frames |
| Spoken cue shifts by nine frames | Caption window stays fixed and word offset is ignored | Compare accent with the new word alignment |

The last three deliberately exercise inputs the rule does not consume. Unknown changes can pass silently. A stop means review is needed, not that the modified edit is necessarily bad. These are hypothetical revisions, not observed defects in D.

## Boundary check after scoring

The [opening](case-001-d-reveal-timing-results.md) motivates a simple test. Use artificial 100 × 100 coordinates, a required region ending at 50 and an answer beginning at 60. Touching the edge at 60 is safe. With a window starting one frame before the permitted reveal, the rule allowed only bottom positions 50 through 60. At the release boundary and one frame later, positions 50 through 100 were accepted. The assumed release is supplied, not discovered.

With identical safe endpoints at 60, a middle position of 61, 63, 70 or 80 escaped the static decision. Passing each of the three positions separately to the unchanged checker caught the middle one in all four constructed paths. This does not prove three samples suffice. The mapping uses no real pixel or motion measurements. A previously unapproved item stayed blocked even when the new flag was positive.

## Reproduction and limits

Private archive D-revision. Code, tests and protocol locked before scoring. Prior records, edits and expected decisions are separate files. The same author supplied the manual source interpretation, synthetic geometry, relative release, duration budget, story labels, test changes and keys. The diagnostic compares these values and never regenerates an annotation. It does not read rendered frames, judge tone or measure audience comprehension. No new media, product change or provider use.

Ten of 15 tests failed on a reuse-only stub. All 15 passed twice. Copy the Python, Markdown, text and JSON input files except report.json into an empty directory. Run python -B -m unittest discover -v, python -B -X utf8 probe.py and python -B -X utf8 audit.py. The report, summary and post-score audit matched byte for byte. Report SHA-256 208e909c015aa8b0730cb0cd77b0a3c6aedef6823478f9c166f0213f14a12450. D, the prior source-link report and roadmap digests remain unchanged.

## Next steps

Return to Reviewer. Keep D and preserve E. Stage 2 stays open. Move back to an integrated paper edit on existing materials. Compare the written exchange, portrait hold and return to the earlier concern against the same brief with the key source withheld. Carry the four revision failures into review of the continuous sequence. Do not authorize a render from static checks. Keep first-view independence, August and school location unresolved and Myinstants parked. Separate gates remain for viewer contact, media, providers, sources, imports, product, commit, push, PR, merge, deployment and publication.
