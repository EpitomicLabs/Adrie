# R10 | Which detail helps explain the guess?

[Decision key](r10-decision-key.md) · [R9 pair](case-001-r9-results.md) · [Eight Instagram references](case-001-reference-return.md)

The revised rules pick the scarf for the joined scouting guesses at frames 90–179. The four other beats keep the current shot. This corresponds to the existing R9 Detail video. No new render or preference claim. The [worn sole](https://www.instagram.com/p/DcdUdNnFaFR/) suggests using a detail to explain the next question. A hair clip is visible but irrelevant to the scouting guesses. It is useful in a separate hypothetical question about the accessory.

An editor supplied beat boundaries, source timing, matched source status, subject and object inventory. The evaluator verifies the prepared portrait hash, groups captions inside the supplied intervals and passes text and asset metadata to a deterministic Indonesian pattern matcher. Neither implementation receives the expected answer or frame index. The actual scarf begins exactly where the editor placed the beat. Neither version discovers objects, picks boundaries, verifies a job or understands arbitrary Indonesian. A block requests human review of unsupported wording. A hold adds no crop and gives no warning.

## Measurements

The original key preceded implementation. The same author wrote the later probes after each respective version, with knowledge of its logic. These are diagnostics. The revised results on the first two sets are regression checks after seeing the errors.

| Set and rule | Exact | Wrong insert | Missed insert | Missed review | Extra review | Holds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Designed 20, always hold | 11 | 0 | 5 | 4 | 0 | 20 |
| Designed 20, always scarf | 3 | 17 | 2 | 4 | 0 | 0 |
| Designed 20, original and revised each | 20 | 0 | 0 | 0 | 0 | 11 |
| First 16 probes, original | 6 | 4 | 2 | 3 | 1 | 9 |
| First 16 probes, revised | 16 | 0 | 0 | 0 | 0 | 9 |
| Further 16 probes, revised | 10 | 0 | 2 | 3 | 1 | 10 |
| Further 16 probes, always hold | 6 | 0 | 6 | 4 | 0 | 16 |

Error columns may overlap. The original matcher zoomed in for a question about the founder of scouting. The revision restricts details to a small set of visual questions and role guesses. It missed two valid rephrasings and flagged a scout leadership question unnecessarily. It missed three of four requests for employment verification, including abbreviated wording and duration of tenure. Keep automatic publication and unattended inserts off. A conservative visual decision does not validate the caption.

## Reproduction

The local folder is %TEMP%/adrie-DhNarQlkwc5/cuts-20261225-r10. Open review.html for 52 precomputed cases. The illustrative crop is approximate. Missing or covered evidence is simulated with metadata. The ZIP includes 20 files. Extract beside cuts-20261225-r9 to rerun. Run python -m unittest discover, python evaluate.py, python revision.py, python demo.py and node test-demo.cjs. R9 test.cjs and both hashes passed. The initial hold-only stub failed ten checks. The first key SHA-256 is 05087cfa4140f83553c42b706867139dc72367c26559861d62ddbb615843657e. All 52 mock display states and ZIP integrity passed. No browser playback or audience data.

## Next steps

Separate claim review from crop choice. Use the Angell archive to test the difference between an attributed statement, an appointment date and a verified job. Freeze a new key before any changes and preserve these six failures as regressions. Keep the coach study parked.
