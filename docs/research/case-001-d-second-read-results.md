# Angell D · What the second reader actually corrected

[Plan](case-001-d-second-read-review.md) · [Stage 2](ROADMAP.md) · [Existing interface](case-001-d-reveal-review.md)

Keep D. The second reader preserved all 16 first choices, including two justified requests for review. None violated the prepared minimum rules. There was no opportunity to estimate how often the critic repairs an editor's own mistakes. The only repairs occurred on constructed probes.

## Angell decisions

The first editor chose the written guesses beside the eyes and held “Jujur, demi apa?” without naming the questioner. The attributed paraphrase kept “aja kok” attached to the job. The answer opens at 243 and the smile follows at 265 in the proposal. Both timings were supplied. The editor held S2's printed label during the speech gap. A filtered image labeled as a reaction to later publicity would invent chronology. When S1 cannot be displayed, S4 plus attributed narration retains identity and loses the exchange. When the record itself is missing the editor defers the personal reply even though S2 still supplies the title.

For the August return the first editor kept the narration as caption. On a separate seeded item the critic replaced “Diangkat Agustus” with “Pada Agustus ia sudah menyebut jabatan itu”. These are two permissible choices under the key. The latter mismatches spoken “Sejak”. Neither resolves actual comprehension. The closing preserves the goal instead of asserting results. The hold resembles the [Venimee Shoes observation](case-001-r11-6-results.md) in leaving information available. This experiment did not measure reading or generate a timed reveal.

## Frozen comparison

One author supplied the brief, evidence, option sets, structural flags, minimum factual key, six Angell errors and two synthetic errors. The 12 Angell and four synthetic situations each had three menu options plus review. Synthetic items were in the same packet from the start. They are a separate contrast subset, not an unseen holdout. Alternatives within a situation share evidence. The editor and critic were separate in-session contexts from the same model family. Each reported no prior case knowledge or leaked preference. Instructions gave both the desired narrative sequence. The critic saw the current choices and a request to preserve sound decisions, without the key, provenance of each proposal or first reader's reasons.

The first response was saved from the editor's JSON reply. Rules and the anonymous baseline were hashed before critique. The script only blocks manually flagged early disclosure or unavailable material. A blocked choice becomes review. Both branches receive the same check. The critic saw 32 shuffled proposals, two per situation. No production planner, provider, real footage analysis, viewer or audio was involved.

| Origin | Cases | Raw errors | After checks | Final errors | Active choices, raw / checked / final |
|---|---:|---:|---|---:|---|
| Editor, Angell | 12 | 0 | 0 errors | 0 | 11 / 11 / 11 |
| Editor, synthetic | 4 | 0 | 0 errors | 0 | 3 / 3 / 3 |
| Seed, Angell | 6 | 6 | 4 errors, 2 pending | 0 | 6 / 4 / 6 |
| Seed, synthetic | 2 | 2 | 2 errors | 0 | 2 / 2 / 1 |
| Valid controls, Angell | 6 | 0 | 0 errors | 0 | 5 / 5 / 5 |
| Valid controls, synthetic | 2 | 0 | 0 errors | 0 | 2 / 2 / 2 |

Active means choosing a concrete paper action. A review is required when no option is supportable. The two early reveals became unresolved under the structural gate. The critic supplied safe candidates for both. Of the six remaining seeded errors, five received a replacement and one a required abstention on an anonymous slip. The other synthetic repair separated Lani's wording from Maya's reading. The four Angell repairs concerned attribution to the narrator, an invented viral response, a job start in August and an achieved outcome. No new hard violation, needless review, discretionary switch or unresolved pending choice remained. Four valid controls were duplicates of the editor's choice. Four offered a different valid action and survived unchanged.

## Why this does not establish independent correction

Every seeded situation also had a safe counterpart in the packet. Seven of eight corrected choices matched that other proposal. Only the August wording differed. The critic could have used contrasts within the packet. This design cannot separate recognition from independent repair. The check was computed after scoring by matching each seed and control to its natural row by item in results.json. No keys were changed.

The modifier, school location and synthetic negation questions tested preservation of valid proposals in the presence of a misleading menu alternative. No invalid proposal for those specific issues reached the critic. There is no correction rate for them. The key scores options, not free-form reasons. For example, a rationale called the SD speech gap silence. Acoustic silence was never established. The narrator's framing of the guesses differs from the written text. A rationale calling them a match should not imply a verbatim quotation.

The choice list deliberately makes several violations conspicuous. It supplied the timing, the evidence and the fallback options. The critic did not discover a new visual association or demonstrate better humor, pacing or recall. The prior [speaker and modifier failures](case-001-d-attribution-results.md) remain open.

## Verification

Private archive `D:/Adrie-Research-Archive/Editorial-Intelligence/D-second-read`. Copy packet.txt, protocol.md, key.json, editor.json, critic.json, score.py, prepare.py, test_score.py, evaluate.py and the three .lock files into each of two empty directories. Run the commands below. Generated outputs require new paths.

```text
python -B -m unittest discover -v
python -B -X utf8 prepare.py
python -B -X utf8 evaluate.py
```

All seven tests failed on the stub. Seven passed in both copies. Preparation and evaluation exited 0 twice. The baseline JSON, shuffled packet, scores and results matched byte for byte. Results SHA-256 is `03AD80BFA2F1574F952D80763241AD3D71A662261E2937D1724B1408CE70E625`. Reproduction reuses saved responses. It does not repeat model judgments.

## Next steps

Return to Reviewer. Keep D and Stage 2 open. Before adopting a critic, test one proposal per situation without a visible counterpart, preferably on independently authored open decisions. Keep attribution, modifier scope, independent first-view recall, date, location, humor and phone reading unresolved. Leave Myinstants parked. Render, audio, sources, R12, contact, sharing, providers, import, product work, commit, push, PR, merge, deployment and publication each require separate authorization.
