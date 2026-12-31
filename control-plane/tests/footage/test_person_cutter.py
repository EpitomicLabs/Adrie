"""One person cut out of a frame, or a photo of them alone, or nothing (spec 2026-12-31)."""

from __future__ import annotations

import os
from pathlib import Path

import cv2
import numpy as np
import pytest

from adrie_control_plane.attribution.matching import TextBox
from adrie_control_plane.footage.adapters.faces import FaceReader
from adrie_control_plane.footage.adapters.person_cutter import (
    CANVAS,
    PersonCutter,
    Sitting,
    _apart,
    is_clean,
    limits,
)

FACES = Path(__file__).resolve().parents[1] / "fixtures" / "footage" / "faces"
FACE = (90.0, 40.0, 40.0, 50.0)


def _body(width: int = 220, height: int = 220) -> np.ndarray:
    """A head and shoulders around FACE, as a mask of the crop."""
    mask = np.zeros((height, width), dtype=np.uint8)
    cv2.ellipse(mask, (110, 65), (28, 38), 0, 0, 360, 1, -1)
    # Arms are never as straight as the edge of a picture.
    out = (height - 98) // 8
    sides = np.array([(60, 98), (160, 98), (160 + out, height), (60 - out, height)])
    cv2.fillPoly(mask, [sides], 1)
    return mask.astype(bool)


def test_a_whole_person_is_clean() -> None:
    assert is_clean(_body(), FACE, [])


def test_a_mask_that_holds_another_face_is_not_clean() -> None:
    both = _body().astype(np.uint8)
    cv2.ellipse(both, (180, 70), (24, 34), 0, 0, 360, 1, -1)
    both[95:130, 150:200] = 1  # one silhouette, two heads

    assert not is_clean(both.astype(bool), FACE, [(160.0, 45.0, 40.0, 50.0)])


def test_a_person_cut_by_the_side_of_the_picture_is_not_clean() -> None:
    mask = _body()
    mask[120:, :60] = True

    assert not is_clean(mask, FACE, [])


def test_a_head_cut_by_the_top_of_the_picture_is_not_clean() -> None:
    mask = _body()
    mask[:40, 85:135] = True

    assert not is_clean(mask, FACE, [])


def test_a_head_without_shoulders_is_not_clean() -> None:
    mask = _body()
    mask[104:] = False

    assert not is_clean(mask, FACE, [])


def test_a_mask_in_pieces_is_not_clean() -> None:
    mask = _body()
    mask[160:210, 185:215] = True

    assert not is_clean(mask, FACE, [])


def test_a_chest_hidden_by_what_stands_before_it_is_not_clean() -> None:
    mask = _body()
    mask[125:145, :110] = False

    assert not is_clean(mask, FACE, [])


def test_a_body_hidden_at_its_foot_is_not_clean() -> None:
    """What stands before a person leaves a ragged end that would float over the video."""
    mask = _body()
    mask[205:, 95:125] = False

    assert not is_clean(mask, FACE, [])


def test_a_body_slit_by_a_pole_before_it_is_not_clean() -> None:
    slit, arm = _body(), _body()
    slit[100:200, 74:79] = False
    arm[120:200, 70:90] = False  # the gap between an arm and the body is wider

    assert not is_clean(slit, FACE, [])
    assert is_clean(arm, FACE, [])


def test_a_person_without_shoulders_is_not_clean() -> None:
    """Somebody on both sides covers them, and the chest shows again below."""
    mask = _body()
    mask[125:145, :96] = mask[125:145, 124:] = False

    assert not is_clean(mask, FACE, [])


def test_a_person_behind_a_microphone_is_not_clean() -> None:
    """The microphone is no part of the person, so the cut leaves a hole under the chin."""
    mask = _body().astype(np.uint8)
    cv2.circle(mask, (110, 112), 11, 0, -1)

    assert not is_clean(mask.astype(bool), FACE, [])


def _plain(width: int = 220, height: int = 260) -> np.ndarray:
    return np.full((height, width, 3), 90, dtype=np.uint8)


def test_a_picture_in_the_picture_ends_at_its_straight_edge() -> None:
    image = _plain()
    image[:, :60] = 10
    image[200:] = 200

    assert limits(image, FACE, []) == (60, 0, 220, 200)


@pytest.mark.parametrize("rows", [slice(None, 180), slice(85, None)])
def test_a_pole_behind_a_person_is_no_edge(rows: slice) -> None:
    image = _plain(height=300)
    image[rows, 70:76] = 10

    assert limits(image, (90.0, 100.0, 40.0, 50.0), []) == (0, 0, 220, 300)


