# Learning an editing style from reference videos

Research note for Adrie, 2026-12-24. The proposals below are hypotheses for testing.

## Decision for the next experiment

Test whether an editor's preference for revealing evidence transfers to a second story. Use the same source, script, duration and mix across alternatives. First vary only when the proof becomes readable. Compare against the current edit and include a hold. A style earns its place by surviving new content, including cases where restraint wins.

At 6bc50bff the [approved design, sections 5.6 and 5.7](../superpowers/specs/2026-12-08-style-harness-design.md) already proposes extracting recurring patterns from one to three references. The [critique call](../../control-plane/src/adrie_control_plane/application/style_harness_tools.py#L394) passes prompt, stills and focus to the [model critic](../../control-plane/src/adrie_control_plane/application/style_harness.py#L149). It cannot hear the mix or observe every intervening frame. The five slots control appearance within the host's timing. A transition cannot move a cut. Keep cut selection and sound decisions with the host. Extending their behavior would require a separate design decision. This note changes no contract or approval gate.

## What the evidence supports

| Primary source | What the researchers observed or demonstrated | Limit and implication for Adrie |
| --- | --- | --- |
| [Automatic Style Transfer for Non-Linear Video Editing](https://research.google/pubs/automatic-style-transfer-for-non-linear-video-editing/) | Matching segments by subject matter, framing, speed and lighting allowed visual and temporal patterns to transfer to new footage. | The match depends on suitable material. Try a fallback when a template calls for a close-up that the source cannot supply. This study does not establish recovery of the original project or mix. |
| [Learning to Cut by Watching Movies, ICCV 2021](https://openaccess.thecvf.com/content/ICCV2021/papers/Pardo_Learning_To_Cut_by_Watching_Movies_ICCV_2021_paper.pdf) | A model learned from actual and artificial audiovisual joins. Human studies favored its cut choices over baselines on the tested footage. | The task assumes an ordered pair of shots. Rank nearby exit and entry frames together after deciding what the sequence should say. |
| [Visual Rhythm and Beat, CVPR Workshops 2018](https://openaccess.thecvf.com/content_cvpr_2018_workshops/papers/w49/Davis_Visual_Rhythm_and_CVPR_2018_paper.pdf) | Motion within a continuous shot can supply visual beats that can be retimed to music. | Dance synchronization offers no universal rule for dialogue. Check whether a gesture already lands on an accent before proposing an extra cut. |
| [Computational Video Editing for Dialogue-Driven Scenes](https://graphics.stanford.edu/papers/roughcut/) | With aligned takes and a script, editors could combine explicit preferences such as opening wide and keeping the speaker visible to explore alternative sequences. | The method depends on coverage and alignment. Test rules with competing priorities and record which one should yield. |
| [MEDit-Bench, preprint](https://arxiv.org/abs/2607.25300) | Different briefs changed professional shot selection on the same source. The tested language-model judge showed strong presentation-order bias. | This benchmark covers cut-only narratives. Keep the brief fixed when comparing style variants and swap their display order to check for bias. |
| [Timeline-Bench, authors' human study](https://timelinebench.tensortest.com/docs/human-study) | In 2,589 blind judgments by 43 editors, 2,582 were assessable. Averaged across setups, professional edits were preferred 83.5% of the time. Editors watched both cuts at normal speed with sound. | The professional references had different production conditions. The percentage describes these comparisons only. Adopt the playback protocol and allow ties and unassessable pairs. |
| [ReelCodeBench, preprint](https://arxiv.org/abs/2611.36565) | In 420 motion graphics examples, timing and motion were major bottlenecks in reconstruction and subsequent edits. | The rubric uses a model judging rendered frames. Check unchanged regions and motion timing independently. It offers no evidence of sound quality. |
| [Motion vectorization](https://arxiv.org/abs/2309.14642) | Researchers infer editable object motion from rasterized graphics. | Try fitting an isolated graphic first. Occlusion, live footage and merged layers make the original authoring parameters ambiguous. |

## What to borrow from public repositories

Source inspection only. No package was installed or benchmarked.

| Repository | Useful idea | Failure to test |
| --- | --- | --- |
| [open-edits breakdown](https://github.com/kevinbadi/open-edits/blob/main/skills/reverse-engineer/SKILL.md) | Count visual events within a shot separately from cuts. | Its 10 fps event sampling can miss a two-frame flash at 30 fps. A moving subject can trigger a false overlay event. |
| [EditDNA](https://github.com/MEX-creator/easy-edit) | Separate reference analysis from available footage analysis. Compare its versioned template, OCR grouping and beat features with the existing breakdown. | A duration histogram cannot tell whether the next shot proves the claim. Test a relevant static shot against an irrelevant moving one. |
| [Cinematic sound demixing](https://github.com/ZFTurbo/MVSEP-CDX23-Cinematic-Sound-Demixing) | Estimate dialogue, effects and music separately. The authors document a dataset mismatch. | Verify suspected hits against the original mix. Speech leaking into effects can look like a deliberate accent. |
| [Reference replica QC](https://github.com/Pluviobyte/video-production-skills/blob/main/reference-video-replica-qc/SKILL.md) | Separate frame alignment, visual reconstruction and transferable motion. | A perfect replay of the input fails the new-story test. |

## How to read a reference

1. Establish a common time axis. Keep presentation timestamps, frame indices, audio sample offsets and stream start offsets. For variable frame rates, use timestamps for intervals. Preserve original coordinates alongside normalized positions. Analyze every decoded frame for inexpensive changes, then inspect high-resolution windows around candidates. Sample quiet intervals to catch misses.
2. Label independent tracks for shot boundaries, subject movement, graphics, speech, music and effects. Track visible text boxes, baseline, line wraps, contrast, scale, opacity estimates and occlusions. Distinguish the first visible frame, first readable frame, peak and settled state. Fit a simple curve to measured positions and report residual error. Flag camera versus digital zoom as unresolved when ambiguous.
3. Mark speech onset, stressed syllable, pause, musical pulse, transient onset, peak and decay separately. Compare local speech, music and effect levels before, during and after the event. Test whether music recovers during the pause. Listen for audio preceding a picture change or continuing over it. Neither a waveform peak nor an ASR word boundary proves emphasis.
4. Ask what the viewer should know or feel before and after the event. Mark the competing explanation and the nearest similar moment where the editor did nothing. Count opportunities as well as uses, grouped by reference. Treat repeated events in one video as correlated. Preserve uncertainty when sources disagree.
5. Keep per-frame work transient. Follow the existing retention policy for shot tables and limited downscaled evidence. Never embed reference footage, extracted sound or copied graphics in a style. Use owned substitutes. If an authorized project file, separated mix or pre-edit source exists, compare it to the export to distinguish source behavior from editorial intervention.

### Worked example (invented, constant 30 fps)

The narrator says “Ternyata, biayanya tiga kali lipat.” Frame 90 is the first stressed syllable of “tiga”. Offsets are relative to that anchor. Negative values occur earlier.

| Event | Frame or time | Interpretation |
| --- | --- | --- |
| Card starts entering | 86, −133 ms | The eye gets a head start. Check whether the number is already legible. |
| Number becomes readable | 90, 0 ms | Candidate target for synchronization. |
| Soft hit peaks | +18 ms | Verify the transient against the mix. It may be part of the music. |
| Card settles | 93, +100 ms | Measure whether the overshoot attracts attention away from the number. |
| Next phrase begins | 112, +733 ms | Inspect reading time before removing the card. |

Competing explanations include following the spoken number, following a drum hit, and simply filling space. Find a reference where speech and drums diverge. If none exists, mark the cause unknown. To learn the operator's preference, offset the music in a controlled owned test or use a different narration. Preference does not prove the original editor's intent.

**Candidate rule.** When a surprising quantity needs evidence, aim for readability on the stressed syllable. Start the entrance early enough to achieve that target. If the same quantity is already readable, hold the picture. If the proof is unavailable, keep the speaker and avoid fabricating evidence. For suspense, test delaying readability. If a hand gesture or drum already supplies the accent, audition a silent overlay first.

### Repeatable preference session

1. Choose one reference for discovery and reserve another story for testing. With three references, use two for discovery and leave one unseen. With only one, record a provisional preference and test on unrelated owned footage.
2. Use a short passage with the lead-in and aftermath. At 30 fps, move the same animation so readability lands at −3, 0 or +3 frames. Keep sound fixed. Compare pairs in random order at normal speed with sound. Then compare the winner with a hold when meaningful. Separately compare hit versus silence with the winning visuals fixed. Finally play the whole sequence to catch fatigue and lost context.
3. Ask which version made the claim easiest to follow, which felt most like the reference and which the operator would publish. Keep these judgments separate. Allow equal, neither and cannot judge. Ask for the first distracting moment only after the choice. Replay a subset with order reversed.
4. Log the brief, style revision, anchor, candidate deltas, randomized order, choice, reason in the operator's own words, exception and held-out result. A single win remains an example. Promote a conditional rule only when it recurs across stories and survives a negative case. Keep contradictory examples and narrow the rule.
5. Check three outcomes separately. For extraction, compare event precision, recall and signed timing errors against manual annotations, including missed events. For execution, compare intended and rendered timestamps, graphic trajectory, text occlusion and audio offsets. For preference, report wins, losses, ties, neither and unassessable by story against the current baseline. Show counts with denominators. Avoid a single taste score.

If measurements fail, fix observation. If the plan is correct but playback differs, inspect rendering. If both pass but the edit loses, revise the editorial rule or source selection. If preferences reverse across stories, look for a missing condition before collecting more labels or training a model.
