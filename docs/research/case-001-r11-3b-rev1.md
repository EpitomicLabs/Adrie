# Angell R11.3B rev1 | Removing the archive label

[Original comparison](case-001-r11-3b-results.md) · [Roadmap](ROADMAP.md)

The operator preferred E2, described the cut as less stiff and recalled a Gen Z primary school principal. They also found the upper archive label distracting. This is one operator's reaction after comparison. It does not isolate an effect of the date styling, show chronological recall or establish employment history. Both revisions preserve the account credit, December photo date, framing, speech, source order and caption wording.

Open `D:/Adrie-Research-Archive/Editorial-Intelligence/R11.3B-rev1/review/compare.html`. The labeled player opens at 16.01 seconds. Compare frames using the synchronized seek buttons, or play one clip at a time. The ZIP can be extracted into a new folder for local review. Keep private.

- E2 is an exact copy of the previous E2.
- E2A removes both sizes of the archive label throughout f450–689. Only rows 78–137 changed across those 240 raw frames.
- E2B keeps that removal and highlights only “Agustus” in the existing yellow at f450–553. Compared with E2A, changes were confined to x229–453, y823–887 across 104 raw frames. The remaining archive frames are shared. The first 450 frames in both versions use the original E2 PNGs.
- The month is still spoken and captioned. Neither revision explicitly labels the final scene as archive footage or gives its year there. The accent adds emphasis when the second line is already yellow. Compare f534 as well as f480. Neither the recording date nor a career change follows from these post dates.

## Offline verification

Research 39baf92a. Scratch `%TEMP%/adrie-DhNarQlkwc5/cuts-20261225-r11-3b-rev1`. The original R11.3B package and earlier snapshot are unchanged. The render uses the existing local Remotion workflow, prepared assets, browser and fonts described in the original comparison. Only the manually specified visual treatments changed.

- `rtk node test_rev.cjs` failed on original E2A f450 (exit 1), then passed 690 states per variant. `rtk node test.cjs` checked the pilot timeline.
- `rtk node render.cjs` rendered 240 E2A frames and 104 E2B frames. `rtk python -B pixels.py` checked raw decoded PNG differences. `rtk python -B -u encode.py` checked both 690-frame input sequences and copied the original AAC with WSL FFmpeg. Spatial isolation is a pre-encoding result.
- `rtk python -B -u check.py` decoded all 2,070 frames and verified 720×1280, 30 fps and 23 seconds for all three, identical AAC payload, packet timing and decoded PCM. See verified.json. `rtk python -B pack.py` verified four ZIP entries byte for byte.
- `rtk python -B test_page.py D:/Adrie-Research-Archive/Editorial-Intelligence/R11.3B-rev1/review` checked the actual page in offline headless Edge, three individual playback starts and four synchronized seeks. The browser ran muted. The 16-second comparison screenshot was inspected. These post-change checks exited 0. No human viewing result, production test, new synthesis or external publication.

## Next steps

Keep Stage 2 open. Compare E2A and E2B at 16 and 17.8 seconds, then watch a full cut at normal speed. Check whether the post order is clear without the year. The recording and appointment dates remain unknown. Keep the blazer interpretation, final hand movement and probes4 open. Audience contact, more renders, new audio, providers, collection, R12, imports, product work, commit, push, PR, merge, deployment and publication each require separate approval.
