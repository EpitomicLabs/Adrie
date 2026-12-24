# Case 001 — What is your role at school?

[Roadmap](ROADMAP.md) · 2026-12-24 · Local baseline 4f901fea

**Two earlier matching posts found.** The [Folkative carousel](https://www.instagram.com/p/DhNarQlkwc5/) dated 2026-12-21 credits [@angellsimanullang](https://www.tiktok.com/@angellsimanullang). Following operator approval, manual inspection of the public TikTok creator embed and post metadata located the candidates. Local Adrie performed caption extraction from the supplied body and visual matching. No signed-in search or automatic end-to-end run. Dates below use each post's createTime converted to Jakarta time. Earlier matches do not prove first publication or employment.

- [August 1 video](https://www.tiktok.com/@angellsimanullang/video/7669060856952540423), 20:53 WIB. The 576 × 1024 rendition lasts 17.70 s. Item 5 matches it. At 1 fps all 18 row maxima in the Adrie ORB matrix are on the diagonal, from 516 to 671 inliers. Jacket and collar actions align. The education message predates the December repost by months. Do not present it as a response to going viral in December.
- [December 15 photo post](https://www.tiktok.com/@angellsimanullang/photo/7719494110729489665), 18:39 WIB. Compared the four Folkative stills against the four creator photos resized to 300 × 300. Items 2, 3 and 4 match photos 1, 2 and 3 respectively (654, 176 and 45 inliers, every competing score at most 8). Item 1 is a publisher collage, with no whole-image match. Do not reproduce personal records.

## Inventory and source boundaries

Public Instagram embed inspected manually. Four stills precede one 720 × 720 video with a vertical inset, 531 frames at 30 fps. No audio track in this rendition. The original audio is unknown. Do not assume that all five items came from one upload.

| Item | Visible information | Editorial use |
| --- | --- | --- |
| 1 | Folkative headline and collage | Exclude from opening because it gives away the answer. |
| 2 | Scout uniform, question about position, then an answer in the same image | Show the question alone at first by reframing. Avoid implying a real recorded interview. |
| 3 | Portrait and displayed role on a screenshot | Attribute to the post. Show only the role if used. Omit personal record details. |
| 4 | Filtered portrait | Omit unless it adds a specific point. |
| 5 | A person puts on a dark blazer over a red top. Text discusses a school role, rural education and an aspiration. | The wardrobe action links two portraits. It cannot verify the appointment, age, or school conditions. |

## Local Adrie observations

[Credit parsing](../../control-plane/src/adrie_control_plane/attribution/credit.py) on the caption body including the bracketed via line returned `explicit_credit = ('angellsimanullang', 'tiktok')` and `has_third_party_credit = True` for owner folkative. Passing the entire Open Graph description with surrounding punctuation initially failed. Extract the caption body before testing. Adrie sampled 18 frames with FfmpegFrameSource at 1 fps. RapidOcrReader on sample zero garbled small text. Read the original frame before using the wording. This was a local module experiment, not a complete service run.

[OrbMatcher](../../control-plane/src/adrie_control_plane/attribution/adapters/visual.py) with step 1, 25 inliers as the experimental threshold. For each sampled frame count its best match. The controlled crop is derived from the repost itself. Stills were resized to 300 × 300. The following controls are separate from the independent comparison above.

| Candidate | Full repost frames | Both sides center-cropped, upper 24% excluded |
| --- | --- | --- |
| Same frames cropped to central 18/32 width | 18/18 | 18/18 |
| Item 4 still | 0/18 | 0/18 |
| Item 5 static poster alone | 18/18 (199–267 inliers) | 0/18 (0–17 inliers) |

The second run changes both geometry and text coverage, and compares identical crops in the positive control. It does not isolate the role of text or validate a production fix. A still can match many frames without showing any progression. This does not establish that the full [attribution service](../../control-plane/src/adrie_control_plane/attribution/service.py) accepted a false source.

Repeating the first column or reversing the columns of the real comparison matrix still yielded 18/18 above threshold. Counting forward moves between consecutive best indices gave 17/17 for the real sequence and 0/17 for both controls. These are simulated control sequences. Before adopting any threshold, test trims, variable speeds, repeated shots, still-heavy clips and unrelated lookalikes.

## Paper edit for a fresh viewer

Provisional 16-second 9:16 treatment. The public post is the source of each claim, not independent proof. No rendered output.

| Seconds | Image | Viewer task |
| --- | --- | --- |
| 0–3 | Item 2, hide the answer. Ask about the position at school. | Form a first impression from the uniform. |
| 3–6 | Item 5, jacket action marked as August archive. Keep the text that spoils the reveal out of this illustrative crop. | Connect two appearances of the subject. Avoid suggesting a recorded promotion. |
| 6–9 | Reveal the role from item 2, then a tightly cropped role label from item 3 with attribution. | Resolve the question. |
| 9–16 | Return to item 5. Explicitly date the earlier statement to August and paraphrase the concern about students in villages. | Give the viewer a reason to remember more than age. Avoid unrelated school footage. |

Compare with an answer-first edit using the same words, duration and images. Ask first-time viewers what the role is, what concern was expressed and which claims the images independently establish. Do not optimize surprise at the expense of comprehension.

**Answer-first control.** Use the same first nine seconds of narration, immediately show the full question and answer in item 2, then the same dated jacket insert and role label. Keep the last seven seconds identical. The control offers immediate clarity. The delayed version tests curiosity but risks suggesting a promotion between the two outfits. If the archive date cannot remain legible, omit the early jacket insert in both and hold the December portrait. Never fill the gap with a fabricated school scene. Both edits remain unrendered.
