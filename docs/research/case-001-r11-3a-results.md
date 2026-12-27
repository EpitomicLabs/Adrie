# Angell R11.3A | A meaningful action does not need a cut

[Stage 2](ROADMAP.md) · [Perception](case-001-r11-3a-perception.md) · [Render plan](case-001-r11-3b-render-plan.md) · [R11.2](case-001-r11-2-results.md) · [Pilot](angell-narration-search-library.md)

**The new prototype can tell an action inside a continuous shot from the shot itself, but only after a person has described that action and what it might suggest.** An action that starts late in one source now gets the same answer as the same action after a cut. R11.2 answered "nothing" to the first.

**The rules are weaker than the scores.** All 56 reserved answers match the written key. The separate author who worked them out disagreed, as a viewer, with 14 of those 56. The score shows that the code follows the key. It does not show that the key is right.

The pilot, its sound and all earlier files are unchanged. Nothing was rendered.

## Corrections to R11.2

R11.2 is frozen and was not edited. These statements in it are wrong:

- **"It also needed earlier words about a job or taking over."** It did not. The critic counted the current line as already told. With all earlier job words and the joke removed, frame 450 still returned BRIDGE. The row "Both removed" in its table had also changed the current line.
- **"… and that she is putting it on."** The blazer is already worn at frame 450. She adjusts it.
- **Version E, 554–594 described as still.** Hands move there. Restoring the movement did not help, because the critic only looked at source changes.
- **Everything from 638 described as still.** Movement starts again near 676.

## Reviewer findings

All seven were reproduced on frozen R11.2 first.

| Finding | Now |
| --- | --- |
| Current line counted as told | Answers name `before` and `during` separately. Line only gives `during`, earlier words only give `before` |
| Clothing removed, warning stays | Without the noted connection there is no reading |
| Eight combinations, seven BRIDGE | Joke alone gives none. The other six depend on job words, each with the right basis |
| Version E called still | A hold over a running movement is `busy` |
| Delayed action in one source | Same answer as at a cut |
| Gap of 1 or 600 frames | **Not solved.** Both give `unknown` if only silence lies between. What lies between now changes the answer, the length does not |
| `probes4` skipped by the R11.2 test | Unchanged and still open. The frozen test lists it as disputed and passes without it |

## What was built

`timeline.py`, 74 lines of standard library Python in the scratch folder. No models, no sentences, no picture analysis.

A timeline keeps four lists apart: shots (source and date), visible events (start, end, kind of change, what is shown, what it may evoke), texts and spoken lines. Seven questions can be asked: a possible reading, whether a picture informs, what happens to a question, which earlier items still matter, whether a hold is worth it, date order, and credit.

| | |
| --- | --- |
| **Observed** | The archive events, by two isolated readers and one frame-by-frame reading |
| **Measured** | Motion per frame, crop size and softness, free space, word timing |
| **Inferred by the prototype** | Basis of a reading, state of a question, what lies between, holds, date order, credit |
| **Supplied by a person** | Every event, its limits, every topic, and above all what a picture may evoke |

Frame numbers appear only as times in the input. The logic has no case words and no time limit, and a test checks both.

## Scores against the key

| | Known 60 | Development 69 | **Reserved 56** | After lock 34 |
| --- | ---: | ---: | ---: | ---: |
| Exact answers | 60 | 69 | **56** | 33 |
| Possible readings missed | 0 of 15 | 0 of 9 | **0 of 8** | 1 of 10 |
| False warnings | 0 of 8 | 0 of 6 | **0 of 2** | 0 of 4 |
| Wrong holds | 0 of 7 | 0 of 19 | **0 of 7** | 0 of 2 |
| Needless inserts accepted | 0 of 1 | none | **0 of 1** | 0 of 1 |
| Credit answers right | 4 of 4 | 4 of 4 | **6 of 6** | 5 of 5 |
| Answered `unknown` | 8 | 16 | **10** | 2 |
| Frozen R11.2, readings right yes or no | 19 of 23 | 6 of 15 | **4 of 10** | 8 of 14 |
| Frozen R11.2, holds right | 0 of 7 | 5 of 19 | **3 of 7** | 0 of 2 |

- The one miss after the lock is my own wrong label: it points at a neighbouring event. It stays counted as a miss.
- R11.2 was not built for these questions. An adapter translated the topic under test into its job sentence, which favours it. Its missed readings are the late actions inside one source.
- Several denominators are 1 or 2. They say almost nothing.

