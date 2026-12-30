"""A title card the source opens on: where it ends, read offline (operator, 2026-11-08)."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from pathlib import Path

from adrie_control_plane.assembly.intro_card import intro_card_end
from adrie_control_plane.attribution.adapters.frames import FrameError
from adrie_control_plane.attribution.matching import TextBox
from adrie_control_plane.attribution.ports import Frame

VIDEO = Path("main.mp4")
# The ROCKY GERUNG source's card, as RapidOCR read it at 0 s (2026-11-07): lines top to bottom.
CARD = [
    TextBox("TOBAT ROCKY.", 0.106, 0.144, 0.25, 0.75),
    TextBox("UDAH TUA...!!!", 0.16, 0.203, 0.3, 0.7),
    TextBox("Penjilat nasional", 0.512, 0.563, 0.1, 0.6),
    TextBox("SOSIAL EKSPERIMEN", 0.745, 0.805, 0.1, 0.9),
    TextBox("ROCKY GERUNG", 0.806, 0.878, 0.15, 0.85),
    TextBox("(Wantimpres)", 0.947, 0.977, 0.02, 0.2),
]
CAPTION = TextBox("bung", 0.84, 0.894, 0.42, 0.58)


class Frames:
    def __init__(self, broken: set[float] = frozenset()) -> None:
        self.broken, self.calls = broken, []

    async def frame_at(self, video: Path, second: float, *, width: int) -> Frame:
        self.calls.append(second)
        if second in self.broken:
            raise FrameError("frame_extract")
        return Frame(second, f"{second}".encode())


class Reader:
    def __init__(self, boxes_at: Callable[[float], list[TextBox]]) -> None:
        self.boxes_at = boxes_at

    async def read(self, frame: Frame) -> list[TextBox]:
        return self.boxes_at(float(frame.jpeg.decode()))


def end(boxes_at: Callable[[float], list[TextBox]], frames: Frames | None = None) -> float | None:
    return asyncio.run(intro_card_end(VIDEO, frames or Frames(), Reader(boxes_at)))


def test_a_title_card_ends_where_its_lines_go() -> None:
    found = end(lambda second: CARD if second < 0.4 else [CAPTION])

    assert found is not None and 0.375 < found <= 0.5


def test_a_video_that_opens_on_its_scene_has_no_card() -> None:
    assert end(lambda second: [CAPTION]) is None


def test_text_that_stays_is_an_overlay_not_a_card() -> None:
    assert end(lambda second: CARD) is None


def test_a_card_that_only_fills_the_top_is_not_taken_for_one() -> None:
    # A headline band over the action is no title card: cutting it would lose the action.
    top = [TextBox(f"line {i}", 0.05 + i * 0.05, 0.09 + i * 0.05, 0.1, 0.9) for i in range(6)]

    assert end(lambda second: top if second < 0.4 else []) is None


def test_an_unreadable_first_frame_cuts_nothing() -> None:
    assert end(lambda second: CARD if second < 0.4 else [], Frames(broken={0.0})) is None


def test_an_unreadable_frame_while_looking_cuts_nothing() -> None:
    assert end(lambda second: CARD if second < 0.4 else [], Frames(broken={0.5})) is None


# The titles three sources opened on and two kinds of text that is none, as RapidOCR read them
# (2026-12-30): lines at the place of Adrie's own title.
TITLE = [
    TextBox("APAKAH ANAK", 0.14, 0.19, 0.2, 0.8),
    TextBox("DI BAWAH UMUR", 0.19, 0.24, 0.14, 0.86),
    TextBox("BISA DIPENJARA?", 0.24, 0.29, 0.13, 0.87),
]
LOGO = TextBox("detikcom", 0.13, 0.17, 0.38, 0.62)


def test_a_title_over_the_scene_ends_where_its_lines_go() -> None:
    """The operator chose to start after it (Judul-1, 2026-12-30)."""
    found = end(lambda second: [*TITLE, CAPTION] if second < 10.9 else [CAPTION])
    assert found is not None and 10.9 <= found <= 11.0


def test_a_title_with_two_lines_of_captions_under_it_is_still_found() -> None:
    # Five lines from top to bottom look like a card at first (source e429442d).
    lines = [*TITLE, CAPTION, TextBox("masih di bawah umur", 0.78, 0.81, 0.22, 0.78)]
    found = end(lambda second: lines if second < 10.9 else [CAPTION])
    assert found is not None and 10.9 <= found <= 11.0


def test_a_logo_that_stays_does_not_keep_the_title() -> None:
    found = end(lambda second: [LOGO, *TITLE[1:]] if second < 3.6 else [LOGO])
    assert found is not None and 3.6 <= found <= 3.7


def test_a_title_followed_by_another_is_not_skipped() -> None:
    after = [TextBox(f"kondisi masjid {i}", b.top, b.bottom, b.left, b.right) for i, b in
             enumerate(TITLE)]  # fmt: skip
    assert end(lambda second: TITLE if second < 6.0 else after) is None


def test_finding_the_end_of_a_title_takes_few_readings() -> None:
    frames = Frames()
    assert end(lambda second: TITLE if second < 10.9 else [], frames) is not None
    assert len(frames.calls) <= 12  # each is a frame to fetch and to read


def test_a_title_that_stays_past_the_look_is_part_of_the_video() -> None:
    assert end(lambda second: TITLE) is None
    assert end(lambda second: TITLE if second < 14.0 else []) is None


def test_one_line_or_lines_side_by_side_are_no_title() -> None:
    row = [TextBox("Polres Gresik", 0.12, 0.14, 0.05, 0.3), TextBox("Pos", 0.11, 0.14, 0.7, 0.9)]
    for lines in (TITLE[:1], row):
        assert end(lambda second, lines=lines: lines if second < 4.0 else []) is None


def test_a_logo_and_one_line_or_a_block_at_the_side_are_no_title() -> None:
    assert end(lambda second: [LOGO, TITLE[2]] if second < 4.0 else [LOGO]) is None
    side = [TextBox(b.text, b.top, b.bottom, 0.02, 0.4) for b in TITLE]
    assert end(lambda second: side if second < 4.0 else []) is None


def test_signs_that_move_with_the_camera_are_no_title() -> None:
    def signs(second: float) -> list[TextBox]:
        return [
            TextBox(b.text, b.top + second / 10, b.bottom + second / 10, b.left, b.right)
            for b in TITLE
        ]

    assert end(signs) is None


def test_a_title_below_adries_own_place_is_left_alone() -> None:
    low = [TextBox(b.text, b.top + 0.5, b.bottom + 0.5, b.left, b.right) for b in TITLE]
    assert end(lambda second: low if second < 5.0 else []) is None


def test_an_unreadable_frame_while_looking_for_the_title_cuts_nothing() -> None:
    title = lambda second: TITLE if second < 4.0 else []  # noqa: E731
    for second in (1.0, 12.0, 6.5):
        assert end(title, Frames(broken={second})) is None
