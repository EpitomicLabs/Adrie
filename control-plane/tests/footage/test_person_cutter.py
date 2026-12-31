"""One person cut out of a frame, or a framed photo, or nothing (spec 2026-12-31)."""

from __future__ import annotations

import os
from pathlib import Path

import cv2
import numpy as np
import pytest

from adrie_control_plane.footage.adapters.faces import FaceReader
from adrie_control_plane.footage.adapters.person_cutter import (
    CANVAS,
    PersonCutter,
    Sitting,
    is_clean,
)

FACES = Path(__file__).resolve().parents[1] / "fixtures" / "footage" / "faces"
FACE = (90.0, 40.0, 40.0, 50.0)


def _body(width: int = 220, height: int = 260) -> np.ndarray:
    """A head and shoulders around FACE, as a mask of the crop."""
    mask = np.zeros((height, width), dtype=np.uint8)
    cv2.ellipse(mask, (110, 65), (28, 38), 0, 0, 360, 1, -1)
    cv2.rectangle(mask, (60, 98), (160, height), 1, -1)
    return mask.astype(bool)


def test_a_whole_person_is_clean() -> None:
    assert is_clean(0.95, _body(), FACE, [])


def test_a_mask_the_model_doubts_is_not_clean() -> None:
    assert not is_clean(0.8, _body(), FACE, [])


def test_a_mask_that_holds_another_face_is_not_clean() -> None:
    both = _body().astype(np.uint8)
    cv2.ellipse(both, (180, 70), (24, 34), 0, 0, 360, 1, -1)
    both[95:130, 150:200] = 1  # one silhouette, two heads

    assert not is_clean(0.95, both.astype(bool), FACE, [(160.0, 45.0, 40.0, 50.0)])


def test_a_person_cut_by_the_side_of_the_picture_is_not_clean() -> None:
    mask = _body()
    mask[120:, :60] = True

    assert not is_clean(0.95, mask, FACE, [])


def test_a_head_cut_by_the_top_of_the_picture_is_not_clean() -> None:
    mask = _body()
    mask[:40, 85:135] = True

    assert not is_clean(0.95, mask, FACE, [])


def test_a_head_without_shoulders_is_not_clean() -> None:
    mask = _body()
    mask[104:] = False

    assert not is_clean(0.95, mask, FACE, [])


def test_a_mask_in_pieces_is_not_clean() -> None:
    mask = _body()
    mask[200:250, 175:215] = True

    assert not is_clean(0.95, mask, FACE, [])


def _models(name: str) -> Path:
    value = os.environ.get(name)
    if not value or not Path(value).is_dir():
        pytest.fail(f"{name} must point to the fetched models")
    return Path(value)


def _sitting(at: float) -> Sitting:
    reader = FaceReader(_models("ADRIE_TEST_FACE_MODELS_DIR"))
    frame, faces = reader.frame(FACES / "other_person.mp4", at)
    [face] = faces
    return Sitting(frame, face.box, [])


@pytest.fixture(scope="module")
def sitting() -> Sitting:
    return _sitting(0.0)


def _alpha(png: bytes) -> np.ndarray:
    picture = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_UNCHANGED)
    assert picture.shape == (CANVAS[1], CANVAS[0], 4)
    return picture[..., 3]


def test_a_person_stands_free_in_the_middle_of_a_transparent_canvas(sitting: Sitting) -> None:
    cutter = PersonCutter(_models("ADRIE_TEST_CUTOUT_MODELS_DIR"))

    # At 2.0 s the side of the picture cuts the person off, so the next frame is taken.
    assert cutter._cut(_sitting(2.0)) is None
    made = cutter.picture([_sitting(2.0), sitting])

    assert made is not None and not made.framed
    alpha = _alpha(made.png)
    assert alpha[CANVAS[1] // 2, CANVAS[0] // 2] > 250
    assert alpha[0].max() == 0 and alpha[:, 0].max() == 0
    rows = np.flatnonzero((alpha > 250).any(axis=1))
    assert 560 <= rows[-1] - rows[0] <= 590


def test_without_the_model_the_person_is_shown_as_a_framed_photo(sitting: Sitting) -> None:
    made = PersonCutter(Path("/nonexistent")).picture([sitting])

    assert made is not None and made.framed
    alpha = _alpha(made.png)
    solid = np.argwhere(alpha > 250)
    (top, left), (bottom, right) = solid.min(axis=0), solid.max(axis=0)
    assert abs((bottom - top) - (right - left)) <= 2


def test_a_photo_with_another_face_in_it_shows_nobody(sitting: Sitting) -> None:
    x, y, w, h = sitting.face
    crowded = Sitting(sitting.image, sitting.face, [(x + w, y, w, h)])

    assert PersonCutter(Path("/nonexistent")).picture([crowded]) is None


def test_a_photo_holds_the_shoulders_and_not_the_neighbour() -> None:
    """The neighbour's face lies outside the square, and so do their hair and clothes."""
    image = np.full((720, 1280, 3), 90, dtype=np.uint8)
    image[:, 770:] = (0, 0, 255)
    face, neighbour = (580.0, 260.0, 100.0, 120.0), (800.0, 260.0, 100.0, 120.0)

    made = PersonCutter(Path("/nonexistent")).picture([Sitting(image, face, [neighbour])])

    assert made is not None and made.framed
    shown = cv2.imdecode(np.frombuffer(made.png, np.uint8), cv2.IMREAD_UNCHANGED)
    assert not ((shown[..., 2] > 200) & (shown[..., 1] < 60) & (shown[..., 3] > 250)).any()


def test_no_frame_makes_no_picture() -> None:
    assert PersonCutter(Path("/nonexistent")).picture([]) is None