## Scores against a viewer's eye

| Check | Agreement |
| --- | --- |
| Reserved author, own judgment | No objection to 42 of 56 |
| Both annotators' free notes on the pilot, matched by hand | 10 of 17 |

Objections by kind: holds 3 of 7, questions 4 of 10, readings 3 of 10, date order 2 of 8, value 2 of 9, context and credit none.

What the key gets wrong most clearly:

1. **It calls useful pictures decoration.** The scarf, the returning uniform, the formal portrait and the joke are "decorative" by the key. Both readers gave each of them a purpose. Do not use this answer.
2. **A visible date counts as read.** Both readers called the August line easy to miss. The prototype cannot see a difference between the pilot and a larger date.
3. **Silence after a question is always `unknown`.** The author saw a short quiet wait in one unbroken shot as useful.
4. **A few frames decide too much.** A topic named one frame after an action, or a hand leaving at the start of a long hold, flips the answer.
5. **A cut may matter after all.** The author would read one action more strongly after a cut than inside the shot. The key treats them alike.

## How much depends on the description

| Change | Effect on 240 archive frames |
| --- | --- |
| A's description or B's | Same reading on 236 |
| Either reader or the frame-by-frame reading | Same reading on 194 |
| No connection to a job noted | Reading disappears on all frames |
| "Dressing" instead of "adjusting" | `weak` becomes `strong` on 152 frames |
| One event starts 4 frames later | At most 4 frames |
| One event starts 12 frames later | At most 12 frames, at most 1 of 17 pilot answers |
| What an event shows removed | No change in readings |

**This is the strongest remaining weakness.** The warning at frame 450 is as good as one manual note: that a blazer can suggest a job. The prototype finds when that note matters. It does not find the note.

## Method and limits

- Order: annotation protocol, packages, own reading, both answers, decision key, known and development cases, failing tests on R11.2, logic, lock, post-lock set, reserved set. Each was hashed when finished.
- The key was changed once, before any logic existed. The first wording called the step back in "mundur" decorative. The author had already started, was told, and rechecked the affected answers before saving.
- One rule was corrected before the lock with a failing test. Nothing changed after the reserved set was opened.
- The key and most cases come from the same person as the code. Key-based scores cannot find a mistake that both share.
- Three local agents were used: two readers and one case author. All had project instructions in their context. The readers also knew earlier findings and some frame numbers. The author reported seeing no earlier cases or answers.
- The logic, matching tables and this note were reviewed only by their author.
- No people took part. Nothing here measures creative quality, attention, retention or understanding.

## Verification

| Check | Result |
| --- | --- |
| Tests in the scratch folder | 9 pass |
| Same tests against frozen R11.2, before the logic existed | 7 of 8 fail or cannot run |
| 11 rules broken one at a time | Each is caught by at least one known or development answer |
| Fresh copy | 13 outputs byte-identical |
| 24,700 earlier case files | 0 changed |
| Earlier research notes, before this update | 60 files unchanged |
| R11.2 logic, frozen and post-lock hashes | Match |
| Pilot | `b51cb893…c24d`, unchanged |
| Four timeline checks | Exit 0 |
| `rtk python -m unittest discover` in the repository | 0 tests, exit 5. Not a pass |
| `rtk git diff --check` | Exit 0 |
| Branch and HEAD | research/editorial-intelligence, 39baf92a |

Importing the frozen R11.2 critic first left three Python cache files in its folder. Only those were removed, and its 152 files match the earlier list.

Not run: product tests, since no product code changed. No render, network, provider call or commit.

Code and outputs: `%TEMP%/adrie-DhNarQlkwc5/cuts-20261225-r11-3a/`. Run `bash repeat.sh` there after removing the old `-repeat` folder.

## Next steps

1. **Reviewer:** decide whether event timing replaces source changes in the human checklist. The picture value answer should be dropped.
2. **R11.3B, if approved:** render E2 and E1 next to the pilot with identical sound, as in the [plan](case-001-r11-3b-render-plan.md). Leave E3 out.
3. **Before more rules:** ask real people what the blazer suggests, without hints. That one note carries the whole warning.
4. **Open follow-ups:** noticed or only visible text, quiet waits after a question, near-simultaneous events, one shared definition of "nearly still", and `probes4`.

Pending operator gates, each separate: rendering R11.3B, viewer contact, new narration or sound, new sources, R12 asset research, provider use, imports, product changes, commit, push, PR, merge, deployment and publication. Stage 2 stays open.
