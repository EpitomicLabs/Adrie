# Angell · R11.7B · One tap at the second challenge

The operator authorized the offline cue and comparison render in the [R11.7 proposal](case-001-r11-7-results.md). No additional materials or provider. The editorial question is whether a single tap helps the second challenge land while the answer is still withheld. No listening outcome yet.

## Construction

- A is the existing R11.5C Windows viewing copy, unchanged. B uses the same video stream and timestamps. The original master stays untouched.
- Manual choices include the placement at f161 (5.366667 s, sample 257600 at 48 kHz), character and level. Ruling: use 84 ms of deterministic filtered noise with a fast attack and dry decay to suggest paper. This gives the sound time to die away. It may be too subtle or sound synthetic. No sample from the references, music, voice processing or gain change.
- The local script adds one 4032-sample event, encodes a temporary mono AAC candidate and replaces seven AAC packets in an isolated copy of the original audio track. Only the final local track goes into B. This method checks the exact single-chunk layout of this file and is specific to this experiment. No production integration.
- Ruling: retain the Windows picture bitstream for direct comparison and compatibility. AAC spreads small differences beyond the source cue. The 120 ms cap applies to the synthesized sound. The entire decoded difference spans samples 256000–264191 inclusive (5.333333–5.504000 s, 170.67 ms). Peak absolute difference before the intended onset is 0.00410 and after the tap 0.000151 on a unit scale. This leaves 66.7 ms after the preceding aligned word and 196 ms before the next. The exploratory 80 ms guard holds for the intended cue and fails on the leading side for any nonzero codec difference. No claim that this is inaudible. Decoded samples outside that interval match exactly.

## Evidence

Private archive D:/Adrie-Research-Archive/Editorial-Intelligence/R11.7B. Open review/compare.html beside A.mp4 and B.mp4. The first pair of buttons plays the full 23 seconds. The second plays 3.90–6.90 seconds. The label mapping is fixed and visible on request. This is an informed comparison with possible order effects.

In an empty directory copy review/A.mp4 and evidence/*.py. Use Windows Python with NumPy, SciPy, WSL FFmpeg and FFprobe, Playwright and Edge. Run `python -B build.py` then `python -B check.py`. Use `python -B play.py <absolute-path-to-compare.html>` for the archived comparison. The build expects fresh filenames. Scratch lives under %TEMP%/adrie-DhNarQlkwc5/cuts-20261226-r11-7b.

- The negative test on the unchanged control failed for a missing cue. The candidate passed, including equal hashes and timing of all 690 video packets, unchanged timing of 1080 audio packets, 23 s duration and full decode. The measured difference during the tap is −29.96 dBFS RMS compared with −19.27 for the selected next 500 ms of speech. Correlation with the source cue is 0.99959. These measurements do not establish perceived volume or humor.
- An independent build directory produced identical bytes. A SHA-256 is 9751b35b66a23fa274c44e3e05f63760fa73dee133783c13a5bc48cf3aa2a37a. B SHA-256 is 55be6232bff9965fd8e295d62185ead97ae9373fbb631d39f8d77bde2d868912.
- Offline Edge at 1× completed both files with zero reported dropped frames and both short replays stopped near 6.90 s. The 1060 px and 360 px layout checks passed. Browser output was muted. A separate model reviewed scripts and logs, flagged the timing caveat above and found no blocker for comparison. No human listening test or first-view test was conducted.

### Next steps

Stage 2 stays open. Keep R11.5C as control pending operator listening. Play A and B at the same volume and normal speed, then compare the short interval. Ask what stood out first and whether the pause feels natural. Prefer A on a tie or if B distracts from reading, resembles a notification or spoils the joke. Keep R11.6B deferred. Carry forward first-view recall, chronology, appointment date, school location, three paired checks and probes4. Further sound, renders, narration, crops, viewer contact, new sources, R12, providers, imports, product changes, commit, push, PR, merge, deployment and publication each require separate approval.
