# Angell D · What the narration timeline actually schedules

[Review and scope](case-001-d-automation-review.md) · Research checkout 39baf92a · 2026-12-26

The existing timeline can place a supplied effect on a word. The tested inputs did not recreate D's pause without an injected beat start. The default caption builder breaks the closing thought across pages before word highlighting runs. Keep D. No claim about editorial quality or every possible style.

## Caption trace

At 30 fps the [manual closing line](case-001-r11-5-results.md) is visible throughout [638,690). Both rights words are yellow throughout [659,690). With one supplied main beat, no style or prior captions, zero lead and the archived word alignment, [narrate_document](../../control-plane/src/adrie_control_plane/assembly/narration_timeline.py#L260) emitted the following pages. Frames are relative to voice start, ends exclusive.

| Page | Text | Sample frames and active words |
|---|---|---|
| 619–652 | desa, mulai | 638 desa |
| 652–667 | dari hak | 658 none, 659 and 664 hak, 665 and 666 none |
| 667–690 | siswa. | 667 and 688 siswa, 689 none |

The full line was present on 0/52 target frames. Both words were active together on 0/31. The [page builder](../../control-plane/src/adrie_control_plane/assembly/narration_timeline.py#L771) admits four words only if their span also fits 1.2 seconds. From mulai at 641 to the end boundary of siswa at 689 is 48 frames versus 36 allowed. Even dari through siswa spans 37. Simply increasing word count cannot fix this. The default lead adds 48 frames to absolute positions. Subtracting that offset, or splitting at 450, preserves these results.

An exploratory sensitivity check after the main run split the synthetic narration at each of the 43 word starts through hak. At 659 the page was “dari hak” in 41 cases, “mulai dari hak” in one and “hak siswa.” in one. Only the supplied split at the start of hak kept the pair together. Even there only hak was active at 659. None delivered the full line or simultaneous emphasis. These related splits are controls, not independent stories.

The actual Python builder produced the cues. Python then evaluated the [fallback word predicate](../../packages/remotion-composition/src/AdvancedTimelineComposition.tsx#L601) with clip and cue offsets removed, following the [nested sequence](../../packages/remotion-composition/src/AdvancedTimelineComposition.tsx#L422). No React execution, pixel check, custom slot, prior edited caption or rendered video. A group could be represented differently in a different path.

## Effect placement

The [D reference](case-001-r11-8b-results.md) uses a 302.125 ms reaction at 161. The aligned pause is [158,171). Synthetic metadata for the same duration produces a ten-frame timeline clip with two-frame fades on each side. Intersections count scheduled frames only. They do not measure audible overlap, gain, masking or humor.

| Supplied control | Output interval | Frames shared with speech |
|---|---|---:|
| pembina index | [140,150) | 10 |
| Jawabannya index | [171,181) | 10 |
| Missing index, invalid index 999 or no alignment | [0,10) each | 7 against reference |
| Word control hak | [659,669) | 8 |
| Unvoiced main window after synthetic 90-frame hook | [90,100) | N/A |
| Missing outro window | No clip | N/A |
| Injected main beat starting at 161, no index | [161,171) | 0 |

The first two choices miss D by −21 and +10 frames. With default lead the latter starts at 219, still 171 relative to speech. The 450 split keeps the same relative result. The [anchor function](../../control-plane/src/adrie_control_plane/assembly/narration_timeline.py#L955) falls back to voice start, then window start, then no placement. Missing alignment also removed generated captions. The injected boundary demonstrates transport only. It says nothing about finding the gap, choosing the meme or obtaining a library entry. No real assets or library activity were used.

## Evidence and reproduction

Private D-timeline-check archive. Supplied synthetic main video, voices, IDs, beat structure, cue metadata, word indices and R11.4A words.json converted from inclusive ends. No source recording was split. D's timeline targets were kept separate from generation except the named injected control. No generated story, no provider and no model. Earlier [planner findings](case-001-d-reveal-review.md) stand. No repeat of the silent R2 run.

The empty stub produced three failures and eight errors across 13 tests. The first integration attempt incorrectly used the viewing resolution as the edit canvas. The product requires 1080 × 1920. Corrected the synthetic canvas only, retaining 720 × 1280 source metadata. All 13 checks passed twice. In two clean directories copy the Python files, words.json, protocol.md, targets.json and lock.txt. Use the cached offline R2 WSL interpreter with PYTHONPATH pointing to this research worktree's control-plane/src. Run python -B -m unittest discover -v, python -B probe.py and python -B suffix.py. Use a fresh directory because report.json is exclusive. Both reports, text summaries and supplemental outputs matched byte for byte. Report SHA-256 1031578525229300b77f284e3e93e7dff34d3e8219e042a8b45ffe36ceba1cfb. The tests verify observed behavior, not equivalence to D.

## Next steps

Return to Reviewer. Keep D and Stage 2 open. Test whether a plan can preserve a meaningful phrase and a deliberate pause without supplying target frames. Separate phrase selection from pagination, emphasis duration and pause eligibility. Include a negative control where no effect belongs. Keep first-view independence, August and school location unresolved. Myinstants stays parked. Viewer contact, new sources, media, provider use, imports, product changes, commit, push, PR, merge, deployment and publication each require separate approval.
