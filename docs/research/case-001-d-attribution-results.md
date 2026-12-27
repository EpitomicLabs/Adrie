# Angell D · Attribution and the target of “aja kok”

[Brief](case-001-d-attribution-review.md) · [Previous omission study](case-001-d-channel-loss-results.md) · [Source evidence](case-001-d-source-link-results.md)

Keep D. The creator's written reply is “Iya, iya. Kepala Sekolahnya aja kok”. The narrator shortens it. In this reading the understatement attaches to the school role. The opening questioner's identity remains unknown. The record c describes a reply and its original wording on the first photo. It has no participant name. The Angell name supplied in the manual link comes from the editorial reading of the post. A match with that link confirms consistency only.

## Editorial decision

Preserve the written exchange and the distinction between the person reading and the person represented. “Kepala sekolah. Foto ini aja kok.” retains both anchor phrases but shifts the qualifier to the picture. The rule detects this change in narration when punctuation separates the sentences. If the change occurs only in the caption, it can pass both checks. The checker cannot determine whether the edit would still feel funny. No viewing or listening occurred.

## Design and information limit

Two decisions were scored separately. Do both channels attribute the reply to the intended participant? Does the voiced understatement apply to the specified role? A yes on the second question says nothing about whether the caption expresses that meaning. Neither question verifies employment.

All conditions use supplied Indonesian strings, answer boundaries, role phrase and cue. The text rule reads a limited set of attribution forms, checks for channel disagreement and looks for adjacency inside a sentence. It can withhold a decision. The record condition adds the source and any named participant. The original wording supplies a suffix diagnostic, with punctuation and case normalized. It cannot prove authorship. The assisted condition adds a manually selected participant and local span bound to a source. A matching span can omit decisive context. No names, target frames, case IDs or key decisions are embedded in the rule.

The last development pair uses identical visible and spoken “Kata Dina, ketua tim aja kok.” and identical anonymous records. The intended respondents differ. Both automatic conditions returned review on both inputs. The manual condition distinguishes them only because the supplied names differ. The two worlds are indistinguishable from the automatic inputs.

## Results

The main author made 16 development cases including the ambiguity pair. A separate model agent wrote eight sealed synthetic pairs from the shared brief without seeing the rule. Both key and checker were frozen before opening the reserve. No tuning followed. Named records, phrase anchors and links are explicit aids, not discovered facts. In the reserve, 14 of 16 cases have records, 12 name a participant, 12 have a manual link and 10 have a nonempty linked span. Repeated cases are dependent.

Each line covers 16 cases. Coverage counts definite answers. Exact includes a justified review on the one ambiguous attribution in each split. False acceptance means yes on no. False warning means no on yes. The abstention columns give counts on expected yes, no and review respectively. There were no definite answers on required review.

| Set and question | Inputs | Coverage | Exact | False accept | False warning | Abstain yes / no / review | Both members correct / 8 |
|---|---|---:|---:|---:|---:|---:|---:|
| Development attribution | Words | 2 | 3 | 0 | 0 | 11 / 2 / 1 | 0 |
| Development attribution | + record | 2 | 3 | 0 | 0 | 11 / 2 / 1 | 0 |
| Development attribution | + links | 13 | 13 | 0 | 1 | 2 / 0 / 1 | 6 |
| Development target | Each condition | 16 | 15 | 0 | 1 | 0 / 0 / 0 | 7 |
| Reserve attribution | Words | 1 | 2 | 0 | 0 | 12 / 2 / 1 | 0 |
| Reserve attribution | + record | 5 | 6 | 0 | 0 | 8 / 2 / 1 | 2 |
| Reserve attribution | + links | 5 | 6 | 0 | 0 | 8 / 2 / 1 | 2 |
| Reserve target | Each condition | 12 | 12 | 0 | 0 | 0 / 4 / 0 | 5 |

Both decisions were exact in 3, 3 and 12 development cases and 1, 4 and 4 reserved cases respectively. For both members of each reserved pair together the counts were 0, 1 and 1. Development pairs are adjacent controls, including some that change multiple fields. These counts are diagnostic.

- The text rule parsed both speaker names in only 7 of 16 reserved cases. Forms like “Jawab Nila,” and “Bayu bilang,” were missed even where the record had a name. Eleven assisted attribution outcomes remained under review. Zero false acceptances does not establish safety.
- “Pimpinan sekolah” was rejected in the authored paraphrase. Equivalence was an editorial assumption for that example. In contrast, “mengurus sekolah” describes an activity. The rule cannot infer this difference from a different phrase alone.
- A stale manual name contradicted a correct Angell attribution and produced a false warning. The same attached name can be wrong despite a valid source identifier.
- The equal reserve target scores hide an exchange. A link to “cuma petani biasa” helped separate that activity from the foreman role. The span “hanya bendahara” omitted “bukan” and turned a correct rejection into review. Three reserved cases with empty cue anchors also went to review. Absence of an anchor is ambiguous to this rule.

## Post-lock audit

The six supplementary scenarios in audit.py are outside the scores. Two describe the same negation and count as one distinct wording. “Bukan kepala sekolah aja kok” still received yes for the target because the negative sits outside the recognized phrase. In another scenario both attribution strings and an incorrect manual link changed to the same other person while the anonymous record stayed fixed. That received two yes answers. The caption-only photo substitution also received two yes answers. A same-clause object insertion and a question prompted target review.

Comparing the caption with the voice using the same supplied cue yielded four different provisional target decisions on the reserve. They are candidates for inspection. One is simply “saja” versus “sekadar”, so a difference alone is insufficient to reject the edit. Reusing the same cue across channels can make a paraphrase appear missing.

## Reproduction

Private archive `D:/Adrie-Research-Archive/Editorial-Intelligence/D-attribution`. In two fresh folders copy the files listed by key.lock and final.lock plus both locks, reserve.sha256 and audit.py. Exclude generated results.json. Run each command in each copy.

```text
python -B -m unittest discover -v
python -B -X utf8 evaluate.py
python -B -X utf8 audit.py
```

The initial stub failed six of eight tests with exit 1. The final commands exited 0 twice with eight passing methods. Scores, JSON and supplemental logs were byte-identical. Results SHA-256 is `8EE52EE077EB2DF4E95107F331D240F6EAFF22334B0DFD70A3031D65DD97A584`. Prior source inputs and D are preserved. No new media, product changes or human validation.

## Next steps

Return to Reviewer. Keep D and Stage 2 open. Review negation outside a surviving span, changed speaker links and caption versus voice meaning before any integration. Preserve independent first-view recall, August, school location and phone readability. Keep Myinstants parked. Render, audio, new sources, R12, viewer contact, sharing, providers, import, product work, commit, push, PR, merge, deployment and publication each require separate authorization.
