# Case 001 R8.1 — Does the star motif earn its place?

[Roadmap](ROADMAP.md) · [R7 source treatment](case-001-r7-results.md) · [R5.2 object study](case-001-r5-2-results.md) · [Case evidence](case-001-folkative.md) · Base 39baf92a

R7 ObjectStory adds a drawn yellow star that echoes a hair accessory in the December photo. This experiment isolates that star. It shows exactly what the star changes on screen. It does not show whether viewers benefit, because nobody has watched the cuts under test conditions.

## Variants

| File | Digital star | SHA-256 prefix |
| --- | --- | --- |
| R8.1-A.mp4 | None. The photographed accessory stays. | 6ac5649d1bb8 |
| R8.1-B.mp4 | Animated at frames 0–89 and 180–269, none at 270–359 | aed31e09db85 |
| R8.1-C.mp4 | R7 ObjectStory unchanged | 6e6541ed43a9 |
| R8.1-D.mp4 | All three appearances, held in the settled state from the first frame | de49eeb60516 |

Local folder, outside Git: `C:/Users/mfr/AppData/Local/Temp/adrie-DhNarQlkwc5/cuts-20261225-r8.1/`. Windows temporary storage is not durable. `R8.1-review.zip` holds the neutral comparison page and clips under `review/`, and keeps the key and the named sheets under `answer-key/`. Scripts, checks and SHA-256 manifests for the deliverables and all 1,920 PNG frames are in the same ZIP. `sheet-star-area.jpg` is the quickest view of the differences.

## Baseline and drift

- HEAD and branch matched the prompt. The only differences were the uncommitted research documents.
- An unmodified copy of the R7 `main.jsx` rendered again gave 480 of 480 frames with identical pixels. C from the variant source did the same, and its MP4 is byte-identical to the R7 file. No reproducibility drift.
- All 2,390 earlier files in the case folder kept their hashes.
- Remotion 4.0.548 and its browser came from the existing local install through a module path. No junction, install or download.

## Measured

| Check | Result |
| --- | --- |
| Test before the change | The check failed on the unmodified treatment: 270, 90 and 26 expected frames had no change |
| A against C, PNG | 270 frames differ, 210 identical, 481–2,277 pixels per changed frame |
| B against C, PNG | 90 frames differ, 390 identical, 1,971 pixels each |
| D against C, PNG | 26 frames differ (0–12 and 180–192), 454 identical, 787–3,254 pixels |
| Pixels outside the star region, or changes in other frames | None in A, B or D |
| D held | Star fill pixels identical from the first to the last frame of all three appearances |
| Checker self-test | 5 tests passed, including one stray pixel of one level, a change at a wrong time and an untreated variant |
| Encoded files | 1,920 frames decoded. Each file has one silent stream, 540 × 960, 30 fps, 480 frames, 16 s |
| Encoded star area | Closer to its own variant than to each differing one in every comparison |
| Captions, credit, cuts | Captions within x 86–455 and y 760–843, credit present in every frame, the four largest picture changes at 90, 180, 270 and 360 |
| Comparison page | In headless Chrome, five seeks and one frame step showed the same frame in all four clips. The clips stayed together through one full playback, but the software decoder presented only 400–479 distinct frames per clip |

Star against accessory, from `accessory.json`:

| Frame | Distance between centres | Star area / visible accessory area |
| --- | --- | --- |
| 0 and 180 | 18.7 px. The star hides 32 of 340 accessory pixels | 481 / 340 px |
| 13–89 and 193–269 (sampled at 13 and 89) | 66.9 px | 2,277 / 338 px |
| 270–359 (sampled at 270, 298 and 359) | 61–67 px | 1,971 / about 130 px |

## What the frames show

- The star does not grow out of the accessory. It starts beside it, so two stars are visible at once, and both stay visible afterwards. In B and C it also crosses the cat clip around frames 3 and 183.
- In the date comparison the star sits over the hair above the forehead. The accessory is a small detail near the right edge of the card.
- The star appears only on December images. It cannot link the August and December posts, and it marks one card of a pair that should read as equal evidence.
- A keeps the accessory visible with nothing competing beside the face.
- Without the star's movement, D still has the card settling over the same 13 frames.

These are readings of still frames by the author of the variants.

## Human-authored decisions

The star, its path, size and appearances come from R7. The four treatments come from the operator prompt. The executor chose the checked region around the star, the sampled frames, the random order of the neutral clips and the comparison page. Adrie selected nothing.

## Untested hypotheses

1. The star's movement draws the first glance away from the headline or the face. Compare C with D for movement and A with D for presence.
2. The repeated star helps viewers recognise the December post. Compare B with C at 9–12 s.
3. The accessory alone is enough for recognition, or nobody notices it. A tests this.
4. An object tied to the question serves the story better than the star. The scout uniform and scarf prompt the guess in the captions, and putting on the blazer is the visible action in August. Neither was tested as a motif.

## Possible misleading readings

- A star on a card can look like a rating, award or endorsement, most of all beside "KEPALA SEKOLAH".
- A star only on December can suggest that December is the better, official or later-achieved status, and so imply a promotion. The dates are posting dates. Employment and appointment remain unverified.
- The star resembles a sticker the creator might have added. It is an editorial addition.

A has none of these readings from the drawn star. B removes the uneven marking in the comparison. No variant is declared the winner.

## Requirements for later automatic work

Not implemented here.

- **Object discovery:** return the object, source, frame, position and visible size, and follow it through crop and card movement. A motif that claims to come from an object must start on that object. Report objects missing from a source.
- **Editorial function:** name what the object adds for the viewer, the claim it touches and the likeliest wrong reading. Allow "no motif" as a normal answer. Reject decoration that marks only one side of a comparison without a reason.
- **Contextual style selection:** choose from the story's question and evidence, and record the rejected options. Test on a second story and on one where no object helps, because every choice so far was tuned on Case 001.
- **Iterative revision:** always render a control without the motif, change one thing at a time, lock everything else by pixel comparison as here, and stop after a fixed number of rounds. A technical pass must never count as an editorial pass.

## Limitations

One story, one star design and one layout. Presence, size and placement of the star stay linked. The cuts are silent. No human playback or comprehension result exists. The comparison page is for operators and spoils a first viewing. The neutral names hide the treatment label, but the star itself is visible.

## Reproduce

From a fresh copy of the folder without `frames-*`, with `RENDERER_ROOT` and `HYPERFRAMES_BROWSER_PATH` set to the existing local install and the R7 folder as a sibling:

```text
python make_variants.py
node render.cjs main.jsx A=frames-A B=frames-B C=frames-C D=frames-D
python check_frames.py ../cuts-20261224-r7/full-ObjectStory frames-A frames-B frames-C frames-D frames-check.json
python test_checks.py
python finish.py A        (repeat for B, C and D)
python sheets.py
python measure_accessory.py
python make_review.py
node test_page.cjs
python package.py
```

The scripts are also in the ZIP. The `public` image folder is copied from R7 and is not in the ZIP.

## Next steps

- Reviewer: watch the four neutral clips at normal speed before opening the key, then decide whether the star stays, goes or is replaced.
- Next research step, needing its own plan: choose an object from the frames and evidence, with an answer key written first, a second story and a case where the right answer is no motif.
- Still open: the R5.2 paraphrase test and first-view comprehension.
- Separate operator gates: audience outreach, new capture, provider spend, commit, push, PR, merge and deployment.
