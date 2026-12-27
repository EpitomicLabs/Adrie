# Angell R11.4B | V1 against E2B

[Plan](case-001-r11-4b-render-plan.md) · [Previous results](case-001-r11-4a-results.md) · [Roadmap](ROADMAP.md)

## 2026-12-26 | Angell R11.4B V1

The operator authorized one photo 1 crop and one offline render. V1 reveals the six lines and the smile in frames 0–297. E2B remains the control. Five isolated tests passed. Both 23-second files decoded fully. All 392 subsequent frames match exactly, as do AAC, PCM and audio packet timing. Offline Edge reached the end at 1× with output muted. See the later operator feedback below. See docs/research/case-001-r11-4b-results.md.

### Next steps

Keep Stage 2 open. Watch V1 once with sound, then compare E2B. Check authorship of the guesses, reading time, empty space and the payoff. Keep location and appointment date unknown. V2, V3, further crops, viewer contact, narration, sound, new assets, R12, providers, imports, product changes, commit, push, PR, merge, deployment and publication each need separate approval. Carry forward the three paired tests, August interpretation, motion and stillness, post order and probes4.

## Creative decision and limits

The manual edit uses photo 1 only until the formal portrait. A fixed 862 × 1336 crop (x 150 up to but excluding 1012, y 0 up to but excluding 1336) opens in steps over the original dark background. The date and credit remain at the top. The previous study image was not used as the render source. The last line begins at 243, is fully visible at 246 and remains through 297. The smile opens at 265–277. There are 52 fully visible frames for the last line, including the motion. The portrait resumes at E2B frame 298, four frames into its original shot.

The 360 px preview fits the last quote with little margin. Early frames leave much of the lower screen empty. Reading at speed is untested. The voice says Pramuka where her text says melati and paraphrases her last line. The comparison changes the face, captions, car shot, scale and reveal together. No automated authoring or evidence of better storytelling. No V2 or V3.

For a separately authorized first-view test, collect unaided recall first. Ask who supplied the guesses, what she wants to change, what is known about the school location and when she took the role. Ask what supported each inference. Separate guesses from stated facts. Both R11.3A model readers weakly inferred a village. The ending describes an issue. A secondary caption mentions Tangerang without independent verification. Neither a school location nor an appointment date is established by this video. The blazer is already on. M1e's description was inaccurate. No frozen data changed.

## Reproduction and evidence

- Scratch under %TEMP%/adrie-DhNarQlkwc5/cuts-20261226-r11-4b with the original sibling folders. Private copy under D:/Adrie-Research-Archive/Editorial-Intelligence/R11.4B, including review/compare.html, evidence and Comparison.png.
- Run python -B -m unittest discover in scratch. Initial import failed before implementation. A first pixel test counted the intended attribution as leakage. It now checks the clear strip and attribution separately. The V1 guard checks case-insensitive text and crop geometry. The earlier general checker remains frozen.
- python -B opening.py produced checks.png and phone.png before encoding. Inspect frames 18, 36, 100, 123, 140, 200, 250, 290, 297 and the original 298. In a fresh directory only, python -B encode.py streams 298 manually specified frames into FFmpeg and appends decoded E2B from 298. Lossless H.264 High 4:4:4 Predictive with yuv420p preserves the tail. Hardware support on phones is untested.
- python -B verify.py checked decoded frame hashes and timestamps, duration, audio and baseline. V1 SHA-256 cc3fbe54e9e8081e4fcfc79f1305453ba70d47bd85bb3fd2397086372f3f1b66. E2B SHA-256 83995106007c4349c0308fee668744106c6f0c4ff6e8dd270a65062cb27d97f0.
- python -B play.py review checks offline Edge. Two 1× runs reached 23 s with 2 and 1 dropped display frames respectively. Six paired seeks and a 360 px layout check passed. The second screenshot waits for the player's spinner to clear. No listening test, audience study or product suite. No product files changed.

### V1 playback follow-up

The operator could not open V1. Windows WPF MediaPlayer started both originals locally, so the exact cause remains unknown. Added review/V1-Windows.mp4 and review/compare-windows.html alongside the originals. The viewing copy uses H.264 High 3.1, 720 × 1280, 690 frames, 23 seconds. Full FFmpeg decode passed and Windows playback started with muted output. AAC payload matches both originals. Recompression changes pixels, so keep the original for exact frame checks. Operator feedback followed this check. No change to the next steps or gates.

### V1 operator feedback | 2026-12-26

The operator found V1 more engaging than E2B, comfortable to read and naturally humorous. The joke came through without a big laugh. This is one informed viewer's preference for the opening as a whole. The contribution of each change, who viewers think supplied the guesses, reactions to empty space and first-view comprehension remain unknown. The edit was manually designed. There is no evidence of automated editorial improvement.

### Next steps

Keep the V1 opening for the next comparison and preserve E2B as the original control. There is no reason from this feedback to intensify the joke. If separately authorized, compare V2 against V1 by replacing only frames 397–449 with the portrait and role. Check whether the transition suggests an August appointment and whether the shift to education feels natural. Ask for free recall before probing dates and school location in any separately authorized first-view study. Stage 2 stays open. All other gates remain unchanged.

