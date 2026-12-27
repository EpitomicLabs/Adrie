# Angell D · Can text alone choose emphasis and a comic pause?

[Prior timeline check](case-001-d-timeline-check-results.md) · Offline research only · 2026-12-26

Retain D. Reject unattended use of these proposals. The earlier product check tested execution. This isolated prototype emits proposed ranges only. It neither feeds those ranges to Adrie nor proves that the current renderer can execute them.

## Known case at 30 fps

| Decision | D | Proposal | Interpretation |
|---|---|---|---|
| Closing line | [638,690) | [641,690) | Starts on the spoken word, three frames later than the authored line. |
| Group accent | [659,690) | [659,690) | Both select “hak siswa”. A final-two-token baseline selects it too. |
| Reaction | 161 | 159 | Correct gap [158,171), two frames early. A longest-gap rule prefers [393,460) before the August reference. |

The text rule reads a short final clause after punctuation, looking for an object after a linking word and checking a small uncertainty list. The scheduler proposes simultaneous emphasis through the supplied end. It favors a single run of at least two question marks with explicit guessing language. It centers the supplied effect in the gap after the last question, rounding earlier and keeping at least one frame free on either side. It has no access to the image. It does not reliably identify discourse boundaries or questions from unpunctuated speech.

The author knew D before designing the rules. The function receives timed text, duration and effect length only. No target frame, case ID, expected decision, tone, named phrase, visual annotation or library search. The caller supplies the full transcript including punctuation, its alignment, 690-frame end and a ten-frame budget derived from the manually selected [302.125 ms effect](case-001-r11-8b-results.md). Do not count the choice of effect as automated. Target alignment is read separately for scoring.

The [written challenge](case-001-r11-5-results.md) settles by 161. A proposed start at 159 can precede it. The ten scheduled frames end at boundary 169. Actual D has only about 31 ms before the following word after the source sample, so its placement does not meet the prototype's whole-frame margin. This explains why exact timing cannot be a universal success criterion. Venimee's Mundur separates text and action, while Shoes holds a panel for reading. Neither justifies filling silence by default.

## Transfer checks

Hand-authored after the rule lock, before scoring. The same author wrote rules and labels. Fourteen phrase items include nine intended accents and five abstentions. Fourteen reaction items include seven invitations and seven silences, on thirteen distinct scripts. One deliberately repeated transcript has opposite tone labels. Questions receive uniform 14-frame pauses. Earliest ties favor the first gap for the longest-gap baseline. Counts are diagnostic only.

| Decision | Exact including abstention | False proposals | Missed | Wrong selection |
|---|---:|---:|---:|---:|
| Final two words | 4 | 5 | 0 | 5 |
| Clause candidate | 9 | 1 | 4 | 0 |
| Silence | 7 | 0 | 7 | 0 |
| Longest gap | 2 | 6 | 0 | 6 |
| Question candidate | 8 | 4 | 2 | 0 |

The phrase candidate selected five of nine intended accents. It emphasized “Itu sekadar rumor” and missed a topic at the beginning of “Biaya sekolah naik lagi.” The reaction rule proposed a cue after “Ada korban?” and in a serious lesson. It also ignored the prohibition in “Jangan tebak siapa?” A post-score control taking the last nonterminal question scored 8/14 too. That comparison is exploratory.

“Tebak berapa? Seribu? Cuma dua.” has identical audio timing inputs in both contexts. The intended reaction differs. No deterministic function of those inputs alone can meet both keys. The labels represent hypothetical directing choices, not evidence of what a viewer wants.

## Sensitivity and verification

- Shifting all timings and the end by 1, 37 or 200 frames shifts every output accordingly. Missing alignment returns review. Removing punctuation loses both proposals. Comma removal alone loses the phrase and question mark removal alone loses the effect.
- Appending a sign-off redirects emphasis to “sampai jumpa”. The ending heuristic cannot reliably recover the central message.
- Lengths 6, 9, 10, 11, 12 and 14 frames yield starts 161, 160, 159, 159, none and none. Shortening the sample to hit the target was not attempted. In nine ±1 frame variations of the two speech boundaries, starts ranged from 158 to 160 and one case abstained. No assertion about audibility or rendered quality.
- Private D-cue-choice archive. Four initial stub failures. Eleven unit tests passed in both copies. The locked inputs and rule were checked before scoring. Report, summary and supplementary audit logs reproduced byte for byte. Report SHA-256 d4306e2b219a08c7bd20a700d846f972efd3b779db458b80602378008604d420. In an empty directory copy Python files, words.json, targets.json and all text files. Run python -B -m unittest discover -v, python -B -X utf8 probe.py and python -B -X utf8 audit.py. report.json is created exclusively. No product edit, media, model call or viewer contact.

## Next steps

Return to Reviewer. Keep D and Stage 2 open. Reject unattended scheduling. Before another timing rule, test whether evidence about speaker intent and the prior visual challenge changes a reaction decision, including abstention when tone is ambiguous. Test whether a story objective survives a sign-off. Preserve unresolved first-view independence, August and location. Keep Myinstants parked. Separate authorization for contact, media, sources, providers, imports, product, commit, push, PR, merge, deployment and publication.
