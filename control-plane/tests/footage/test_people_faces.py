"""The faces a story offers for its names (spec 2026-12-31 person cut-outs)."""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pytest

from adrie_control_plane.footage import people
from adrie_control_plane.footage.adapters.faces import FaceReader, crowded
from adrie_control_plane.footage.faces import EMBEDDING_DIM, Face, decode_template
from adrie_control_plane.footage.people import SeenIn, faces_of_story, is_person

FACES = Path(__file__).resolve().parents[1] / "fixtures" / "footage" / "faces"


def _vector(person: int) -> np.ndarray:
    vector = np.zeros(EMBEDDING_DIM, dtype=np.float32)
    vector[person] = 1.0
    return vector


def _seen(person: int, seconds: range, quality: float = 1.0) -> list[Face]:
    return [
        Face(second=s, embedding=_vector(person), crop=b"jpg", at=float(s), quality=quality)
        for s in seconds
    ]


def test_faces_are_offered_longest_on_screen_first_and_strangers_are_left_out() -> None:
    main = SeenIn("asset_main", _seen(0, range(4)) + _seen(1, range(9)) + _seen(2, range(2)))

    found = faces_of_story([main])

    assert [(face.face_id, face.seconds) for face in found] == [(0, 9), (1, 4)]
    assert found[0].image == "data:image/jpeg;base64,anBn"
    assert is_person(decode_template(found[0].template), _vector(1))
    assert not is_person(decode_template(found[0].template), _vector(0))


def test_the_same_second_of_two_files_counts_twice() -> None:
    files = [SeenIn("asset_a", _seen(0, range(2))), SeenIn("asset_b", _seen(0, range(2)))]

    assert [face.seconds for face in faces_of_story(files)] == [4]


def test_one_photo_of_a_person_is_enough() -> None:
    files = [
        SeenIn("asset_main", _seen(0, range(5))),
        SeenIn("asset_photo", _seen(1, range(1)), still=True),
    ]

    found = faces_of_story(files)

    assert [face.seconds for face in found] == [5, 1]
    assert [(frame.asset_id, frame.at) for frame in found[1].frames] == [("asset_photo", 0.0)]


def test_the_best_frames_come_first_and_not_all_from_one_moment() -> None:
    faces = _seen(0, range(20))
    faces[10] = Face(second=10, embedding=_vector(0), at=10.0, quality=9.0)
    faces[11] = Face(second=11, embedding=_vector(0), at=11.0, quality=8.0)
    faces[15] = Face(second=15, embedding=_vector(0), at=15.0, quality=7.0)

    frames = faces_of_story([SeenIn("asset_main", faces)])[0].frames

    assert [frame.at for frame in frames][:2] == [10.0, 15.0]
    assert 11.0 not in [frame.at for frame in frames]
    assert len(frames) == 8


def test_a_face_beside_another_makes_a_poor_picture() -> None:
    """Of 40 frames with a face within two face heights one gave a clean cut-out, of 77 with
    none within three 17 did (26 people in 16 videos, 2026-12-31)."""
    face = (100.0, 100.0, 40.0, 50.0)

    assert crowded(face, [(190.0, 100.0, 40.0, 50.0)])
    assert not crowded(face, [(210.0, 100.0, 40.0, 50.0), (100.0, 210.0, 40.0, 50.0)])
    assert not crowded(face, [])


def test_at_most_eight_faces_are_offered() -> None:
    crowd = [face for person in range(12) for face in _seen(person, range(3 + person))]

    assert len(faces_of_story([SeenIn("asset_main", crowd)])) == 8


def test_of_a_crowd_the_best_seen_faces_are_compared(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(people, "MAX_SEEN", 5)
    clear, dim = _seen(0, range(0, 5), quality=9.0), _seen(1, range(5, 25))

    [found] = faces_of_story([SeenIn("asset_main", [*dim, *clear])])

    assert found.seconds == 5


def test_no_face_offers_nothing() -> None:
    assert faces_of_story([SeenIn("asset_main", [])]) == []


def test_the_reader_tells_when_and_how_well_a_face_is_seen() -> None:
    value = os.environ.get("ADRIE_TEST_FACE_MODELS_DIR")
    if not value or not Path(value).is_dir():
        pytest.fail("ADRIE_TEST_FACE_MODELS_DIR must point to the fetched face models")

    faces = FaceReader(Path(value)).faces(FACES / "main_subject.mp4")

    assert [face.at for face in faces] == sorted(face.at for face in faces)
    assert all(int(face.at) == face.second and face.quality > 0 for face in faces)
