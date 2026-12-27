# R5.1 — Choosing between a source timeline and the existing shot

[Roadmap](ROADMAP.md) · [Source matches](case-001-folkative.md) · [R4.6 controls](case-001-r4-6-results.md) · Local base 39baf92a

## Result

The offline script grouped nine cues into seven units by joining comma continuations. It selected the chronological relationship at frames 270–359 and preserved existing coverage elsewhere. Holding means no added insert, not freezing the video. The final education statement stays on the speaker rather than introducing students whose connection to the post is unknown.

The insert pairs a frame from the August 1 video with the December 15 portrait. Both are from the same credited creator. Dates refer to posts. They cannot verify employment or establish when an appointment happened. The diagram is explicitly labeled, uses only safe crops and retains the existing caption track. A partial-height mock-up left a moving torso below the graphic. The final diagram fills the canvas.

## What the prototype decides

- The input is a manually scoped single-story bundle. Post IDs, dates, matched status, subject and shared claim were annotated from the prior study. The reveal boundary, image selection, visual design and wording are supplied. No model or production planner generated them.
- After the reveal, look for an earlier-post reference in Indonesian using the terms for post and already plus a month and year. Reject specific negation and appointment terms. Require two or more seconds, and one unambiguous ordered pair of matched posts sharing a subject and fact. Match the earlier month and year to the sentence. Otherwise keep the shot. The duration is an experimental assumption.
- The selector does not bind an arbitrary sentence to the fact label. Different claims sharing a date can mislead it. It cannot yet reason about analogies, authentic reactions or arbitrary objects. The renderer is specific to Angell. The synthetic library test checks rule portability only.

## Reproducibility

Temporary local directory: `C:/Users/mfr/AppData/Local/Temp/adrie-DhNarQlkwc5/cuts-20261224-r5/`. The player compare.html needs the sibling R4.6 full folder. See decisions.json, insert.png, frame-hashes.json and scripts/select_visual.py. Run the local unittest module test_selection from scripts and check.py against the completed outputs. No media in Git.

| File | SHA-256 prefix | Control |
| --- | --- | --- |
| case-001-r5-B-timeline.mp4 | 51c661b887e6 | R4.6 B full |
| case-001-r5-C-timeline.mp4 | af5fdce974f8 | R4.6 C full |

The empty selector failed both positive examples. Additional tests caught empty dates and accidental joining of the opening name to the next question. All ten tests passed after correction. Pre-encoding checks found exactly 90 changed frames per label, 390 identical frames and no B/C difference outside the opening label. FFprobe, FFmpeg and OpenCV confirmed two single-stream silent 540 × 960, 30 fps, 480-frame outputs and complete decodes. Reviewed the diagram and C transition samples. Tested four paths and three jumps with a mock media element only.

Compare within each opening. For valid first-view tests, hide the player prompt, show one cut only and ask what the viewer knows about August, December and the appointment date. The diagram adds reading load and interrupts the jacket action. Its comprehension benefit is unknown.

## Next steps

- R5.2: test an object relationship beyond dates, such as physical wear and a documented usage quantity. Include missing data, wrong object and a hold control. Test a different claim about the same subject and date before broadening the selector.
- Human 1x playback and first-view understanding remain open. Audience outreach, paid services, new capture, commit, push, PR, merge and deployment require separate operator decisions.