def test_words_beside_and_under_a_person_stay_out_of_the_picture() -> None:
    words = [(170.0, 60.0, 50.0, 12.0), (45.0, 70.0, 30.0, 12.0), (80.0, 150.0, 60.0, 20.0)]

    left, top, right, bottom = limits(_plain(), FACE, words)

    assert (left, top, right) == (75.0, 0, 170.0)
    assert 145 < bottom < 150


@pytest.mark.parametrize("words", [[(85.0, 60.0, 50.0, 12.0)], []])
def test_words_or_an_edge_across_the_face_leave_no_picture(words: list) -> None:
    image = _plain()
    if not words:
        image[:60] = 200

    assert limits(image, FACE, words) is None


class Drawn(PersonCutter):
    """The rules around the models, with masks drawn by hand: those for the person, and the
    outline of everybody who is found. Without `found` that is the last mask alone."""

    def __init__(
        self,
        *masks: tuple[float, np.ndarray],
        words: tuple[TextBox, ...] = (),
        found: tuple[np.ndarray, ...] | None = None,
    ) -> None:
        self._words = lambda _jpeg: list(words)
        self.masks = masks
        self.found = [masks[-1][1]] if found is None else found

    def _look(self, crop: np.ndarray, _face: object, _others: object) -> tuple[list, list]:
        height, width = crop.shape[:2]
        parts = [(score, mask[-height:, :width]) for score, mask in self.masks]
        masks = [(score, np.where(part, 5.0, -5.0).astype(np.float32)) for score, part in parts]
        return masks, [outline[-height:, :width] for outline in self.found]


def _shown(png: bytes) -> np.ndarray:
    picture = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_UNCHANGED)
    assert picture.shape == (CANVAS[1], CANVAS[0], 4)
    return picture


def _alpha(png: bytes) -> np.ndarray:
    return _shown(png)[..., 3]


def test_a_mask_the_model_doubts_becomes_a_photo() -> None:
    sitting, body = Sitting(_plain(), FACE, []), _body(height=260)

    assert not Drawn((0.95, body)).picture([sitting]).framed
    assert Drawn((0.90, body)).picture([sitting]).framed


def test_the_mask_of_the_whole_person_is_taken_and_not_that_of_the_face() -> None:
    """The model offers the face, the head and the person, and often trusts the face most."""
    face = np.zeros((260, 220), dtype=bool)
    face[40:95, 88:132] = True

    made = Drawn((0.99, face), (0.95, _body(height=260))).picture([Sitting(_plain(), FACE, [])])

    assert made is not None and not made.framed


def test_a_person_who_is_not_found_is_no_photo() -> None:
    """Then others may stand there who were not found either."""
    made = Drawn((0.90, _body(height=260)), found=()).picture([Sitting(_plain(), FACE, [])])

    assert made is None


def test_the_surest_mask_is_tried_first_whatever_their_order() -> None:
    face = np.zeros((260, 220), dtype=bool)
    face[40:95, 88:132] = True

    made = Drawn((0.50, face), (0.90, _body(height=260))).picture([Sitting(_plain(), FACE, [])])

    assert made is not None and made.framed


@pytest.mark.parametrize(("unsure", "framed"), [(2.0, False), (10.0, True)])
def test_a_person_whose_outline_the_model_does_not_know_is_not_cut_out(
    unsure: float, framed: bool
) -> None:
    """Black clothes before a black doorway: the edge would be a smear."""

    class Unsure(Drawn):
        def _look(self, *asked: object) -> tuple[list, list]:
            masks, outlines = super()._look(*asked)
            return [(score, cv2.GaussianBlur(m, (0, 0), unsure)) for score, m in masks], outlines

    made = Unsure((0.95, _body(height=260))).picture([Sitting(_plain(), FACE, [])])

    assert made.framed == framed


def test_of_two_clean_masks_the_surer_one_is_shown() -> None:
    body = _body(height=260)
    slim = body.copy()
    slim[:, :62] = slim[:, 158:] = False
    sitting = [Sitting(_plain(), FACE, [])]

    both = Drawn((0.95, slim), (0.97, body)).picture(sitting)

    assert both.png == Drawn((0.97, body)).picture(sitting).png
    assert both.png != Drawn((0.95, slim), found=(body,)).picture(sitting).png


def _caption(top: int, bottom: int) -> TextBox:
    return TextBox("CAPTION", top / 260, bottom / 260, 70 / 220, 150 / 220)


