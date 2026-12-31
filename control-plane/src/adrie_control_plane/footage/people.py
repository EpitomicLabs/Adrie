"""The faces a story offers for the names it says (spec 2026-12-31 person cut-outs): one group per
person over all of its files, each with the frames that show them best."""

from __future__ import annotations

import base64
from collections.abc import Sequence
from dataclasses import dataclass, replace

import numpy as np

from adrie_control_plane.domain.people import FaceFrame, StoredFace
from adrie_control_plane.footage.faces import (
    MATCH,
    MIN_SECONDS,
    TOP_K,
    Face,
    encode_template,
    group_faces,
    template,
)

MAX_FACES = 8
#: Each frame costs the server about four seconds of the cut-out model.
MAX_FRAMES = 6
#: The least `Face.quality` of a frame that is shown.
CLEAR = 0.3
#: Two people are told apart at MATCH over many frames; one frame that is shown needs more.
SURE = 0.6
#: A crowd in every shot gives thousands of faces, whose comparison grows with their square.
MAX_SEEN = 2000
#: Two frames closer than this show the same pose.
APART = 2.0
#: Seconds of one file never run into the next file's.
_FILE = 1_000_000


@dataclass(frozen=True)
class SeenIn:
    """The faces of one file of the draft."""

    asset_id: str
    faces: list[Face]
    #: A photo shows its people on purpose, so one is enough.
    still: bool = False
    #: Seconds between two frames that were looked at.
    every: float = 1.0


def likeness(kept: np.ndarray, embedding: np.ndarray) -> float:
    """How well a face matches the person this template was made from."""
    k = min(TOP_K, len(kept))
    return float(np.sort(kept @ embedding)[-k:].mean()) if k else 0.0


def is_person(kept: np.ndarray, embedding: np.ndarray) -> bool:
    return likeness(kept, embedding) >= MATCH


def faces_of_story(files: Sequence[SeenIn], limit: int = MAX_FACES) -> list[StoredFace]:
    """One entry per person who is seen clearly at least once, longest on screen first."""
    faces = [
        replace(face, second=index * _FILE + face.second)
        for index, file in enumerate(files)
        for face in file.faces
    ]
    if len(faces) > MAX_SEEN:
        faces = sorted(faces, key=lambda face: -face.quality)[:MAX_SEEN]
    ranked = []
    for group in group_faces(faces, least=1):
        photos = sum(files[face.second // _FILE].still for face in group.members)
        more = photos * (MIN_SECONDS - 1)
        if group.seconds + more >= MIN_SECONDS and any(f.quality >= CLEAR for f in group.members):
            moments = {face.second for face in group.members}
            seconds = round(sum(files[moment // _FILE].every for moment in moments))
            ranked.append((seconds + more, seconds, group))
    ranked.sort(key=lambda entry: -entry[0])
    found = []
    for face_id, (_, seconds, group) in enumerate(ranked[:limit]):
        best = sorted(group.members, key=lambda face: -face.quality)
        frames: list[Face] = []
        for face in best:
            if (
                len(frames) < MAX_FRAMES
                and face.quality >= CLEAR
                and all(abs(face.second - other.second) >= APART for other in frames)
            ):
                frames.append(face)
        found.append(
            StoredFace(
                face_id=face_id,
                seconds=seconds,
                image="data:image/jpeg;base64," + base64.b64encode(best[0].crop).decode("ascii"),
                template=encode_template(template(group)),
                frames=[
                    FaceFrame(asset_id=files[face.second // _FILE].asset_id, at=face.at)
                    for face in frames
                ],
            )
        )
    return found
