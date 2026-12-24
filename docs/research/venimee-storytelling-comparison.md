# How a short connects a topic to objects

Adrie research, 2026-12-24. Read alongside the [first Reel study](venimee-short-editing-study.md) and [preference study](video-editing-taste.md). This is an observational comparison and a proposed offline experiment. It changes no approved design.

## Finding

The object that carries a story can change jobs. A worn sole starts as a puzzle, a steps panel offers scale, a fictional journey exaggerates that scale, and returning to the person restores the thread. A recurring toy can carry the opposite rhythm. It makes the same relationship recognizable after several changes of location. Choose the next image by what the viewer still needs to understand.

## Evidence and limits

Seven public Instagram renditions were decoded at 30 fps. Grayscale-like green channel differences nominated visual changes, with additional samples at intervals of at most about 1.5 seconds inside segments. Contact sheets and selected larger frames were reviewed against visible captions. Times below are sample positions, not frame-accurate edit boundaries. The earlier 10.10 s reference used a separate frame analysis. No full speech transcription, listening study, source authentication, audience retention or causal inference. A displayed post establishes what the edit shows. It does not establish the underlying event. In particular, do not turn a memorial framing or an accusation into a verified report.

| Reel and decoded frames | Visible sequence at sampled seconds | Interpretation to test | What would break it |
| --- | --- | --- | --- |
| [Punch](https://www.instagram.com/p/Dg4j8NVDoz4/) · 1,514 | 0.2 toy and monkey, 6.2–7.3 color drains, 16.6 dated post, 25.2 post on footage, 41.6 flowers, 43.9–49.3 toy again | Reintroduce the same recognizable object after the chronology. The object now evokes the relationship. | Substitute an unrelated animal or add an ironic reaction over the closing hold. |
| [Cosplay and online replies](https://www.instagram.com/p/De_ikZxAqB8/) · 1,398 | 2.9 street, 5.4 costume, 7.1–9.5 fictional characters, 14.6 post, 17.6–34.5 reply examples with yellow captions, 39.3–45.9 layered examples | Move from an incident to a shared cultural reference, then let the replies become the subject. | Use an anonymous reaction as if it documents who attended. |
| [Planet comment](https://www.instagram.com/p/DcvWDu1lqfj/) · 1,398 | 2.9 child and exhibit, 14.6 account overlay, 15.6–19.9 planet then Sun behind text, 24.1 reply counter, 25.5–31.1 scrolling and loading, 38.0–45.3 child again | The interface changes the question from what was said to how much response it drew. The opening subject returns. | A generic space montage hides the social consequence. A comment can be wrong. |
| [Worn shoes](https://www.instagram.com/p/DcdUdNnFaFR/) · 964 | 0.2 speaker, 6.3 sole, 8.7 post, 14.8 illustrative insert, 19.2 steps panel, 21.7 walking figure, 25.0 fictional traveler, 27.9 speaker | Move from physical trace to scale to hyperbole, then back. | Cut straight from sole to the fictional character without a shared idea. The steps panel alone cannot establish causation. |
| [Evacuation story](https://www.instagram.com/p/DbnPzklj9KQ/) · 1,012 | 0.2 portrait, 2.5 map, 6.8 report, 10.4 portrait returns, 15.5 building, 18.8 phone, 20.4–22.1 register, cash and safe, 23.1 two figures, 29.2 interview | Narrow a large event to a person and diagram a reported instruction. Moving money makes direction legible. | Unmarked reconstruction can imply footage exists or assign blame. Keep attribution with the claim. |
| [Meal debate](https://www.instagram.com/p/DaSRmezCCRW/) · 1,264 | 7.5 speaker, 10.0 meal, 11.7 money, 15.7 second speaker, 20.5–22.2 children traveling, 23.0 speaker, 26.6–29.8 reply, 31–35 reaction | Illustrate a premise between two parts of the same argument. Return to the speaker so the viewer can track attribution. | Unverified illustrative children presented as actual participants, or a reaction before the reply is intelligible. |
| [CEO meme](https://www.instagram.com/p/DaFZmwiAY7s/) · 1,811 | 6.3–8.3 rapid literal object list, 10.3 title, 19.1–27.1 accumulating meme examples, 28.5–37.8 post details, 40.2–44.5 performance and enlarged letters, 49.9–59.7 live encounter | Explain an internet label through examples and bring it into a real encounter. Several inserts serve rhythm or wordplay alone. | Treating a running joke as a verified professional title. |
| [Double meaning](https://www.instagram.com/p/Dg7IsN2DcAR/) · 303 | 0 headline, 2.13 reaction, 3.83 meeting, 5.40 carpet, 7.67–10.10 caption-free motion | Preserve the visible action that resolves the ambiguous word. | Explaining it early or cutting before movement. |

## Where this fits in Adrie

The [context prompt](../../control-plane/src/adrie_control_plane/footage/context.py#L36) already captures jokes and related events, and restricts generic retrieval. The [planner prompt](../../control-plane/src/adrie_control_plane/assembly/adapters/planner_model.py#L37) chooses base shots and optional cards by phrase, prioritizes soundbites, and requires direct depiction for outside events. These are valuable safeguards. The [style spec](../superpowers/specs/2026-12-08-style-harness-design.md) leaves timing and audio with the host. A proposed experiment sits before phrase assignment. Do not relax factual matching globally or implement editorial sequencing inside a transition.

For each turn of the story, write one sentence answering each question:

1. What does the viewer know now and what question remains?
2. What does the next image add? State the relationship using a verb. If it only repeats the noun, consider holding the current shot.
3. Is it a documented observation, attributed statement, illustration, analogy or reaction? What could a viewer mistakenly believe? Keep source attribution visible and distinguish illustrations.
4. Which visible detail must survive the crop, how long must it remain legible, and what action ends the shot?
5. Where do we return after the detour? If no asset meets the conditions, keep the source, shorten the claim or skip the detour.

### Worked transfer to an unrelated, hypothetical short

A library repairs the same book again and again. Start with a close-up of the repaired spine. Let the viewer wonder why this particular book wears out. Show the copy identifier and its documented lending history if available, hiding patron details. Illustrate repeated borrowing with a diagram only if it clarifies scale. Return to that same spine as the librarian hands the book to another reader. The repair now suggests use and care. Without a verified record, omit the popularity claim and follow the repair process instead. A generic library exterior supplies location but cannot answer the central question.

### Offline comparison

Keep narration, runtime, available assets, mix and typography fixed. Compare current phrase selection to the proposed sequence. Make a third version removing just the disputed bridge while preserving duration. Assign first-time viewers different versions before any replay. Record their unaided summary, whose claim it was, what the insert meant, which part was confusing, and any invented inference. Then compare publication preference in randomized order. A prettier version that introduces a false attribution fails. Test the shoe and toy cases separately so a system cannot win by always adding cutaways. Include a case with no supporting material and require abstention. No results have been collected.
