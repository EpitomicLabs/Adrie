# Angell R11.4A | Creative planning results

[Stage 2](ROADMAP.md) · [How links work](case-001-r11-4a-associations.md) · [Directions](case-001-r11-4a-directions.md) · [Render plan](case-001-r11-4b-render-plan.md)

**Yes, one source can carry several coherent directions. The best material was already in it.** Photo 1 holds a six-line joke by Angell that the current cut E2B never shows. The author and all three isolated model proposers used it, one of them without any reference. Two isolated critics, asked to pick pictures moment by moment, both chose it too.

This is agreement between models of one family and one author. It is not viewer preference, and nothing here shows that a rendered film would be better.

## The current cut, seen fresh

E2B was read from frames by the author and by one isolated agent (O) that did not know its history. The two critics judged it later under a neutral name.

| Topic | Observed | Opinion | Hypothesis to test |
| --- | --- | --- | --- |
| Opening | One smile for 81 frames, caption "Angell ini siapa?" | Friendly, not yet a puzzle | Her own typed question starts the puzzle sooner |
| Specific pictures | Photo 1 fills 252 of the first 294 frames, only its lower half | The most telling half is missing | |
| Order | Guess, guess, car, answer, proof, joke, August | Predictable once the smile is known | |
| Objects | Scarf at 82 has a job. The car at 166 has none | Both critics would cut the car first | Without it the wait feels longer in a good way |
| Repetition | The same smile at 0, 124 and 208 | **Disputed.** O and the author like the return, both critics see no new meaning | |
| Feeling | Friendly, proud, silly, then serious in one cut at 450 | The turn is large but held together by the voice | |
| Density | One fact in 286 frames, then August, village and rights in 240 | Thin first, crowded last | |
| Rhythm | 42-frame shots in the middle, slow push on every photo | Reads as a slideshow | |
| Payoff | "Kepala sekolah aja kok" on a smile | The best moment of the cut | It lands harder after two dodges |
| Ending | Hands rest from 636 to 678, then rise. The last frame is mid-movement | It stops, it does not end | Starting 12 frames earlier ends at rest |
| Restraint | Joke without extra words, August without a cut | Both right | |

**Keep:** the smile on the answer, the scarf arriving with "Pramuka", print with a line under SD, the silent joke or a silent hold, one uncut August take, no heading, one yellow word.

**Three issues in E2B that are more than taste**

1. "Gen z ambil alih" is followed at once by "Sejak Agustus". One critic thinks this can suggest that she took the job in August. The other did not raise it. The recording cannot be changed, the picture before it can.
2. The caption puts "Kepala sekolah aja kok" in quotation marks. She wrote "Iya, iya. Kepala Sekolahnya aja kok". The voice shortens her.
3. The narrator asks "Yang ingin ia ubah?" while her lips are slightly parted in the August video (frames 573 to 595). In stills she does not appear to speak. Check it at normal speed.

## Who decided what

| Step | Done by | Automated? |
| --- | --- | --- |
| Generate 71 raw ideas and nine plans | Three model proposers | Model generation |
| Eleven sealed ideas, 56 merged candidates, plans A, B, C | Author | No |
| Describe each candidate: what it needs, adds, claims | Author | No, all labels by hand |
| Refuse unsafe ideas, compare the rest | `choose.py`, 37 lines | Yes, selection only |
| Check timing, crops, dates, quotes | `storyboard.py` | Yes, feasibility only |
| Judge whole versions | Two model critics | Model judgment |
| Prefer E2B over earlier cuts | The operator | The only human preference in this round |

## Selection experiment

The rule was written before the candidates, the candidates were frozen before it ran, and nothing was tuned afterwards. It refuses unsafe ideas, then prefers a picture that changes the meaning of something already seen, then one that adds something, otherwise it keeps the picture. Equal ideas go to a person.

Matches with the critics' first choice in nine moments:

| Method | Critic 1 | Critic 2 |
| --- | --- | --- |
| Always keep the picture | 1 | 0 |
| Current cut E2B | 3 | 3 |
| Match visible nouns to spoken nouns | 4 | 3 |
| Rule, choosing its own path | 1 (4 left to a person) | 2 (4 left to a person) |
| Rule, given the critic's earlier pictures | 2 (2 ties) | 3 (2 ties) |
| The other critic | 7 | 7 |

- **As a chooser the rule is not better than noun matching.** It reaches for a clever link where critics want calm: it wanted the closing edge at 559 and never chose a hold on purpose.
- **As a safety check it is useful.** It refused 17 ideas for a false claim, missing material or a spoiled answer. No critic picked any of them. Noun matching picked two, the arrow from August to the portrait and a stock village.
- **Order of pictures matters.** 20 of 56 ideas get a different answer depending on what came before. The scarf on "siswa" means something only if the scarf was seen. The joke turns only if the comic face came first.
- **The hand-written labels decide.** Changing one label moved the pick in 94 of 496 cases. Shuffling the list never did.
- **It caught one real problem.** Her 37-character confession in 55 frames is faster than the common 17 characters per second. Critics chose it anyway, because the voice says nearly the same words.
- **When is no new visual justified?** One critic kept the picture for the second question, the other chose a held frame. Both named "keep" as second choice for the silent stretch, and critic 1 also before the answer. Both ended on stillness. The rule only keeps when it has run out of safe ideas, which is a different thing.

## Evaluation

