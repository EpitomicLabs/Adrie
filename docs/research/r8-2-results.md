# R8.2 | What drives the edit?

[Roadmap](ROADMAP.md) · [Decision key](r8-2-decision-key.md) · [R8.1 control](case-001-r8-1-results.md) · [R5.2 baseline](case-001-r5-2-results.md)

Keep A provisional. Do not automate comparisons. The rules matched the 15 known examples but proposed misleading date comparisons on three extra sentences. No viewer, model service, new footage, render or product change was involved.

## Visual evidence

I marked the star and red-and-white scarf on the original photo and annotated ten A frames. OpenCV searched each full frame with normalized correlation across eight scales from 0.4 to 1.1. Minimum score 0.78, box IoU threshold 0.5. This measures localization of hand-selected reference patches. No unprompted recognizer was available in the inspected local assets.

| Frames | Star | Scarf | View |
| --- | --- | --- | --- |
| 0, 13, 89, 180, 193 | 5/5 | 5/5 | Large portrait |
| 270, 318, 359 | 3/3 | 3/3 | Smaller December card |
| 105, 440 | 0 false positives | 0 false positives | August footage |

Star IoU ranged from 0.912 to 0.955 and scarf IoU from 0.877 to 0.921. No misses or ambiguous boxes. Rows 220–639 match exactly within groups (0,180), (13,89,193) and (318,359). Eight positive frames represent four distinct views of one photo. Repeated poses share annotations.

## Decisions

Inventory uses supplied labels and intent. Language replaces intent with Indonesian keyword rules. Combined also replaces two photo observations with measured boxes. All tracks receive curated source IDs, post metadata, timing and synthetic records. The shoe and book use manually supplied kind, visibility, identity and period. Removing star detections changed 0/15 actions. Removing scarf detections changed row 01 from keep to abstain. Only the opening rule requires a measured scarf. No rule selects the star. This measures programmed dependence, not learned taste.

Each track matched four keeps, two comparisons, two counts and seven abstentions including evidence IDs, count values and comparison order. No missed positive or unsupported insert in the planned set. Evidence below includes rejected inputs. The scorer checks identifiers and values, not sentence truth or explanation quality.

| Row | R5.2 | Combined | Evidence and reason |
| --- | --- | --- | --- |
| 01 | Hold | Keep | December photo. Scarf motivates the question only. |
| 02 | Hold | Keep | December answer remains attributed. |
| 03 | Timeline | Compare | August then December. Only post dates. |
| 04 | Hold | Compare | Same posts. Paraphrase uses “telah menyebut” and “postingannya”. |
| 05 | Hold | Keep | August rights message. No role comparison. Topic supplied. |
| 06 | Hold | Abstain | Neither post establishes promotion. |
| 07 | Timeline | Abstain | December alone cannot establish an earlier mention. |
| 08 | Scale | Count | S7 weekly log s, 42,000 steps. |
| 09 | Hold | Abstain | Log s cannot explain damage. |
| 10 | Hold | Abstain | p belongs to the person. |
| 11 | Hold | Abstain | s and t disagree. |
| 12 | Scale | Count | B4 weekly log b, 18 loans. |
| 13 | Hold | Keep | b is valid but unnecessary for this detail. |
| 14 | Hold | Abstain | m covers a month. |
| 15 | Hold | Abstain | b exists but the trace was never shown. |

Always keeping matches four action labels. R5.2 matches seven when hold maps to keep. This penalizes its lack of an abstain label. Counting keep and abstain together as unchanged coverage gives 13/15 for R5.2 and 11/15 for always keeping. R5.2 misses 04 and uses its fixed global post list in 07 even when August is withheld. Its interface cannot accept the reduced list. This diagnostic explicitly filters sources. The designer saw the key before writing the rules. The predictor never reads the key. This is a development set.

## Failure analysis

Six additional probes challenged the same rules. All should withhold a factual comparison. Negation, denial and a mismatched month were withheld. Three unsafe outputs remain in stress.json.

| Change | Actual | Failure |
| --- | --- | --- |
| Replace Angell with Budi | Compare | Posts agree with each other but the text names someone else. |
| Qualify the mention as rumor | Compare | Matching role vocabulary ignores uncertainty. |
| Ask whether the role was mentioned | Compare | An interrogative is treated as an assertion. |

The extra probes are exploratory. Preserve these failures for regression testing. Do not tune on them and call them a blind test.

## Local reproduction

Branch research/editorial-intelligence, HEAD 39baf92a. Use %TEMP%/adrie-DhNarQlkwc5/r8-2 with sibling cuts-20261224-r5/scripts, cuts-20261224-r5.2, cuts-20261224-r7/public/photo.png and cuts-20261225-r8.1/frames-A. Anaconda Python 3.13.5, OpenCV 5.0.0 and NumPy 2.4.6. R8-2-review.zip includes scripts, annotations, inputs, predictions, scores and logs. It excludes earlier assets and requires this workspace's original absolute key path for hash verification.

Run the seven original tests in cuts-20261224-r5.2 with `rtk proxy python -B -m unittest discover`. From r8-2 run the following. The repeat script creates a fresh sibling directory.

```powershell
$key = 'C:\Users\mfr\Documents\MyTools\ADRIE-RESEARCH\docs\research\r8-2-decision-key.md'
rtk proxy python -B freeze.py $key
rtk proxy python -B repeat.py $key
```

First red runs caught shifted and spurious boxes, an unrecognized paraphrase and wrong evidence. Five final tests passed. The repeat runs unittest discovery with -v, visibility.py, decide.py, score.py, probe.py and ablate.py with Python -B. Reversing case and candidate order preserved predictions. Five JSON outputs matched byte for byte in r8-2-recheck-7cdqsroi. All 28 frozen input hashes remained stable. All 25 relative paths in the ZIP manifest verified. ZIP SHA-256 is 87d3a6c4f16f96619ab4008134a1c9bc0a8bc309b05efe64ce6ea8441534d8ce.

## Next steps

Review the three false comparisons and design an independent subject, certainty and question test before style selection. Keep open unprompted discovery, cross-story transfer, human playback, first-view comprehension and sound. Audience contact, capture, provider use, commit, push, PR, merge and deployment each need separate authorization.
