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
MAX_FRAMES = 8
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


def is_person(kept: np.ndarray, embedding: np.ndarray) -> bool:
    """Whether a face belongs to the person this template was made from."""
    k = min(TOP_K, len(kept))
    return bool(k) and float(np.sort(kept @ embedding)[-k:].mean()) >= MATCH


def faces_of_story(files: Sequence[SeenIn], limit: int = MAX_FACES) -> list[StoredFace]:
    """One entry per person, longest on screen first."""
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
        weight = group.seconds - photos + photos * MIN_SECONDS
        if weight >= MIN_SECONDS:
            ranked.append((weight, group))
    ranked.sort(key=lambda entry: -entry[0])
    found = []
    for face_id, (_, group) in enumerate(ranked[:limit]):
        best = sorted(group.members, key=lambda face: -face.quality)
        frames: list[Face] = []
        for face in best:
            if len(frames) < MAX_FRAMES and all(
                abs(face.second - other.second) >= APART for other in frames
            ):
                frames.append(face)
        found.append(
            StoredFace(
                face_id=face_id,
                seconds=group.seconds,
                image="data:image/jpeg;base64," + base64.b64encode(best[0].crop).decode("ascii"),
                template=encode_template(template(group)),
                frames=[
                    FaceFrame(asset_id=files[face.second // _FILE].asset_id, at=face.at)
                    for face in frames
                ],
            )
        )
    return found
