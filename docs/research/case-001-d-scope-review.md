# D · What the negative modifies and when movement still fits

## Review of the frozen [context and pause rule](case-001-d-context-pause.md)

No code or media change in this review. The original rule digest begins 468976581d74. Two independent restrictions caused the apparent pause threshold. The earlier sweep extended the shot when it extended the silence. In this review each shot length is held constant within a sweep.

### Paired language check

Ask about each of two roles separately in each sentence. Use the same eight-frame token spacing and six-frame activity. Give the rule the same geometry and enough room to move. The expected outcome is to release the asserted role only. No external truth claim is being tested.

- Dia bukan pelatih tim, dia penjaga gawang.
- Dia bukan penjaga gawang, dia pelatih tim.
- Dia pelatih tim, bukan penjaga gawang.
- Dia penjaga gawang, bukan pelatih tim.

Replace just the comma, leaving case and tokens unchanged. With either a period or semicolon the existing rule distinguishes both roles on all four sentences. With a comma or no punctuation, it withholds both roles on every sentence. No incorrect positive was observed here. These 32 decisions come from four related sentences. Splitting on every comma could expose a guess after a reporting clause. Use such cases as counterexamples before changing segmentation.

### Fixed-duration check

Use the original one-beat fixture, 30 fps. Increase the gap by shifting the last two tokens only. Skip inputs whose final word would exceed the shot. Run each with the original particle and a synthetic adverb substitution. The substitution tests a code path and does not claim equivalent meaning. The answer ends at the exclusive boundary 263. Movement takes 13 frames, followed by at least 12 additional still frames under the frozen policy. Latest feasible start is exclusive shot end minus 25.

| Exclusive end | Gap | Frozen particle result | Available still frames if started on the word |
|---|---:|---|---:|
| 298 | 10 | Starts at 273 | 12 |
| 298 | 11 | Holds the answer | 11 |
| 298 | 13 | Holds the answer | 9 |
| 310 | 15 | Starts at 278 | 19 |
| 310 | 16 | Requests review | 18 |
| 310 | 20 | Requests review | 14 |
| 340 | 20 | Requests review | 44 |

At 298 the latest feasible onset is 273. With an 11-frame gap, starting one frame before the particle retains the existing 12-frame still budget. This is a feasibility calculation. It says nothing about a better joke. The original D gap is two frames and needs no such adjustment. At 310 and 340 the half-second threshold suppresses movement even with time to spare. Replacing the particle with the adverb leaves onset fixed at 263 throughout. Longer shots are synthetic controls, never changes to D.

## Proposed comparison

Separate permission to show an answer from permission to move a boundary. Compare the frozen rule with a comma-only baseline and a candidate checking which mention a negative governs. Include a negated property, reported speculation, nonexclusive phrasing, later correction, ambiguous clause boundary and punctuation loss. Score false release and missed assertion separately. Keep old cases as regression checks only.

For the reaction, retain a safe answer. Measure the earliest and latest possible starts, whether the reaction would appear before the following word, and whether the final still interval survives. Test a bounded advance separately from removing the half-second threshold. Do not silently shift the shot end. Treat tension between two plausible readings as review. No viewer claim.

## Executor handoff

Only after direct assignment.

```text
Mode: IMPLEMENT_PLAN
Repository C:/Users/mfr/Documents/MyTools/ADRIE-RESEARCH, research/editorial-intelligence, HEAD 39baf92a. Read the complete ../Adrie-handoff-20261225.txt, AGENTS.md, applicable Superpowers skills, .superpowers/sdd/editorial-intelligence/progress.md, docs/research/ROADMAP.md, case-001-d-context-pause.md and this review. Inspect drift and baseline hashes. Preserve all existing work, D, the frozen rules and roadmap.
Run the proposed offline comparison in new private scratch. Freeze keys before evaluation, test first, keep annotation inputs separate from labels and log regression versus challenging cases separately. Use python -B -m unittest discover -v in scratch, repeat in a clean sibling, compare results and run git diff --check. Stop on contradictory evidence or conflicting drift and document limitations. Update English research records, checkpoint and changelog. No render, new audio, media or roadmap change, network, provider, imports, viewer contact, product edit, master write, commit, push, PR, merge, deployment or publication. Report in Indonesian with results, manual inputs, failures and Next steps. Keep Stage 2 open.
```
