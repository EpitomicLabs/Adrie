"""The faces a story offers for its names (spec 2026-12-31 person cut-outs)."""

from __future__ import annotations

import os
from pathlib import Path

import cv2
import numpy as np
import pytest

from adrie_control_plane.footage import people
from adrie_control_plane.footage.adapters.faces import FaceReader, _quality, crowded
from adrie_control_plane.footage.faces import EMBEDDING_DIM, Face, decode_template
from adrie_control_plane.footage.people import SeenIn, faces_of_story, is_person

FACES = Path(__file__).resolve().parents[1] / "fixtures" / "footage" / "faces"


def _vector(person: int) -> np.ndarray:
    vector = np.zeros(EMBEDDING_DIM, dtype=np.float32)
    vector[person] = 1.0
    return vector


def _seen(person: int, seconds: range, quality: float = 0.6) -> list[Face]:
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


def test_a_long_video_counts_the_seconds_between_its_frames() -> None:
    """Twenty frames of a video looked at every five seconds are more than thirty in a row."""
    files = [
        SeenIn("asset_main", _seen(0, range(0, 100, 5)) + _seen(2, range(0, 10, 5)), every=5.0),
        SeenIn("asset_clip", _seen(1, range(30))),
    ]

    found = faces_of_story(files)

    # Two frames are too few to know a person by, however far apart they are.
    assert [face.seconds for face in found] == [100, 30]
    assert is_person(decode_template(found[0].template), _vector(0))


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
    faces[10] = Face(second=10, embedding=_vector(0), at=10.0, quality=0.9)
    faces[11] = Face(second=11, embedding=_vector(0), at=11.0, quality=0.8)
    faces[15] = Face(second=15, embedding=_vector(0), at=15.0, quality=0.7)

    frames = faces_of_story([SeenIn("asset_main", faces)])[0].frames

    assert [frame.at for frame in frames][:2] == [10.0, 15.0]
    assert 11.0 not in [frame.at for frame in frames]
    assert len(frames) == 6


def test_a_face_beside_another_makes_a_poor_picture() -> None:
    """Of 40 frames with a face within two face heights one gave a clean cut-out, of 77 with
    none within three 17 did (26 people in 16 videos, 2026-12-31)."""
    face = (100.0, 100.0, 40.0, 50.0)

    assert crowded(face, [(190.0, 100.0, 40.0, 50.0)])
    assert not crowded(face, [(210.0, 100.0, 40.0, 50.0), (100.0, 210.0, 40.0, 50.0)])
    assert not crowded(face, [])


def test_only_clear_frames_are_offered_and_nobody_without_one() -> None:
    faint = _seen(1, range(9), quality=0.2)
    mixed = [*_seen(0, range(4), quality=0.2), *_seen(0, range(10, 12), quality=0.8)]

    [found] = faces_of_story([SeenIn("asset_main", faint + mixed)])

    assert found.seconds == 6
    assert [frame.at for frame in found.frames] == [10.0]


def test_at_most_eight_faces_are_offered() -> None:
    crowd = [face for person in range(12) for face in _seen(person, range(3 + person))]

    assert len(faces_of_story([SeenIn("asset_main", crowd)])) == 8


