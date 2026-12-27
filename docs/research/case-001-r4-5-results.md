# Case 001 R4.5 — Selective caption emphasis

[Prior control](case-001-r4-4-results.md) · [Case](case-001-folkative.md) · [Roadmap](ROADMAP.md) · 39baf92a

Local temporary outputs at `C:/Users/mfr/AppData/Local/Temp/adrie-DhNarQlkwc5/cuts-20261224-r4.5/`. Open compare.html beside the three treatment folders. The two no-accent options rely on the adjacent cuts-20261224-r4.4-rev1 folder. The local player offers matching timestamps and explicit jumps. Tested the eight file paths and three jumps with a mock media element. Browser playback remains unverified.

## Editorial hypothesis

Use color for chronology when a viewer might infer an appointment date, and for a closing idea that gives the story purpose. The August date describes a post. It does not date the appointment. Keep the role in the headline, avoid accenting speculative guesses, and keep attribution readable. The reviewer manually chose these spans. The local script matches them literally, with no learned ranking, model call or product integration.

| Treatment | Frame interval, end exclusive | File suffix | B and C SHA-256 prefixes |
| --- | --- | --- | --- |
| August 2026 | 270–318 | date | 9224d174cba0 / 5cfbd6423879 |
| Students' rights | 438–480 | rights | 4ca341263106 / fd9edb62a774 |
| Both | Union | both | 4aa82a2359e8 / 747a8d171539 |

Each MP4 is stored as `<suffix>/case-001-r4.5-<B or C>-<suffix>.mp4`. The trial only tints glyphs and their trailing punctuation yellow. Each pre-tint frame was matched to its R4.4 moving control. The initial change assertion failed on the unchanged control. The paired checks then passed with 48, 42 and 90 altered frames. The combined result exactly matched the isolated intervals before encoding. B and C still differ only by opening label. FFprobe and full decodes verified 480 frames at 30 fps, 540 × 960, 16 s, no audio for all six outputs. A decoded yellow-pixel test on the caption band found zero off-window or missed frames. Inspected comparison.png and boundaries.jpg. No claim of improved recall.

For each opening independently, compare no accent versus date, rights versus both, then no accent versus rights and date versus both. Ask first-time viewers what happened in August and what concern the subject raised before asking about appearance. Switching variants is useful for inspection but invalidates a first-view comparison.

## Next steps

- R4.6: compare integrated treatments against matching controls. Preserve a no-accent option. Carry source dates and uncertainty into the R5 visual association study.
- Review at 1x. Audience testing, paid services, capture, commit, push, PR, merge and deployment remain separate operator decisions.