## 2026-12-26 | Angell R11.4B V2

The operator authorized V2 only. The manual edit extends the formal portrait's slow push and keeps the printed role and underline through frame 449. The spoken caption ends on 396. No new crop, audio or source. This removes the filter joke but also increases time on the job title. Either treatment could invite a false start-date inference. No viewer result yet.

In %TEMP%/adrie-DhNarQlkwc5/cuts-20261226-r11-4b-v2, node test.cjs first failed on the joke, then on the August highlight, then passed all 690 plan positions. This tests the insert against the prior template. The actual control outside the insert is V1. After previewing endpoints, node render.cjs rendered only 53 frames. Python deliver.py decoded all four files. Only frames 397–449 differ in the lossless comparison, with 637 exact matches. AAC, decoded PCM and timing match across all four. The two Windows viewing copies use lossy H.264 High 3.1. Windows playback started in the changed interval. Python play.py against the archived review folder passed six paired seeks and the 360 px layout check. Offline Edge played V2 at 1× with muted output, 690 frames and zero drops. No listening test or product changes.

Private files under D:/Adrie-Research-Archive/Editorial-Intelligence/R11.4B-V2 include review/compare.html, review/V2-Windows.mp4, review/V1-Windows.mp4 and evidence/verified.json. V1 remains intact.

### Next steps

Keep Stage 2 open. Watch V2 once with sound and compare V1 at 13.23–15 seconds. Check pacing and whether the sequence suggests a start date. Preserve uncertainty about school location. V3 remains a separate proposed ending test. Viewer contact, other renders, new crops, audio, providers, R12, sources, imports, product work, commit, push, PR, merge, deployment and publication each require separate approval.

### V2 operator feedback | 2026-12-26

The operator preferred V2 over V1 at this stage. The longer portrait felt more engaging and natural and did not drag. The filter joke might still add personality with different placement or a sound cue. Both possibilities are untested. This preference does not establish what first-time viewers infer about the appointment date or school location.

### Next steps

Use V2 as the current creative reference. For an ending test, propose a separate V2-based variant that keeps frames 0–449 and audio intact and starts the August footage 12 frames earlier. The original V3 plan uses V1. Comparing that cut directly with V2 would also change the joke. Check the whole eight-second gesture alignment as well as the last frame. Defer placement and sound tests and vary them separately. Stage 2 remains open. No new render, audio or viewer contact authorized. All existing gates remain in force.

## 2026-12-26 | Angell R11.4B V3 based on V2

The operator explicitly chose V2 as the control for this ending experiment, superseding the original V1 pairing. The manually specified change starts the August source at 48 instead of 60 and ends at 287 instead of 299. The cut remains at frame 450. Gestures occur 0.4 s later against the unchanged sound and captions. No frame was frozen.

In paired stills the hands stay low at the end of V3. She blinks around 683 and reopens her eyes before 689. Her head and shoulders still move. The collar gesture extends into the question at 554, and her hands are more visible at the start of the rights caption at 638. This affects all eight seconds. A preference cannot be attributed solely to the final pose. No human verdict yet.

Scratch is %TEMP%/adrie-DhNarQlkwc5/cuts-20261226-r11-4b-v3. In the private R11.4B-V3 archive use review/compare.html, review/V3-Windows.mp4 and evidence/Gestures.png. The control master stays in R11.4B-V2/evidence. The 240 prepared frames came from R9. No new crop, recording, provider, product code or product tests.

- node test.cjs failed first against the old mapping, then passed 240 source, caption, credit and emphasis checks. node render.cjs rendered just the last 240 frames. Python inspect_frames.py verified 240 source copies and borders, plus 228 shifted interior regions against the original raw sequence.
- Python deliver.py decoded four 23 s files at 720 × 1280 and 30 fps. The lossless masters differ only on frames 450–689. Both Windows copies are lossy H.264 High. AAC, PCM and audio packet timing match all four. See evidence/verified.json.
- Python play.py with the archived review folder tested six paired seeks and the 360 px layout. Muted Edge reached 23 s at 1× with one skipped display frame out of 690. Windows WPF playback reached 22.96 s. No listening test. Technical checks do not establish editorial quality.

### Next steps

Keep Stage 2 open. Watch V3 with sound before comparing V2. Judge the question, the rights line and whether the ending feels complete. V2 remains the reference pending operator feedback. Keep school location, appointment date, first-view recall, joke placement, sound, paired tests and probes4 open. Further renders, crops, sound, narration, viewer contact, sources, providers, R12, imports, product work, commit, push, PR, merge, deployment and publication each require separate approval.

### V3 operator feedback | 2026-12-26

The operator preferred V3, found the ending more complete and described the whole edit as natural and flowing. V3 is now the creative reference for Angell. The 12-frame shift affected all eight seconds of the August footage, so this comparison cannot isolate the final pose. The edit was manually designed. This preference does not establish first-view comprehension or automated editorial judgment.

### Next steps

Keep Stage 2 open. Preserve V3 as the control. The proposed next study compares the existing Venimee references with V3 to identify where motion, typography or sound directs attention and where restraint helps. Keep school location, appointment date and first-view recall open. Further renders, sound, viewer contact and all other existing gates still require separate authorization.
