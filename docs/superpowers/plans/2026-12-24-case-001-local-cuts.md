# Case 001 local comparison implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Produce three reviewable local 16-second silent rough cuts of the same sourced story and identify exactly what changed.

**Architecture:** Use the existing Adrie planner without a model in an isolated in-memory run. Keep a separate hand-authored visual comparison to isolate reveal timing. Keep temporary automation and renders outside the repository.

**Tech Stack:** Existing Python environment, Adrie planner, local FFmpeg and ffprobe.

## Inputs and claims

Read [the roadmap](../../research/ROADMAP.md), [case evidence](../../research/case-001-folkative.md) and local checkpoint. Base is f150bf05 plus research documentation. Work only in ADRIE-RESEARCH. Inspect drift first.

The case directory is `C:/Users/mfr/AppData/Local/Temp/adrie-DhNarQlkwc5`. Use only its matched video `7669060856952540423.mp4` and December portrait `photo-0.jpg` for this offline review. The JPEG was resized to 300 × 300 from 1170 × 1450, so restore the display aspect ratio and use a modest inset. Inspect the existing text and crop to a portrait without the answer. If impossible, use a neutral typographic question card consistently. Avoid the ID screenshot, institutional logos, third-party illustrations and new downloads. Strip all audio and metadata. Credit @angellsimanullang with the correct month and year when each source appears. Keep the August statement distinct from December. No claim of appointment date, verification, promotion, age or reaction to virality.

## Task 1 — Capture an honest local baseline

- [ ] Inspect `control-plane/src/adrie_control_plane/assembly/planner_service.py` and `control-plane/tests/assembly/test_planner_service.py`. Reuse the in-memory test pattern with fresh state and model=None. Run the focused checks below before proceeding.
- [ ] In a fresh local output directory under the case directory write a timing sheet and an offline runner. Use synthetic word timings for caption windows and no fabricated speech transcript. The planner must receive only actual supported candidates. Record unsupported assets. Never supply fake model choices.
- [ ] Save the actual plan, including empty picks. Check that no model is recorded. A is the planner's offline fallback with common captions. Log any host fallback explicitly. If A cannot run, label a main-shot control A-proxy and record the failure. Do not compare it as a model result.

## Task 2 — Compare two paper edits

- [ ] Produce identical 540 × 960, 30 fps, 480-frame timelines using the same Indonesian copy below and common typography. All ranges are half-open. Produce MP4 files A, B and C in the fresh output directory. Do not overwrite previous runs.
- [ ] For A apply the actual baseline selections and the shared caption track. For B and C use the December portrait for frames 0–89, dated August jacket insert for 90–179, portrait for 180–269 and dated August statement for 270–479. Mask embedded spoilers in the early insert or replace it in both with the same portrait hold. No reconstruction of identity documents.
- [ ] B shows the answer in a separate attributed label from frame 0 to 89. C withholds that label. Both reveal the same answer at frame 180. Only frames 0–89 may differ in the uncompressed B/C composition. Compare before lossy encoding or use lossless intermediates. Label B the answer-first control, C the delayed-reveal hypothesis. C is not a proven improvement.

| Frames | Caption meaning to express naturally in Indonesian |
| --- | --- |
| 0–89 | Ask what role Angell holds at school. |
| 90–179 | Ask whether she leads a scout patrol or is a scout adviser. |
| 180–269 | Attribute the principal role to Angell's own post. |
| 270–479 | Date her earlier concern about students in villages to August 2026. |

## Task 3 — Check playback and report

- [ ] Verify every file with `ffprobe -v error -count_frames -show_streams -show_format -of json FILE`. Require 480 frames, 30 fps, 9:16, 16 seconds, no audio. Decode every frame with `ffmpeg -v error -i FILE -f null -`. Inspect frames 0, 89, 90, 179, 180, 269, 270 and 479 and review full playback for readability, premature disclosure, distortion and misleading chronology. Record unavailable checks.
- [ ] In WSL from the worktree run `cd control-plane && PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 ~/.cache/uv/archive-v0/3IQACh5OSWrTwdWh/bin/python -m pytest -q -p no:cacheprovider tests/assembly/test_planner_service.py tests/domain/test_planner_assign.py`. Use an equivalent installed environment if necessary. Run `git diff --check` and `git status --short`.
- [ ] Record the output paths, exact planner result, exceptions and observations in `docs/research/case-001-local-results.md`, the local checkpoint and CHANGELOG.md. Stop for reviewer inspection. No product edits, outreach, upload, paid generation, service access, push, PR or deployment. Human comprehension and sound remain untested.