def test_of_a_crowd_the_best_seen_faces_are_compared(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(people, "MAX_SEEN", 5)
    clear, dim = _seen(0, range(0, 5), quality=1.0), _seen(1, range(5, 25), quality=0.5)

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
    assert all(int(face.at) == face.second for face in faces)


@pytest.mark.skipif(not os.environ.get("ADRIE_TEST_FACE_MODELS_DIR"), reason="no local face models")
def test_a_long_video_is_looked_at_from_end_to_end() -> None:
    """The first minutes of a stream may never show its main person alone."""
    reader = FaceReader(Path(os.environ["ADRIE_TEST_FACE_MODELS_DIR"]))
    video = FACES / "main_subject.mp4"
    seconds = max(face.at for face in reader.faces(video)) + 1

    faces, every = reader.across(video, 4)

    moments = sorted({face.at for face in faces})
    assert len(moments) == 4
    assert every == pytest.approx(seconds / 4, abs=0.3)
    assert moments[-1] == pytest.approx(3 * every)
    _, again = reader.frame(video, moments[-1])
    assert max(float(faces[-1].embedding @ face.embedding) for face in again) > 0.99

    whole, step = reader.across(video, 180)
    assert (len(whole), step) == (len(reader.faces(video)), 1.0)


@pytest.mark.parametrize("spoilt", ["dark", "washed out", "blurred"])
def test_a_spoilt_frame_has_no_worth(tmp_path: Path, spoilt: str) -> None:
    import cv2

    reader = FaceReader(Path(os.environ["ADRIE_TEST_FACE_MODELS_DIR"]))
    image, [face] = reader.frame(FACES / "same_person.mp4", 1.0)
    assert image is not None and face.quality >= people.CLEAR
    if spoilt == "blurred":
        image = cv2.GaussianBlur(image, (0, 0), face.box[3] / 25)
    else:
        image = cv2.convertScaleAbs(image, alpha=0.3, beta=0 if spoilt == "dark" else 180)
    cv2.imwrite(str(tmp_path / "spoilt.png"), image)

    [again] = reader.frame(tmp_path / "spoilt.png", 0.0)[1]

    assert again.quality == 0.0


@pytest.mark.parametrize(
    ("low", "middle", "high", "nose", "good"),
    [
        (60, 120, 180, 100.0, True),
        (5, 30, 120, 100.0, False),  # in the dark, with one light on it
        (100, 230, 250, 100.0, False),  # washed out
        (100, 120, 140, 100.0, False),  # a fade
        (60, 120, 180, 118.0, False),  # turned to the side
    ],
)
def test_what_makes_a_frame_worth_showing(
    low: int, middle: int, high: int, nose: float, good: bool
) -> None:
    assert (_worth(low, middle, high, nose) >= people.CLEAR) == good


def _worth(low: int, middle: int, high: int, nose: float = 100.0) -> float:
    drawn = np.random.default_rng(1).choice([low, middle, high], (200, 200), p=[0.4, 0.2, 0.4])
    frame = np.repeat(drawn[..., None], 3, axis=2).astype(np.uint8)
    face = [40, 40, 120, 130, 80, 80, 120, 80, nose, 105, 85, 140, 115, 140, 0.9]
    return _quality(np.array(face, dtype=np.float32), frame)


@pytest.mark.parametrize(
    ("soft", "tall", "good"), [(0, 130, True), (0, 70, False), (3, 130, False)]
)
def test_a_face_that_would_look_blurred_in_the_video_is_not_shown(
    soft: float, tall: int, good: bool
) -> None:
    drawn = np.random.default_rng(1).choice([30, 120, 210], (200, 200), p=[0.4, 0.2, 0.4])
    frame = np.repeat(drawn[..., None], 3, axis=2).astype(np.uint8)
    if soft:
        wide = cv2.resize(frame[:40, :40], (200, 200), interpolation=cv2.INTER_NEAREST)
        frame = cv2.GaussianBlur(wide, (0, 0), soft)
    face = [40, 40, tall - 10, tall, 80, 80, 120, 80, 100.0, 105, 85, 140, 115, 140, 0.9]

    assert (_quality(np.array(face, dtype=np.float32), frame) > 0) == good


def test_a_frame_without_anything_dark_goes_after_the_others() -> None:
    """The next picture already lies over it, or the face is brightly lit in every frame."""
    assert people.CLEAR <= _worth(80, 130, 200) < 0.6 * _worth(60, 130, 200)


def test_a_frame_where_two_stand_close_is_worth_less(tmp_path: Path) -> None:
    import cv2

    reader = FaceReader(Path(os.environ["ADRIE_TEST_FACE_MODELS_DIR"]))
    image, [alone] = reader.frame(FACES / "same_person.mp4", 1.0)
    cv2.imwrite(str(tmp_path / "two.png"), np.hstack([image, image]))

    pair = reader.frame(tmp_path / "two.png", 0.0)[1]

    assert len(pair) == 2 and max(face.quality for face in pair) < 0.6 * alone.quality
