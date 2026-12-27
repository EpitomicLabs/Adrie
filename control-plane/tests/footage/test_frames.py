from __future__ import annotations

import cv2
import numpy as np

from adrie_control_plane.assembly.subtitles import OcrBox, OcrFrame
from adrie_control_plane.footage.frames import (
    clip_window,
    dhash,
    is_duplicate,
    still_share,
    text_heavy,
    vision_seconds,
)


def test_clip_window() -> None:
    assert clip_window(30.0) is None
    assert clip_window(12.5) is None
    assert clip_window(None) == (0.0, 30.0)
    assert clip_window(40.0) == (4.0, 24.0)  # 10% of 40, window of 20
    assert clip_window(31.0) == (3.1, 23.1)
    assert clip_window(600.0) == (60.0, 80.0)
    assert clip_window(35.0) == (3.5, 23.5)


def test_vision_seconds_spread_after_the_trim() -> None:
    assert vision_seconds(0.0, 20.0) == [4.0, 10.0, 16.0]
    assert vision_seconds(5.0, 15.0) == [7.0, 10.0, 13.0]


def _jpeg(seed: int) -> bytes:
    rng = np.random.default_rng(seed)
    image = rng.integers(0, 255, (90, 160, 3), dtype=np.uint8)
    ok, data = cv2.imencode(".jpg", image)
    assert ok
    return data.tobytes()


def test_dhash_matches_itself_and_not_noise() -> None:
    a, b = dhash(_jpeg(1)), dhash(_jpeg(2))
    assert dhash(_jpeg(1)) == a
    assert is_duplicate([a, a, a], [[a]])
    assert not is_duplicate([a, a, a], [[b]])
    assert not is_duplicate([], [[a]])
    assert not is_duplicate([a], [])


def test_the_distance_is_inclusive_at_ten_bits() -> None:
    assert is_duplicate([0], [[(1 << 10) - 1]])
    assert not is_duplicate([0], [[(1 << 11) - 1]])


def test_half_the_frames_must_be_close() -> None:
    far = (1 << 20) - 1
    assert is_duplicate([0, 0, far], [[0]])
    assert not is_duplicate([0, far, far], [[0]])


def test_a_frame_is_close_to_any_frame_of_the_other_clip() -> None:
    far = (1 << 20) - 1
    assert is_duplicate([0], [[far, 0, far]])


def test_a_match_against_a_later_clip_counts() -> None:
    far = (1 << 20) - 1
    assert is_duplicate([0], [[far], [0]])


def _moving(step: int, *, bars: bool = False) -> bytes:
    """A picture with a patch that moves with `step`, between black bars or not."""
    image = np.random.default_rng(7).integers(60, 200, (270, 480), dtype=np.uint8)
    image[100:160, 40 + step * 40 : 120 + step * 40] = 255
    if bars:
        image[:90] = image[180:] = 0
    return cv2.imencode(".jpg", image)[1].tobytes()


def test_pictures_that_change_like_slides_stand_still() -> None:
    slides = [_jpeg(1)] * 6 + [_jpeg(2)] * 6
    assert still_share(slides) == 1.0


def test_a_fixed_camera_does_not_stand_still() -> None:
    assert still_share([_moving(step) for step in range(8)]) < 0.98
    # Black bars never change: they are no part of the picture.
    assert still_share([_moving(step, bars=True) for step in range(8)]) < 0.95


def test_too_few_or_unreadable_pictures_say_nothing() -> None:
    assert still_share([]) == still_share([_jpeg(1)]) == still_share([b"x", b"x", b"x"]) == 0.0


def _page(second: float, lines: int, width: float = 0.7) -> OcrFrame:
    return OcrFrame(
        second,
        tuple(
            OcrBox(f"baris {i}", 0.1, i * 0.05, 0.1 + width, i * 0.05 + 0.03) for i in range(lines)
        ),
    )


def test_paragraphs_over_most_of_a_clip_are_heavy_text() -> None:
    assert text_heavy([_page(t, 6) for t in range(6)] + [_page(t, 0) for t in range(6, 10)], 0.0)
    assert not text_heavy(
        [_page(t, 6) for t in range(4)] + [_page(t, 0) for t in range(4, 10)], 0.0
    )


def test_a_headline_or_small_print_is_no_heavy_text() -> None:
    assert not text_heavy([_page(t, 3, 0.9) for t in range(8)], 0.0)  # a news banner, a chart
    assert not text_heavy([_page(t, 9, 0.2) for t in range(8)], 0.0)  # signs in the scene
    assert not text_heavy([], 0.0)


def test_text_in_the_trimmed_intro_does_not_count() -> None:
    assert not text_heavy([_page(t, 8) for t in range(5)] + [_page(t, 1) for t in range(5, 8)], 4.5)
