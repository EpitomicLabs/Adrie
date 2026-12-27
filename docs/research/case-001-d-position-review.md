# Angell D · Position and expression review

[Open edit](case-001-d-open-edit-results.md) · [Existing reveal](case-001-r11-6-results.md) · [Opening crop](case-001-r11-4b-results.md)

## Decision

Keep D. The two answers currently appear at different heights. Moving the title alone to the previous answer position would cover the lower portion of the circular portrait. The proposed match would require a composition decision. There is no evidence that keeping the same vertical coordinate is worth changing the portrait.

## What was checked

The private R11.4B evidence opening.py takes the first 590 image rows before the answer and 641 when it is fully exposed. On the 720 × 1280 output the newly exposed band is [590,641), centered near y=616. This is the mask band rather than a measured glyph center. The R11.4B-V2 evidence main.jsx uses a 540 × 960 design scaled by 4/3. Its title box center is (630 + 82/2) × 4/3 = 894.7. The difference is roughly 279 pixels or 22% of the frame. The rotated box extends about 65 pixels above and below its center. The circular portrait spans approximately y=200–720 even before scale growth. Centering the title at 616 would put its entire central height inside the portrait's vertical span. This does not prove that the eyes or mouth would be occluded.

Read-only decoding of D at 264, 297, 341 and 377 checked the picture dimensions and bright-pixel distribution across x=100–619. At 264 the new text band has bright pixels around 600–639, with dark space below. At 341 and 377 the broad bright panel occupies roughly 840–959. The narrower “Di foto berikutnya…” caption above it already uses space near 760–799. These are spot checks, not gaze data. The open plan has no numerical title coordinates.

| Candidate | What stays | What changes |
|---|---|---|
| Keep D | Portrait, label and answer are intact | The viewer relocates the title. The spoken next-photo cue already motivates a change. |
| Move the title up to 616 | Answer and title share height | Part of the portrait is covered. Reframing would add a second change. |
| Replace the transitional caption with the title after the phrase | More portrait remains visible | The caption disappears earlier, the title moves less and the positions still differ. |

Planet preserves the same comment while the background changes. Angell moves from personal wording to additional printed evidence. Continuity here may come from repeated words even at different heights. The [CEO example](case-001-r11-5-results.md) also warrants checking for collisions rather than assuming an overlap helps.

## More discriminating question

The D mask grows downward from the top. Simply opening it early would disclose the written answer before the voice. An independent lower window could show the lower face while keeping the intervening answer hidden. This is a feasibility hypothesis. The new plan also replaces upper rows and changes the shot at 161. Recreating the full plan would confound timing with composition. Use D's existing challenge and Huh Cat, portrait hold and ending. Separate the first motion at 265 from the first full smile at 272. Earlier onset also increases exposure unless a different duration control is introduced.

## Executor prompt

Only after direct assignment.

```text
Mode: IMPLEMENT_PLAN
Use C:/Users/mfr/Documents/MyTools/ADRIE-RESEARCH, research/editorial-intelligence, HEAD 39baf92a. Read ../Adrie-handoff-20261225.txt fully first, AGENTS.md, applicable Superpowers, Ponytail and Karpathy guidance, .superpowers/sdd/editorial-intelligence/progress.md and its linked plan, docs/research/ROADMAP.md, case-001-d-position-review.md and linked research notes. Verify both worktrees read-only, D, D-open-edit locks and R11.4B approved opening evidence. Preserve all earlier files. Stop conflicting writes on drift.
Use new private D-smile-window scratch and archive. Study only the previously approved redacted S1 surface and existing D metadata. No image export or new crop. Inspect scripts before reuse.
- [ ] Freeze visibility constraints before logic. Compare the existing D path, a naive early top-down reveal and a separate lower window starting on the existing reaction. Preserve D's text position, upper disclosure, answer timing, credit, audio and everything from 298. Record first visible eyes, mouth, full expression, competing words and any gap or seam. Explain which exposure and framing changes cannot be isolated.
- [ ] Test first with interval arithmetic and deliberate leaks. Verify every frame of the opening, including D equivalence outside the proposed window and protection of the answer band until its scheduled release. Report unknown visual quality. Use only in-memory measurements and text or JSON outputs. Do not repeat the R11.6 easing comparison.
- [ ] Run python -B -m unittest discover -v and python -B -X utf8 evaluate.py in two clean copies, compare results and prior hashes, run git diff --check and inspect untracked notes. Write English docs/research/case-001-d-smile-window-results.md, checkpoint and changelog with Next steps. Return to Reviewer in Indonesian.
No media creation, render, crop export, audio change, new sources, network, contact, provider, imports, private records, product or roadmap edits, master writes, commit, push, PR, merge, deployment or publication. Keep D and Stage 2 open.
```

## Next steps

Retain D and Stage 2. Prioritize checking whether an early smile can be shown without revealing the answer or moving the text. Defer title relocation and full-plan rendering. Keep posture, phone fit, chronology, location, independent recall and humor open. Myinstants stays parked. Separate gates for render, crops, new sound, sources, R12, contact, sharing, providers, imports, product work, commit, push, PR, merge, deployment and publication.
