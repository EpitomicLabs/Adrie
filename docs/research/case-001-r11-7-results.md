# Case 001 · R11.7 · Where could a sound help?

The second challenge in Angell’s own dialogue is a better place to **test** a cue than the underline under SD. The answer is still withheld, and the line has just finished appearing. A quiet pause may already do the job. Keep [R11.5C](case-001-r11-5-results.md) unchanged. This is a desk study without a listening verdict.

## Why the references cannot supply an automatic rule

Before measurement, protocol.md fixed 16 landmarks in the eight local Venimee mixes and 12 in Angell. These are selected visual samples, some within an action. Reference times are zero-based frames at 30 fps. Each pair lists the title first, irrespective of chronology. Flags mark a large spectral change within 100 ms either way. The interval column is a separate search for sound away from detected speech. Visual context comes from manual inspection of sampled frames.

| Reference | Frames | Flags | Example interval in seconds | Mid RMS dBFS | What to check on the original |
|---|---|---|---|---:|---|
| Mundur | 36, 230 | 0, 0 | 7.744–8.512 | −24.91 | Caption clears while the body moves. This interval disappears at the stricter speech cutoff. |
| Punch | 30, 210 | 1, 1 | 46.016–50.464 | −38.81 | Toy stays as the last caption leaves. Close to the level cutoff. |
| Cosplay | 53, 1208 | 1, 1 | 29.216–31.168 | −19.71 | Monochrome reaction insert could bring its own sound. |
| Planet | 55, 590 | 1, 0 | 8.672–11.872 | −26.47 | Child appears to speak while English captions change. Possible missed speech even with identical channels. |
| Shoes | 48, 560 | 1, 0 | 18.240–19.488 | −16.69 | A step count fills the picture. There is substantial energy without a flag at the panel sample. |
| Evac | 51, 647 | 1, 1 | none | — | Money moves during a busy part of the transcript. |
| Meal | 58, 357 | 0, 1 | 31.040–35.840 | −20.66 | Arithmetic reaction sequence and return of the speaker. |
| CEO | 50, 38 | 0, 1 | 56.352–57.408 | −18.70 | Microphone conversation and an English question. Another possible transcription gap. |

The step count and the moving money give different reasons to listen. A number can take over the screen while sound continues underneath. A visible movement during speech can coincide with a sharp change in the voice. Neither observation identifies a separate effect or its editorial purpose.

### Timing control

Measured positive spectral flux on the channel mean at 16 kHz, summing positive magnitude differences across non-DC bins in a 512-sample Hann window every 10 ms. Flag if any value exceeds the clip percentile within the stated radius. Shift the marker by 400 ms in each direction for descriptive controls.

| Percentile and radius | Earlier | At marker | Later |
|---|---:|---:|---:|
| 95, 100 ms | 7/16 | 10/16 | 9/16 |
| 95, 50 ms | 3/16 | 3/16 | 6/16 |
| 95, 150 ms | 9/16 | 12/16 | 11/16 |
| 90, 100 ms | 12/16 | 11/16 | 12/16 |
| 99, 100 ms | 1/16 | 2/16 | 3/16 |

All ten primary hits are within prior transcript segments, which can contain pauses. The direction changes with settings. Samples are paired and dependent. CEO’s two markers are exactly 400 ms apart, so each is also a control for the other.

The narration-only Angell control at frames 82, 158, 243, 265, 272, 298, 373, 397, 450, 472, 554 and 659 yielded 5/12 earlier, **2/12 at the marker** (portrait at 298 and August at 472) and 6/12 later. Treating the two as effects would be wrong. No isolated positive controls were available to estimate recall. Additional probes are excluded from these counts.

### What might remain between words

All nine files matched R11.6 digests, started at zero and ran at 30 fps. Decode in memory with WSL FFmpeg. Feed the mean channel to the cached Silero v6 ONNX model on CPU in 32 ms blocks with 64 samples of context. Keep runs of at least five blocks whose scores are below 0.20 and whose centers fall outside R11.4A transcript spans padded by 100 ms on both sides. Reference transcripts have segment boundaries. Angell has aligned words. Filter the resulting runs by mean-channel RMS above −40 dBFS.

