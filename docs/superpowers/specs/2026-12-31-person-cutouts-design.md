# Show the person when the voice names them

Date: 2026-12-31. Size: a project. Item 5 of the roadmap branch of 2026-12-31. The operator compared two versions of one stream story that differ only in this and chose the one with cut-outs.
Approved by the operator on 2026-12-31, to be built up to a local commit. What changed while building is at the end.

## Why

- A viewer who hears a name does not know whom of the people on screen it means.
- The reference does it: two raters apart found 16 and 11 entrances of a person, thing or photo in eight Venimee videos. Both counted eight cut-outs; the rest are framed photos.
- It fits often enough: in 12 of 29 stored stories with a script, the script names at least one of the people the run lists (nine name one, three name two).

## Goals

- When the voice says a name, that person appears within a few frames, the way the chosen version shows it.
- **The right person, or nobody.** A wrong face under a name is worse than none.
- No extra step for a story that names nobody.

## Not goals

- Recognising people by their faces against any outside source.
- A picture for every name: about half of the people the reference names get none.
- Objects, drawn bodies and collages.

## What was measured

- **Who is who is not solved today.** The picture planner names the two people longest on screen in the order the run's card lists them (`planner_service.py::_on_screen`). That is a guess. It is a hint for the planner and must not decide a face shown under a name.
- **Cutting out works, separating people does not.** On 12 frames of the stream BiRefNet (light version, MIT licence) gave clean edges, but only about five held one clean person, always the same one. The two people the story names always touched somebody. In the chosen version that was cleaned by hand. One video only, judged by eye.
- **Cost:** 7 seconds per picture on the development laptop's processor, no paid call. Time and memory on the VPS were not measured. That comes first in the plan.

## Approaches

1. **The operator says who is who, Adrie does the rest (chosen).** One look per story, and only when the script names somebody.
2. Read it from the speech: "I am ...", "Who is ...?" with a raised hand. No step for the operator, but it rests on one video, and an error shows the wrong face. Good later as a filled-in suggestion.
3. Trust the present order. No work, and wrong whenever the first name listed is not the one longest on screen.

## What the operator sees

In Studio, beside the script that waits for approval, one row per name the script says:

```
People in this story
  [face] [face] [face]   Name one -> choose a face, or "No picture"
  [face] [face] [face]   Name two -> choose a face, or "No picture"
```

- The faces come from the run's own videos and photos, grouped as the subject chooser already does.
- Nothing chosen means nothing shown. The script can be approved without choosing.
- **A private person who is only accused gets no row**, and neither does anyone the story describes as a child. The house rule is initials, so a face would undo it.

## What appears in the video

- **A cut-out when one is clean, else a framed photo.** Clean means one silhouette that holds the chosen face and no other person. The framed photo is a square around the face and shoulders with the same entrance. The reference uses both.
- **Entrance:** seven frames at 0.85, 1.01, 1.03, 0.90, 0.94, 0.98 and 1.00 of its size, then a slow push to 1.02. Soft dark shadow, no outline.
- **Timing:** in on the frame the name starts, out on the next cut of the picture, but not before 30 frames.
- **Place:** the upper third, where a wide picture leaves only the blurred background. Two names in one sentence stand side by side. With a picture that fills the frame there is no free place, so nothing is shown there.
- **How often:** the first time a name is said, and again only in another part of the story.
- It is an ordinary clip on its own track, so the operator can move, trim or delete it.

## Parts

| Part | Does | Reuses |
|---|---|---|
| Faces of the story | groups faces with their best pictures | `footage/faces.py` |
| Choice | stores name to face for one draft | the materials of the draft |
| Picture maker | cut-out or framed photo as a PNG | SAM 2.1 small through `onnxruntime`, new only as a model file |
| Placement | puts the clips at the spoken names | word times of the voice, `moves` of a clip |

A failure in any part leaves the video as it is today and is logged. The feature is a switch of the style, on in Style A and off in Style B until it has an example.

