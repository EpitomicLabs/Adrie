# R11.9 · Review of Angell D and proposed August comparison

Initial review before rendering. See the completed comparison below. [D](case-001-r11-8b-results.md) remains the operator's humor reference. No new render or human comprehension result in this review.

## Evidence and priority

Verified the D hash against R11.8B. Inspected 16 samples from the actual viewing copy at 40, 161, 273, 396, 449, 450, 472, 499, 500, 549, 554, 594, 595, 637, 659 and 689. Measured mono levels on D at 48 kHz with 1600 samples per frame and compared prior word alignment and caption source. This is a sampled inspection, not real-time listening. The eight Venimee comparisons below reuse the [motion](case-001-r11-6-results.md), [type](case-001-r11-5-results.md) and [sound](case-001-r11-7-results.md) observations.

- **Opening through f297.** The exchange accumulates, with the reaction at 161 and a smile before the last word. Preserve the preferred D timing. Mundur leaves room for a physical joke after text, Punch changes framing around the same toy, and Cosplay keeps a header while examples change. Here the source text and face already give the joke continuity.
- **Portrait, f298–449.** The slow enlargement continues after the underline. At f397–449 the measured RMS is −88.75 dBFS. The prior operator preferred the uninterrupted portrait. A nearly silent stretch alone does not justify a cut or sound. Shoes leaves a number panel available for reading and Meal varies movement by object. Keep the hold.
- **Priority, f450–553.** At f449 the role stands alone under a formal portrait. At f450 the date changes from a December source credit to an August reference in the caption, with the name and no verb. D accents the month at 472. The qualifier first appears at 500. That is 50 frames (1.667 s) of incomplete text, including 28 frames (0.933 s) with the month highlighted. The aligned voice reaches the verb at 511. A viewer could supply the previous role as the missing information and infer a start date. No appointment date is established. This is a risk hypothesis. The existing credit and face provide some continuity. Planet maintains a readable comment over a background change. Evac shows how direction can imply a relationship. CEO shows the cost of obscuring type. Keep the full relationship legible while the hands move, without adding a badge or changing framing.
- **Question and ending, f554–689.** The question leaves at 595 as the village phrase arrives. Two prior model readers weakly inferred a village location on an earlier cut. This remains a separate issue. The closing line already gives full context before highlighting student rights at 659. Keep that structure and the current ending. No additional SFX proposed.

## One comparison

Provisional E changes only the lower caption at f450–499. Make the existing qualifier visible in cream at 450. Preserve the first line and its month accent at 472. At 500 restore D exactly, including the gold qualifier and its existing motion. Check vertical continuity against the first gold frame. The inherited template starts that line 9 design pixels below its resting position and then eases upward. Avoid a downward jump when the color changes. Preserve the original wording, portrait hold, footage, source credits, narration and Huh Cat.

The viewer may read ahead, lose the moment of emphasis or ignore the lower line during the movement. The date remains ambiguous in speech. Prefer D on a tie. Before any leading question, ask for the story in the viewer's own words. Then ask what the month tells them and what remains unknown. A repeated viewer's preference cannot establish first-view comprehension.

## Executor handoff

Use only after explicit assignment and render approval.

```text
Mode: IMPLEMENT_PLAN
Work in C:/Users/mfr/Documents/MyTools/ADRIE-RESEARCH on research/editorial-intelligence. Read ../Adrie-handoff-20261225.txt completely, AGENTS.md, the relevant Superpowers skills, .superpowers/sdd/editorial-intelligence/progress.md, docs/research/ROADMAP.md and case-001-r11-5-results.md, case-001-r11-8b-results.md and this R11.9 review under docs/research.
Check git status --short, branch and HEAD against 39baf92a. Preserve the uncommitted work. Check D against its recorded SHA-256 and confirm the matching R11.5C master picture source. Stop on drift that affects the comparison.
Implement only proposed E in private fresh scratch with existing offline tools and test-first verification. Keep D unchanged and use its audio packet stream. Save a private D/E comparison and evidence outside Git. Reuse the existing R11.5B/C frame checks and R11.8B playback checks. Run python -B -m unittest discover in the task scratch with actual tests, ffprobe stream checks, ffmpeg full decode and frame hashes, and git diff --check. Verify all 690 frames, 23 seconds at 30 fps, exact master equality outside 450–499, no color or motion changes beyond the qualifier, no jump at 500, and matching audio packet hashes and timestamps. Verify both viewing copies and short replays offline. Report any delivery compression differences. Stop on failed checks.
No additional edits, sound, sources, downloads, viewer contact, provider, imports, index work, product changes, master worktree writes, commit, push, PR, merge, deploy or publication. Update only research records, roadmap, checkpoint and changelog in English. Report in Indonesian with links, decisions, measurements, limits and Next steps. Return to Reviewer for operator viewing. Keep Stage 2 open.
```