Seven references yielded 15 runs totaling 19.744 seconds. At 0.10 there were 10 totaling 16.672 seconds, at 0.35 there were 24 totaling 24.224 seconds. None of Angell’s four primary runs passed the level cutoff. These are listening candidates. Speech scores are uncalibrated here. Channel half-difference measures stereo difference only. In Shoes it reaches −29.29 dBFS at 2.144–2.368 s and −47.04 at the number panel. Neither separates sources. Angell’s mono signal went through stereo conversion, which can lower per-channel readings by about 3 dB relative to direct mono measurements. Do not compare absolute levels against earlier mono work.

## Editorial choice for Angell

The prior word alignment puts the end of “pembina” at the f158 boundary and the beginning of “Jawabannya” at f171. At f158 the reveal starts with zero lead clearance. **At f161 (5.367 s) “Jujur, demi apa?” is fully visible**, 100 ms after the previous word and 333 ms before the next. A hypothetical 120 ms sound ends 213 ms before the next word. A 240 ms sound leaves only 93 ms. Existing levels in those windows are −62.72 and −59.49 dBFS.

| Start | Risk or opportunity |
|---|---|
| 122 | First challenge. 120 ms just clears the guard. 240 ms overlaps 40 ms of speech. Repeating the same cue could make a pattern too early. |
| 243, 265, 272, 277 | Answer and smile. A 120 ms cue overlaps 120, 120, 100 and 87 ms of aligned speech respectively. Preserve the [existing smile timing](case-001-r11-6-results.md). |
| 373 | Underline. 120 ms overlaps 33 ms of “sekolah” and ends about 13 ms before “SD”. 240 ms overlaps 140 ms including “SD”. |
| 397, 400, 403 | Quiet hold after SD. A punctuation sound may suggest official confirmation. |
| 450 | Space before the August narration. An accent could imply that the appointment happened then. |
| 472, 554, 659 | August and rights highlights overlap the entire short footprint at 472 and 659. Only 47 ms clearance at 554. |

The initial placement screen tried 23 starts. Only 397, 400, 403 and 450 cleared both lengths. Then we added completed reveals 122, 161, 246 and 277. The f161 choice is exploratory. The screen requires at least 80 ms from aligned words and the end of the clip, plus RMS below −45 dBFS. Those are working assumptions. Moving f161 one frame earlier leaves only 67 ms lead. Alignment error could change the result. The screen cannot measure masking, surprise, humor or comprehension.

**Paper proposal only.** If authorized later, compare the original with a single soft, dry, original paper tap lasting up to 120 ms starting at f161. Its job is to underline the second challenge without telling the viewer when to laugh. Hold the picture, voice, level of the voice and all other cues fixed. Ask what the viewer noticed first. Drop the cue if it sounds like a notification, competes with reading, spoils the deadpan pause or adds no discernible value. No imitation of reference audio.

## Verification and limits

Private archive under D:/Adrie-Research-Archive/Editorial-Intelligence/R11.7. Open review.html in place. It seeks within existing local videos, with no copying, autoplay or response collection. Edge offline checked 15 seeks across nine files, first interval playback and stop with browser audio muted, picture toggle and horizontal fit at 360 and 1060 px. Both Angell copies have the same AAC packet hash, 20ab695b4986fdb660d438532be3c2d71406f578a67cd809ac6401f3619c228b. All eight archive references match the measured files.

Private evidence includes protocol, code, checks and measurements. In a fresh sibling of the original Temp study directory with prior R11.4A and R11.6 inputs available, run `python -B -m unittest discover`, `python -B sound.py results.json`, `python -B placement.py space.json`, `python -B extended.py extended.json` and `python -B verify.py`. Requires original local paths, cached model, WSL tools and Edge. Initial test discovery failed on missing implementation. Seven tests passed after implementation. All three JSON outputs matched byte for byte on repeat. No new audio, render, provider, viewer contact or product changes. Automated measurements and manually selected times support inspection only. No listening judgment or audience inference.

### Next steps

Keep Stage 2 open and R11.5C as the preferred control. Review the question at normal speed with and without the picture. Defer R11.6B. If warranted, consider R11.7B with one original 120 ms cue at f161 against the unchanged control. Sound creation and rendering require separate approval. Preserve earlier cuts. Carry forward first-view recall, post order, appointment date, school location, the three paired checks and probes4. Viewer contact, crops, narration, sources, R12, providers, imports, product changes, commit, push, PR, merge, deployment and publication each require separate authorization.
