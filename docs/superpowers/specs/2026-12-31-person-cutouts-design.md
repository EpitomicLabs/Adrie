# Show the person when the voice names them

Date: 2026-12-31. Size: a project. Item 5 of the roadmap branch of 2026-12-31. The operator compared two versions of one stream story that differ only in this and chose the one with cut-outs.
Not approved yet, nothing built.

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

- **A cut-out when one is clean, else a framed photo.** Clean means one silhouette that holds the chosen face and no other person. The framed photo is a square around the face and shoulders with the same entrance, so touching people never block the feature. The reference uses both.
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
| Picture maker | cut-out or framed photo as a PNG | BiRefNet through `onnxruntime`, both new only as a model file |
| Placement | puts the clips at the spoken names | word times of the voice, `moves` of a clip |

A failure in any part leaves the video as it is today and is logged. The feature is a switch of the style, on in Style A and off in Style B until it has an example.

## Way back

Switch the style value off. Stored fields the older version does not know must be left out while empty, and the rollback clean-up is written and rehearsed before the deploy, as for the source credit.

## My calls, to check while reading

- The operator confirms each face. It is one more look, and it is the only way measured so far that cannot show the wrong person by itself.
- The framed photo as the second choice, instead of a heavier tool that separates touching people. SAM 2.1 (Apache 2.0) could do that later; it was not tried.
- No name label next to the picture, because the caption already shows the name at that moment.
