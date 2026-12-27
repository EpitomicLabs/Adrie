# Angell R11.3B | Archive date and face framing

[Render plan](case-001-r11-3b-render-plan.md) · [Perception](case-001-r11-3a-perception.md) · [Narrated pilot](angell-narration-search-library.md)

The [research roadmap](ROADMAP.md) stays at Stage 2. The operator authorized two local renders with the existing sound. Pilot.mp4 is a byte copy of Angell-Narasi.mp4. No E3, new speech, sound effects, music or external services.

## Review package

Private local folder `D:/Adrie-Research-Archive/Editorial-Intelligence/R11.3B/review/`. Open compare.html with all three MP4s beside it or extract Angell-R11.3B.zip first. The page shuffles neutral labels on load. Watch one cut through, then use From 13 s to compare the transition. Reveal versions shows the key. Labels are only a convenience for the operator. The page does not collect responses or constitute a blinded study.

| Version | Intended contrast | Actual raw differences at 720×1280 |
| --- | --- | --- |
| Pilot | Existing edit | No change |
| E2 | Emphasize the August archive date with size 15 → 34 and top 68 → 62 on the original 540×960 canvas | f450–553 inclusive, 104 frames, rows 78–137 |
| E1 | Fixed 288×402 face crop at (150,30) of the 576×804 prepared archive, then return wide at f559 | f450–558 inclusive, 109 frames, rows 128–1131 |

E2 leaves the full action visible. At f450 the larger date fits under the author credit and clears the face. The date shrinks at f554. It competes with the spoken and captioned August reference. Ask whether the month is understood as the date of the post. Neither a recording date nor the start of employment is established.

I inspected E1 full-size PNGs at 450, 458, 476, 496, 527, 550, 558 and 559. The face remains recognizable, so the crop is usable as a diagnostic. The enlargement softens the eyes and hair. At f476 hands still enter at the sides. By f550 the face approaches the right edge. The return wide at f559 is pronounced, five frames after the question caption changes. E1 tests framing and changes the apparent intensity of motion. It cannot isolate a complete absence of hands. The blazer is already on. No claim about audience inference follows from this inspection.

## Verification

Research 39baf92a. Fresh scratch folder `%TEMP%/adrie-DhNarQlkwc5/cuts-20261225-r11-3b/`. Existing pilot PNGs and prepared public files only. Remotion loaded via NODE_PATH from the read-only CLIPPER renderer installation and HYPERFRAMES_BROWSER_PATH pointed to the existing local Chromium headless shell 1255. Rendering used the local pilot workflow. Set both paths before reproducing in a fresh sibling with the same pilot-relative layout.

- `rtk node test.cjs` passed 690 states. `rtk node test_variants.cjs` failed on unchanged E2 f450 (exit 1), then passed both 690-frame plans including caption and asset identity (exit 0).
- `rtk node render.cjs` rendered 110 PNGs per variant at f450–559, including unchanged controls. `rtk python -B pixels.py` checked original MP4, plans, public assets and all 220 rendered frames. Each intended frame changed and no pixels changed outside its band. Both commands exited 0.
- `rtk python -B -u encode.py` checked 690 selected PNGs per variant against the source for that frame. Outside the windows the source is the original pilot PNG. WSL FFmpeg encoded H.264 using the pilot picture settings and copied the AAC stream. Exit 0. Lossy encoding can affect pixels outside the intended areas. Spatial isolation is established before encoding.
- `rtk python -B -u check.py` exited 0. FFprobe and error-fatal paced FFmpeg decode in shuffled order E2, E1, pilot verified 2,070 frames, 720×1280 at 30 fps, 23.000 s each, starting at zero. AAC payload, packet timing and decoded PCM hashes matched all three. See verified.json. Paced decoding to a null sink and still inspection do not establish continuous synchronized human viewing, preference or comprehension.
- `rtk node test_player.cjs` passed 30 simulated switches and 10 shuffles. No actual browser playback result. `rtk python -B pack.py` verified the four ZIP entries byte for byte. Both exited 0. ZIP SHA-256 a2f1d774b962158cdf9ca3f26fb1a47818608a69fdefe0f50ea00a58835a82f7.
- No product checks or production changes. The composition, framing and editorial choices remain manual. Tests verify the plan and media only.

## Next steps

Keep Stage 2 open. Review one cut at 1× with sound before comparing. For any separately approved first-view study, ask for the sequence unaided, then which post was earlier and what Angell wanted to change. Record invented appointment dates or promotions separately from preference. Keep the meaning of the blazer, perceived stillness, the final hand movement and probes4 open. Viewer contact, additional renders, new audio, providers, collection, R12, imports, product work, commit, push, PR, merge, deployment and publication remain separate decisions.
