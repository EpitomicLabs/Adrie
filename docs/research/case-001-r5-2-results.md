# R5.2 — Can a detail lead to an appropriate measure?

[Roadmap](ROADMAP.md) · [Reference observations](venimee-storytelling-comparison.md) · [Previous experiment](case-001-r5-1-results.md)

The synthetic examples pair a worn sole with 42,000 steps logged for that pair in one week and a repaired spine with 18 loans of that copy in one week. These invented numbers exercise routing only. A person's total steps cannot identify which shoes were worn. Neither count establishes why the object wore out.

The prototype uses hand-entered object kind, ID, period, visible trace, purpose, available frames and source match. It requires a unique matching positive integer count and at least 60 frames at 30 fps. That time threshold is a hypothesis. Missing, conflicting, cross-object or cross-period evidence leaves coverage in place. The selector cannot see the object or infer the purpose from the narration.

The static three-panel HTML/SVG demo offers six conditions per object. Only the matched condition adds a count. The forced hold keeps the matched input available and suppresses the insert. All conditions share captions within each story. Compare matched vs forced hold before inspecting the explanation. This is an operator diagnostic with visible condition names. No viewer experiment or playback took place.

The prior timeline selector incorrectly picked a role comparison for a line about student rights in the same month. The local wrapper now accepts only the exact reviewed role sentence in the scoped Case 001 story. It retains frames 270–359. It will miss valid paraphrases. Original R5.1 scripts and MP4s remain unchanged.

Local temporary folder: %TEMP%/adrie-DhNarQlkwc5/cuts-20261224-r5.2. Run python -m unittest discover there, then python demo.py and node check.js. The sibling cuts-20261224-r5/scripts provides the original selector and timing fixtures. Save the standalone demo.html separately for portability. The mock checks compare captions and count visibility without visual browser review. R5.1 used Python, Pillow, NumPy and FFmpeg. Neither experiment ran Remotion or HyperFrames.

## R5.2 — Object evidence and a matched hold

Local research at 39baf92a. Two synthetic object stories, seven new tests, ten R5.1 regression tests and twelve mock DOM states passed. The claim guard rejected an unrelated statement that previously triggered the timeline. No product changes or video render. See docs/research/case-001-r5-2-results.md.

### Next steps

Test the same captions and durations with and without the insert in a local Remotion study. Check whether a novel paraphrase can be bound to evidence without accepting an unrelated claim. Human playback and comprehension remain open. Audience outreach, new capture, provider spend, commit, push, PR, merge and deployment each require separate authorization.