@pytest.mark.parametrize("rows", [(190, 215), (175, 185)])
def test_a_cut_out_ends_above_the_words_on_the_body(rows: tuple[int, int]) -> None:
    image = _plain()
    image[slice(*rows), 70:150] = (0, 0, 255)
    cutter = Drawn((0.95, _body(height=260)), words=(_caption(*rows),))

    made = cutter.picture([Sitting(image, FACE, [])])

    assert made is not None and not made.framed
    shown = _shown(made.png)
    assert not ((shown[..., 2] > 200) & (shown[..., 1] < 60) & (shown[..., 3] > 250)).any()


def test_a_cut_out_goes_down_to_the_words_and_not_to_the_next_shorter_bust() -> None:
    image = _plain()
    image[176:184, 90:130] = (0, 0, 255)

    made = Drawn((0.95, _body(height=260)), words=(_caption(190, 215),)).picture(
        [Sitting(image, FACE, [])]
    )

    assert not made.framed and _reds(made.png) > 1000


def test_words_that_leave_less_than_the_shortest_bust_make_it_a_photo() -> None:
    """A raised hand would float beside the body, with its arm below the words."""
    cutter = Drawn((0.95, _body(height=260)), words=(_caption(163, 185),))

    assert cutter.picture([Sitting(_plain(), FACE, [])]).framed


def test_the_shortest_bust_is_tried_for_a_face_between_two_pixels() -> None:
    body = _body(height=260)
    body[175:185] = False

    made = Drawn((0.95, body)).picture([Sitting(_plain(), (90.0, 40.4, 40.0, 50.3), [])])

    assert not made.framed


def test_nobody_with_words_across_the_chest_is_cut_out() -> None:
    made = Drawn((0.95, _body(height=260)), words=(_caption(120, 130),)).picture(
        [Sitting(_plain(), FACE, [])]
    )

    assert made is None or made.framed


def test_words_on_the_forehead_leave_no_photo() -> None:
    mask = _body(height=260)
    mask[:43] = False

    made = Drawn((0.90, mask), words=(_caption(28, 34),)).picture([Sitting(_plain(), FACE, [])])

    assert made is None


def _disc(x: int, y: int, radius: int) -> np.ndarray:
    drawn = np.zeros((260, 220), dtype=np.uint8)
    cv2.circle(drawn, (x, y), radius, 1, -1)
    return drawn.astype(bool)


def _reds(png: bytes) -> int:
    shown = _shown(png)
    return int(((shown[..., 2] > 200) & (shown[..., 1] < 60) & (shown[..., 3] > 250)).sum())


@pytest.mark.parametrize("by", ["an outline", "a face"])
def test_nobody_else_is_seen_in_a_photo(by: str) -> None:
    """A passer-by seen from behind has no face, and one far away may have nothing else."""
    image, body, passer_by = _plain(), _body(height=260), _disc(172, 70, 20)
    image[passer_by] = (0, 0, 255)
    others, found = (
        ([], (body, passer_by)) if by == "an outline" else ([(152, 50, 40, 40)], (body,))
    )

    made = Drawn((0.90, body), found=found).picture([Sitting(image, FACE, others)])

    assert made is not None and made.framed and _reds(made.png) < 50
    alone = Drawn((0.90, body)).picture([Sitting(image, FACE, [])])
    assert _reds(alone.png) > 1000  # it is the outline that keeps them out


def test_somebody_before_the_face_leaves_no_photo() -> None:
    front = _disc(140, 95, 16)
    body = _body(height=260) & ~front
    cutter = Drawn((0.90, body), found=(body, front))

    assert cutter.picture([Sitting(_plain(), FACE, [])]) is None


def test_a_photo_shows_what_the_person_holds_as_it_is() -> None:
    image, body, phone = _plain(), _body(height=260), _disc(135, 80, 9)
    image[phone] = (0, 0, 255)

    made = Drawn((0.90, body & ~phone), found=(body & ~phone,)).picture([Sitting(image, FACE, [])])

    assert made is not None and _reds(made.png) > 1000


def test_a_part_of_the_person_found_again_is_nobody_else() -> None:
    body = _body(height=260)

    own, crowd = _apart([body, _disc(163, 200, 12)], (260, 220), FACE, [])

    assert (own == body).all() and not crowd.any()


def test_where_two_outlines_overlap_it_is_the_person() -> None:
    body = _body(height=260)

    _, crowd = _apart([body, _disc(185, 200, 20)], (260, 220), FACE, [(140, 100, 60, 60)])

    assert crowd.any() and not (crowd & body).any()


