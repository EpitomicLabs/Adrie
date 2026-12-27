# Angell D · Four checks on exported paper schedules

[Review and assignment](case-001-d-integrated-verification-review.md) · [Original schedules](case-001-d-integrated-paper.md) · [Original audit](case-001-d-integrated-results.md)

Keep D. The additional checker detects all four original corruptions. It accepts a complete reply just one frame before “aja”. That boundary is a structural convention. At 30 fps it offers only 33 ms before the expression cue. The reply can remain visible afterward. No reading, humor or audience conclusion follows.

## Decision key and mechanism

The original checker runs before probe.py attaches spoken_onsets. Rechecking the completed export allows comparison against the separate word clock. The existing title test examined text and row name, the mask test prevented early exposure, and quotation checks covered only text present. Missing visual evidence could therefore pass.

In a private sibling, extra.py checks the following independently of the original generator and validator.

- From spoken “tertulis” to the start of “Sejak”, require the printed asset, matching label and evidence d in every covered row. This includes split holds.
- For each half-open row interval compare the complete ordered spoken_onsets list with word starts. The supplied clock uses inclusive word ends. A missing clock, ambiguous anchors or broken coverage requires review.
- On the frame before spoken “aja” and through the expression until “Di”, require the role with evidence c. For A require S1, the recorded answer and the mask at or beyond its annotated edge. For B require the visible role caption on S4. The answer does not have to be complete at voice onset.
- During both words of “Kata Angell,” require the visible attribution and evidence c. This checks who is speaking. Source credit is a separate field.

The author provided the asset mapping, anchors, timing rules and key. A separate model agent received the same rubric and source records and sealed its cases without seeing the checker or tests. The main author opened that file for inspection after freezing the checker and evaluator. There was no retuning. The examples share one story and an explicit rubric. No human or independent production validation occurred.

## Results

Counts refer to schedules unless specified. A pass on a corrupt schedule means no warning at all. The new column isolates only the four checks. Combining both checkers would retain the incumbent false alarms.

| Split | Corrupt | Old passed | New passed | Valid | Old flagged | New flagged | Review |
|---|---:|---:|---:|---:|---:|---:|---:|
| Author | 10 | 10 | 0 | 6 | 2 | 0 | C retained |
| Reserved | 11 | 8 | 0 | 4 | 1 | 0 | None |

The old checker uses the original word clock, so shifting a whole timeline and clock together by six frames produced two warnings. A differently named continuation of a valid hold produced the third. All three old warnings on corrupt reserved examples came from the same continuation-name check. One reserved mutation removed four properties together.

| Class | Author faults | Reserved faults | New misses, author / reserved | New false flags, author / reserved |
|---|---:|---:|---:|---:|
| Printed evidence | 4 | 4 | 0 / 0 | 0 / 0 |
| Spoken metadata | 2 | 3 | 0 / 0 | 0 / 0 |
| Reply | 2 | 4 | 0 / 0 | 0 / 0 |
| Attribution | 4 | 3 | 0 / 0 | 0 / 0 |

Exact flag sets matched 17/17 and 15/15. These are synthetic controls. The baseline audit separately reproduced all four misses on A before implementation.

## After scoring

Seven exploratory probes in limits.py stayed outside both scores. Both validators accepted the one-frame margin, omission of “aja kok” from B while the role remained, removal of the source credit, and a word moving inside its row. The last change preserves the onset list. Neither compares actual sound or pixels. The new rule flagged a title delayed by one frame even with consistent metadata. That strictness may cause editorial false alarms. Only the incumbent detected the missing earlier dialogue rows and a different portrait beneath the label. Keep the guards separate and inspect disagreements. The new checker assumes well-formed fields and a trusted clock. It does not assess new stories or free paraphrases.

## Reproduction

Private archive at `D:/Adrie-Research-Archive/Editorial-Intelligence/D-integrated-check`. Copy the files listed by lock.txt, key.lock and final.lock plus all three locks and limits.py to each empty directory. Keep the original local font available. Do not copy generated report.json, paper.md or scores.json. The sealed.py digest matches sealed.sha256. The key, author examples and tests were hashed before implementation.

The baseline adapter produced 13 failures including subtests and the missing clock. Final commands exited 0 in both working copies.

```text
python -B -m unittest discover -v
python -B -X utf8 probe.py
python -B -X utf8 evaluate.py
python -B -X utf8 limits.py
```

All 19 test methods passed twice including the original 17. The two executions reproduced the original JSON and paper and gave identical scores and summaries. SHA-256 of scores.json is `F808829C00C9A18296B1BC2316ABD7A75308440C57D1D8A0D04BC30A9AB226B6`. The original JSON remains `3A49832AC2DD3D2962B72E09E7E609CE7AE93F77B44FC8C19E1299A812F6361A`. This work adds no media or product integration.

## Next steps

Return to Reviewer. Keep D and Stage 2 open. Review whether preserving the understatement, source credit and enough reading time should be explicit requirements before more automation. Preserve the independent first-view protocol for August and school location, phone readability and attribution. Keep Myinstants parked. Render, audio, sources, R12, contact, sharing, providers, imports, product work, commit, push, PR, merge, deployment and publication each require separate approval.
