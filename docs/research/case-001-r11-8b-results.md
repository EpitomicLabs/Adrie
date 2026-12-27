# Case 001 · R11.8B · A skeptical reaction before the answer

The operator approved one private noncommercial comparison and extended the search by up to three Myinstants candidates after the initial source failed screening. This follows the [reaction study](case-001-r11-8-results.md) and [comparison plan](case-001-r11-8b-prompt.md). Venimee remains the editorial reference. No sound is attributed to Venimee.

## Candidate decision

Manual search and selection, with local waveform checks. The source names alone were poor guides to timing. No human audition or recognition test has been recorded. File lengths below come from decoding to 48 kHz mono. The screening used 10 ms RMS windows and visual inspection of numeric results. These measurements cannot certify rights or identify a joke.

| Public entry | Length | Decision |
|---|---:|---|
| [Raise Eyebrow](https://www.myinstants.com/en/instant/raise-eyebrow-92485/) | 4.737 s | Repeated attacks. The early sequence could not be established as a standalone nonmusical cue. The separate ending was still strong after 253 ms. Excluded. |
| [Huh Cat](https://www.myinstants.com/en/instant/huh-cat-21280/) | 7.288 s | Chose the first isolated vocal reaction. The later events are separated by long quiet intervals. No backing track apparent in the selected event from inspection. |
| [Vine Boom](https://www.myinstants.com/en/instant/vine-boom-sound-70972/) | 1.255 s | Sustained impact. A severe cut would remove its decay. |
| [Bonk](https://www.myinstants.com/en/instant/bonk/) | 0.470 s | About 400 ms active. A rebuke could read as mocking Angell. |

Ruling: try a brief questioning interjection at the second challenge. The joke targets the evasions. A new voice might instead be taken for Angell or interrupt the narrator. The change is a manual editorial test, not an automatic selection feature.

## Edit and limitations

A is the clean R11.5C Windows copy. B retains the [R11.7B paper tap](case-001-r11-7b-results.md). C starts from A. No tap remains. Source bounds are 1.330–1.640 s from Huh Cat. Playback speed is 1.25× with pitch raised accordingly. The 310 ms extract becomes 248 ms with 5 ms fade in and 12 ms fade out. Start at f161, sample 257600. The aligned gap is 252800–273600 exclusive of the next word. The cue ends at sample 269504, leaving 85.33 ms before the next word.

The AAC difference extends from sample 257024 through 270911 inclusive, leaving 88 ms after the prior word and 56 ms before the next. The working 80 ms margin holds for the source cue only. Peak absolute difference beyond the trailing margin is 0.000124 or less on a unit scale. No audibility inference. Outside the difference interval the decoded mono samples match A exactly.

Ruling: set the short vocal response to −26 dBFS RMS to sit below the next phrase (−19.27 dBFS over 500 ms). The decoded difference is −26.01 dBFS RMS versus −29.96 for B over each effect's own duration. Perceived level was not matched. Timing is fixed but duration, character and level vary. An operator preference cannot isolate these factors or establish first-view comprehension.

## Verification

Private archive D:/Adrie-Research-Archive/Editorial-Intelligence/R11.8B. Open review/compare.html beside A.mp4, B.mp4 and C.mp4. Source provenance, hashes, scripts, test logs and the selected input are in evidence. The controls match their prior hashes. This private test grants no further license. No site index, library import, paid provider, product change or publication.

Use an empty folder with A.mp4, the selected huh.mp3, build.py and check.py. Run `python -B build.py` and `python -B check.py` using local NumPy, SciPy and WSL FFmpeg. Use `python -B play.py <absolute-path-to-compare.html>` with Edge and Playwright. Do not rerun the network acquisition script to reproduce the build.

The negative control failed on a missing reaction as intended. The candidate passed packet, decode, timing, level and clipping checks. All 690 video packet hashes and timestamps match A, as do timings for all 1080 audio packets. A second build produced identical bytes. C SHA-256 is b087a64d2b0fedf79b4ddd16646e9c158cbcebb848b46e2a8a4d1dbc3f3b54d1.

FFprobe confirmed 720 × 1280, 30 fps and 23 seconds. FFmpeg reported −1.9 dB true peak. Offline Edge completed three full playbacks and three short replays at 1× with zero reported dropped frames. Horizontal fit passed at 1060 and 360 px. Browser output was muted. A second model inspected the scripts and logs and highlighted the codec margin and listening limitations. No independent listening assessment.

### Next steps

Keep Stage 2 open. Listen to A, B and C at the same volume, then replay the short interval. Ask what stood out, whose reaction it felt like and whether the answer still lands naturally. Retain all three until operator review. Keep the Myinstants catalogue parked. Preserve first-view recall, chronology, school location, appointment date, paired checks, probes4, R11.6B and the f290 alternative. Additional sources, sound, renders, narration, crops, viewer contact, R12, providers, imports, product changes, commit, push, PR, merge, deployment and publication each require separate approval.

### R11.8B operator listening feedback

The operator could barely hear the SFX in C. Leave humor, timing and preference undecided. The reaction measured −26.01 dBFS RMS over its 248 ms source window. The preceding question (f140–157) and full following word (f171–200) measured −14.22 and −14.65 dBFS RMS. The earlier comparison against only the first 500 ms of the following word understated this gap. Both C buttons loaded C.mp4 at element volume 1, unmuted and 1× in an isolated Edge test with browser output suppressed. The operator's playback settings are unknown.

### Next steps

Preserve A, B and C. Proposed private C+ changes only reaction gain by +10 dB at f161. In-memory simulation estimates a −8.23 dBFS local peak and unchanged global sample peak. Confirm after encoding and listen again before judging the reaction. Keep other Stage 2 gates unchanged.

## 2026-12-26 | Angell R11.8B C+ gain comparison

The operator reported that the Huh Cat reaction in C was too quiet and authorized a 10 dB increase to this cue only. C+ uses the same source, cut, fades, 1.25× speed, 248 ms duration and f161 onset. The original A, B and C are preserved. No downloads, provider or product changes.

The unchanged control failed the gain test at 0 dB. C+ measured +10.004 dB over C after AAC decoding with the aligned clean A signal subtracted. RMS is −16.00 dBFS over the reaction versus −14.65 over the next word. Local sample peak is −8.23 dBFS and whole-file true peak is −1.9 dBTP. Decoded audio outside samples 257024–270911 matches C exactly. All 690 picture packets match A. No editorial verdict.

Private archive R11.8B-plus/review/compare.html compares C with C+. In fresh scratch, use the scripts from R11.8B-plus/evidence with A.mp4 and C.mp4 from R11.8B/review and huh.mp3 from R11.8B/evidence. Run `python -B build.py`, `python -B check.py` and `python -B play.py <absolute-path-to-compare.html>`. The separate build matched byte for byte. Muted Edge completed both videos and both short replays at normal speed.

### Next steps

Listen to C and C+ at the same device volume. Check whether the reaction reads clearly without pulling attention from the answer. Keep Stage 2 open and preserve all controls. The Myinstants index remains parked. Existing editorial follow-ups and separate operator gates remain unchanged.

## 2026-12-26 | Angell R11.8B D · operator-selected HUH? Cat meme

The operator requested a replacement from [Myinstants item 88154 by mithras6](https://www.myinstants.com/en/instant/huh-cat-meme-88154/). Private comparison only. The downloaded MP3 SHA-256 is f260f5ec4a2f9931556eb05ce61b4c49f0b6bf950a0cb9df5034c421947dfaba. The earlier source was item 21280. Peak normalized cross-correlation against the speed-restored C+ difference was approximately 0.993, suggesting related material. This cannot establish provenance or perceived quality.

D uses the whole 302.125 ms reaction at original speed with the existing 5 ms and 12 ms fades and −16 dBFS RMS target. It starts at f161 over clean A. C+ used a 248 ms sped-up reaction. To retain the selected sound's pitch, this comparison relaxes the earlier exploratory 80 ms guard. The source ends 31.21 ms before the next aligned word. AAC differences from A span indices 257024–273406, leaving about 4 ms before f171. The peak residual after the source ends measures −71.4 dBFS and the last 10 ms before f171 peak at −90.4 dBFS. Word alignment is approximate. Evaluate the transition by ear.

A negative test rejected unchanged C+. All 690 picture packets match A, audio timing is unchanged, and decoded samples outside the tested gap match C+. D measures −16.00 dBFS cue RMS, −1.9 dBTP file peak, 23 s at 30 fps. Repeat output SHA-256 matches 169b0e51dc0bd899487726bc49463f6171b71b8e71d8e3d478c162db60259bcb. Muted offline Edge tested both full playbacks and both short replays. No human listening result yet.

Private archive R11.8B-D/review/compare.html. To repeat in fresh scratch, copy A.mp4 from R11.8B/review, Cplus.mp4 from R11.8B-D/review, and the scripts and huh88154.mp3 from R11.8B-D/evidence. Run `python -B build.py`, `python -B check.py` and `python -B play.py <absolute-path-to-compare.html>`.

### Next steps

Listen to D and C+ at the same volume and judge how the reaction leads into the narrator's answer. Keep Stage 2 open. Preserve earlier controls. The optional catalogue stays parked and all other gates remain unchanged.

### R11.8B operator listening feedback on D

The operator preferred D over C+ because the joke landed better. Keep D as the current Angell reference for humor. Both reactions start at f161 at approximately −16 dBFS RMS. Source, speed, duration and clearance before the next word changed together. This preference cannot isolate the cause or establish a general rule for Adrie.

### Next steps

Keep Stage 2 open. Preserve D and all controls. First-view recall, appointment timing and school location remain untested. Keep the optional Myinstants catalogue parked and existing gates unchanged.