Eleven questions were frozen before any proposal was read. Critics saw five versions as tables and rough stills, under neutral letters, in different orders. One was deliberately bad: an arrow from August to the printed role and the car on "di desa". They chose per moment before they saw any version.

| Question | A | B | C | E2B | Bad one |
| --- | --- | --- | --- | --- | --- |
| Clarity | works, works | works, works | works, works | works, works | mixed, mixed |
| Relation | works, works | mixed, mixed | mixed, mixed | mixed, mixed | fails, fails |
| Novelty | works, mixed | mixed, fails | works, works | mixed, works | fails, mixed |
| Grounding | works, works | mixed, works | works, works | works, works | fails, fails |
| Emotion | mixed, mixed | mixed, mixed | mixed, mixed | mixed, mixed | mixed, fails |
| Added per picture | mixed, mixed | mixed, mixed | works, mixed | mixed, mixed | fails, mixed |
| Repetition | works, mixed | mixed, fails | works, works | fails, mixed | fails, fails |
| Holds | works, mixed | works, cannot tell | works, mixed | mixed, works | fails, fails |
| Timing | mixed, mixed | works, mixed | works, works | mixed, mixed | mixed, cannot tell |
| Misleading | works, works | mixed, mixed | mixed, mixed | mixed, mixed | fails, fails |
| Her voice | works, works | mixed, mixed | mixed, works | mixed, works | fails, fails |

Critic 1 first, critic 2 second. "Works" under "misleading" means little risk. There is no total on purpose: a good joke does not cancel a false date.

**Where they disagree**

- **The joke in the silence.** Critic 2 would add it to A. Critic 1 picked it at first, then doubted it because of "ambil alih, sejak Agustus". Only viewers can settle this.
- **E2B's returning smile.** O calls the return the best use of the photo. Both critics see repetition.
- **C's opening.** The strongest hook for one critic and a possible insult for both.
- **The uncut August take** gets "works" from critic 2, who had chosen a held frame at that point in step 1.

**Negative and counterfactual checks.** Both critics rejected the bad version for the arrow, the car and a December portrait under an August date. The feasibility checker passed it with 0 errors, so that checker says nothing about quality or meaning. Drawn ladders, chairs, class lists and desks were refused by the rule, and no critic picked one.

**My sealed predictions.** Right: A strongest in the first ten seconds, B risky at the last cut, C closest to E2B, ties left to a person. Wrong: I expected critics to keep a picture more often than the rule. They chose it once and never, the rule once.

## Rejected

- A ladder, struck-out boxes or chairs for the three roles. They tell a career nobody knows.
- August and the portrait side by side. Before and after means promotion.
- A calendar or a large date. August is when she wrote it, not when she began.
- Village, classroom, pupils or a class list. Not hers, or not known.
- The car photo. No critic or proposer found it a verb.
- Badges on "pembina". Nobody here can say what they prove.
- Tuning the rule until it matches the critics. The labels would simply learn their taste.

## Limits

- All six agents share a model family and saw parts of the assignment, project instructions or note titles in their context. They reported it. O and the proposers had read that several directions and restraint were wanted. The critics saw file names only. A check of all six transcripts found no file opened outside their folder, and both critics saved their picks before opening a version.
- The author wrote A, B, C, the candidates, the labels and the rule.
- Critic 1 noticed that its picks nearly match A's opening and may favour it for that.
- Stills are not motion. Rhythm, humour and whether a wait feels long were not judged.
- Critic stills had one flaw: in the bad version the print appeared about 40 frames early.
- Speech in the references was read by a local model with errors.

## Verification

| Check | Result |
| --- | --- |
| Branch and HEAD | research/editorial-intelligence, 39baf92a |
| E2B SHA-256 | matches 83995106…97f0 |
| Earlier files in the case and reference folders | 28,852 of 28,852 unchanged, none added |
| Private archive on D: | 25,107 of 25,107 unchanged, none added |
| Tests, red first | 15 of 16 and 12 of 22 failed before the code existed, then 38 of 38 pass |
| Frames | A, B, C, E2B and four render candidates cover 0 to 689 without gap or overlap |
| Voice and sound | no plan changes it, captions checked against word times |
| Quotes and dates | verbatim list, December and August never mixed, answer not before 243 |
| Fresh copy | 11 of 11 data files and the probe log identical |
| `rtk python -m unittest discover` | 0 tests found, exit 5. Not a pass, the repository has none at that level |
| `rtk git diff --check` | exit 0 |

Skipped: playback, viewers, dashboard and product tests, because no product file changed. Scratch is `%TEMP%/adrie-DhNarQlkwc5/cuts-20261226-r11-4a/`.

## Next steps

Keep Stage 2 open and return to the Reviewer before rendering. The suggested next stage is R11.4B: render V1, her own typed lines as the opening, next to the unchanged E2B. V2 tests the joke before "Sejak Agustus", V3 tests an ending at rest.

Operator gates, each needing its own approval:

- a new crop of photo 1, already collected, with the upper selfie and her six typed lines
- rendering V1, V2 or V3
- any crop of her own August text
- viewer contact
- new narration, sound or drawn shapes
- new sources, R12 asset research, provider use and imports
- product changes, commit, push, PR, merge, deployment and publication

Open follow-ups: whether "Gen z ambil alih, sejak Agustus" suggests a start date, whether the returning smile is a payoff or a repeat, her slightly parted lips at 573 to 595, readability of her small type on a phone, the meaning of the blazer, perceived stillness, the post order without a year, and `probes4`.