@pytest.mark.parametrize("side", ["left", "right"])
def test_a_person_cut_by_the_edge_of_a_small_picture_is_not_shown(side: str) -> None:
    """A video call in a screenshot: too short an edge to be told from a door frame, but it
    cuts the person."""
    body = _body(height=260)
    body[:, slice(None, 86) if side == "left" else slice(134, None)] = False

    assert Drawn((0.90, body)).picture([Sitting(_plain(), FACE, [])]) is None


@pytest.mark.parametrize(("left", "free"), [(163, False), (185, True)])
def test_a_person_another_one_touches_is_not_cut_out(left: int, free: bool) -> None:
    body, other = _body(height=260), np.zeros((260, 220), dtype=bool)
    other[110:230, left : left + 20] = True

    made = Drawn((0.95, body), found=(body, other)).picture([Sitting(_plain(), FACE, [])])

    assert made is not None and made.framed != free


def test_a_mask_that_lost_the_part_beside_another_person_is_not_cut_out() -> None:
    """The mask leaves a gap where the other one stands, so it does not touch them itself."""
    body, other = _body(height=260), np.zeros((260, 220), dtype=bool)
    other[110:230, 163:183] = True
    less = body.copy()
    less[:, 145:] = False

    made = Drawn((0.95, less), found=(body, other)).picture([Sitting(_plain(), FACE, [])])
    alone = Drawn((0.95, less), found=(body,)).picture([Sitting(_plain(), FACE, [])])

    assert made is not None and made.framed
    assert alone is not None and not alone.framed


def test_a_head_cut_by_an_editors_band_is_no_photo() -> None:
    image = _plain()
    image[:29] = 0
    mask = _body(height=260)
    mask[:29] = False

    assert Drawn((0.90, mask)).picture([Sitting(image, FACE, [])]) is None


@pytest.mark.parametrize("score", [0.95, 0.90])
def test_the_frame_that_gave_the_picture_is_told_and_a_small_copy_is_made(score: float) -> None:
    whole = Sitting(_plain(), FACE, [])
    covered = Sitting(_plain(), FACE, [])
    covered.image[:60] = 200

    made = Drawn((score, _body(height=260))).picture([covered, whole])

    assert made is not None and made.used == 1
    small = cv2.imdecode(np.frombuffer(made.preview(), np.uint8), cv2.IMREAD_COLOR)
    assert max(small.shape[:2]) <= 200 and len(made.preview()) < 20_000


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


def test_a_person_stands_free_in_the_middle_of_a_transparent_canvas(sitting: Sitting) -> None:
    cutter = PersonCutter(_models("ADRIE_TEST_CUTOUT_MODELS_DIR"), lambda _jpeg: [])

    # At 2.0 s the side of the picture cuts the person off, so the next frame is taken.
    made = cutter.picture([_sitting(2.0), sitting])

    assert made is not None and not made.framed and made.used == 1
    alpha = _alpha(made.png)
    assert alpha[CANVAS[1] // 2, CANVAS[0] // 2] > 250
    assert alpha[0].max() == 0 and alpha[:, 0].max() == 0
    rows = np.flatnonzero((alpha > 250).any(axis=1))
    assert 560 <= rows[-1] - rows[0] <= 590


def test_somebody_without_a_known_face_is_found_and_told_from_the_person(sitting: Sitting) -> None:
    cutter = PersonCutter(_models("ADRIE_TEST_CUTOUT_MODELS_DIR"), lambda _jpeg: [])
    x, y, w, h = sitting.face
    half = sitting.image[:, max(0, int(x - 0.8 * w)) : int(x + 1.8 * w)]
    two = np.hstack([half, half])
    face = (x - max(0, int(x - 0.8 * w)), y, w, h)

    view = cutter._view(Sitting(two, face, []))

    middle = half.shape[1]
    assert view.own is not None and view.own[:, :middle].mean() > 0.2
    assert view.crowd[:, middle:].mean() > 0.2
    assert view.crowd[:, : int(0.8 * middle)].mean() < 0.02


def test_a_missing_model_is_an_explicit_error() -> None:
    with pytest.raises(FileNotFoundError, match="cut-out model"):
        PersonCutter(Path("/nonexistent"), lambda _jpeg: [])


def test_a_framed_photo_is_square() -> None:
    made = Drawn((0.90, _body(height=260))).picture([Sitting(_plain(), FACE, [])])

    solid = np.argwhere(_alpha(made.png) > 250)
    (top, left), (bottom, right) = solid.min(axis=0), solid.max(axis=0)
    assert abs((bottom - top) - (right - left)) <= 2


def test_no_frame_makes_no_picture() -> None:
    assert Drawn(found=()).picture([]) is None