## R11.9 · E rendered for private comparison

The operator authorized E. The archived D hash matches the R11.8B record. D's decoded video matches all 690 R11.5C Windows frame records. The clean picture master matches the R11.5C master hash and frame records. All E audio comes from D including the preferred reaction.

The lower line appears in cream at f450 and holds the original f500 starting position, nine design pixels below its eventual rest. The month changes at f472. The lower line turns gold at f500 and eases upward as before. This brings the qualifier forward 50 frames without changing wording or sound. A full sentence could compete with the hands or lead the narration. No comprehension or audience claim.

### Verification

- The initial two tests failed against the missing early line and missing render. The earlier 240 archive plan checks and both new tests passed. On all 50 raw frames only the lower line region changes (x46–675, y894–956). All 7,869 solid cream pixels match the first gold glyph mask. Caption samples checked at 450, 471, 472, 499, 500, 501 and 507.
- Full decode, stream timing, AAC packet hashes, decoded PCM hashes and frame records checked. 720 × 1280, 30 fps, 690 frames and 23 seconds. The lossless E master changes only f450–499 against the original picture master. Audio is identical to D in both E files.
- To retain the original viewing copy elsewhere, re-encode just the 60-frame group starting at 450. D and E viewing frames differ at 450–509. For 500–509 the mean absolute RGB difference ranges from 0.72 to 0.76 on a 255 scale, with local differences up to 65. No claim of perceptual identity. Frame 510 onward matches D exactly. The measured caption mask center shifts 0.235 px vertically at the color switch. A separate model reviewed the scripts and verification log.
- Offline muted Edge played both full files and both 12.5–19.5 s excerpts at 1× with no reported drops. Checked horizontal fit at 1060 and 360 px. Playback evidence is in play.log. Viewing E SHA-256 is 7f496a94be065c8bd70a1d9438bc17ddc616da23cde03ac37be765638eb0f83e.

Private archive under R11.9/review and R11.9/evidence. No provider, new media source, new sound or product change. In empty scratch copy the evidence scripts, public inputs and prior R115C MD5 records. Supply R115C-master.mp4 from R11.5C/evidence and D.mp4 from review. Keep the original archive roots for tests. Use the same local renderer modules and offline browser as R11.5B. Run node test.cjs, node render.cjs, python -B -m unittest discover, wsl -e bash encode.sh, python -B verify.py, python -B boundary.py and python -B play.py with the archived comparison page path. Keep generated files separate from inputs.

### Next steps

Keep D as the reference pending operator viewing. Ask for recall before asking what August means. Compare readability and pacing at normal speed. Favor D on a tie. Keep Stage 2 open with first-view recall, appointment timing, post order, school location, paired checks and probes4 unresolved. Keep the Myinstants catalogue parked. Further renders, crops, sound, narration, sources, R12, providers, imports, viewer contact, product changes, commit, push, PR, merge, deployment and publication require separate approval.

### R11.9 operator feedback on D and E

The operator preferred D over E. Retain D as the Angell reference with the second line appearing at f500. Preserve E for comparison. No reason was given. This preference alone does not establish readability, pacing, or how first-time viewers interpret August.

### Next steps

Continue Stage 2 with D. For a future authorized first-view test, collect unprompted recall before asking what the date refers to and where the school is located. The Myinstants catalogue remains parked. All other gates remain unchanged.