## Way back

Switch the style value off. Stored fields the older version does not know must be left out while empty, and the rollback clean-up is written and rehearsed before the deploy, as for the source credit.

## My calls, to check while reading

- The operator confirms each face. It is one more look, and it is the only way measured so far that cannot show the wrong person by itself.
- The framed photo as the second choice, instead of a heavier tool that separates touching people. SAM 2.1 (Apache 2.0) could do that later; it was not tried.
- No name label next to the picture, because the caption already shows the name at that moment.

## What changed while building

- **SAM 2.1 small instead of BiRefNet.** On the server BiRefNet needed 5.5 to 6.8 GB and was stopped at a limit of 6 GB. SAM 2.1 small (Apache 2.0, 185 MB) peaks at 1.3 GB and takes 2.9 to 3.9 seconds per picture with two processors. It is also told where the other faces are, which BiRefNet cannot be.
- **The first pictures were not good enough.** A blind judge would have shown 13 of 99, taken from videos the rules had never seen, and saw somebody else in 37. The rules below replace the first ones. The numbers of every test are in the change log.
- **Who else is in the picture is now known.** D-FINE small (Apache 2.0, 42 MB) finds every person in the frame, also those seen from behind, and SAM draws their outlines. The face reader alone knows only people with a visible face.
- **The framed photo** is the widest square of 1.5 to 2.2 face heights around the face in which nobody else is seen, and it shows the frame as it is. Blurring what lies behind the person was tried in between: it also blurred the phone, the microphone and the stranger's hat in front of them, which looked like a bite out of the face.
- **A cut-out is clean** when all of this holds: the model is at least 0.94 sure and knows the outline; it is one shape around the chosen face with both shoulders, solid under the chin and at its lower edge; no side is cut straight and no narrow slit runs through the body; no words lie on it; nobody else stands against it. A microphone before the neck therefore makes a photo, because the cut would leave a hole.
- **Nobody instead of a poor picture.** A face that is dark, washed out, turned away, too small or too soft for the size the video shows it, or not surely this person's, is not used, and neither is one that an editor's words or the straight edge of another picture cross. The same holds for a person whom the edge of a small picture cuts off, as in a screenshot of a video call. Without the models there is no picture at all.
- **A video is looked at from end to end**, 180 frames of the main video and 60 of a clip, further apart in a longer one. The first version read only the first 180 and 60 seconds, and in a stream of 13 minutes the main person never stood alone there. The seconds on the card count the time between the frames.
- **Up to six frames per person** are tried, the clearest first. A frame that looks like a fade goes after the others.
- **The card shows the very picture of the video**, 80 pixels wide, and lists only people who have one. When the script names somebody and nobody has one, the card says so. SAM and the reading of words therefore run while the script is written, in the queue of the faces.
- **Faces are read while the script is written**, on a queue of their own (`adrie-narration-faces`), so an approval, a cancel or another story's run never waits for them. The card says so while it lasts, and the reading stops at the next file once the script is approved.
- **The first faces stay.** A choice is a place in their list, so a repeated reading must not change it under a name.
- **Every other name in the story is known as blocked**, also those of accused people, children and companies. A word that two names share shows nobody.
- **A sentence that accuses somebody shows nobody in it**, whatever the run knew of them.
- **Children:** an age under 18 or "underage" anywhere in what the run wrote is enough, and of a victim the whole description counts. A name the script itself tells as a child's is not asked about. On 66 stored people and 135 spoken names these stricter rules changed nothing.
- **A spoken word that fits two names is nobody's**, also when one name only ends like the other.
- **The number of chosen pictures stands beside the approval**, because a long script hides the faces below it.
- **Way back:** `scripts/ops/person-cutouts-rollback.sql`. The version before reads a draft with people in it as it is, and refuses a saved style with the new value until the script has run. A narration that waits for approval must be finished or cancelled first.
