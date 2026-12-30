"""A title card the source opens on (operator, 2026-11-08): a narrated draft starts after it.

The ROCKY GERUNG source opened on its own cover, lines of text from top to bottom, for about
0.4 s, and the narration's heading sat over it on the video's first frame. A card is text that
fills the frame top and bottom on the first frame and is gone within the first moments; text
that stays is an overlay.

A title burned over the scene, where the narration's own title goes, is skipped too: the operator
compared both on two sources (2026-12-30) and chose to lose its seconds. It is lines stacked in
the middle that stand still from the first frame and are gone within 12 s.
Local RapidOCR only. Any doubt or failed read answers None, and nothing is cut.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from difflib import SequenceMatcher
from pathlib import Path

from adrie_control_plane.assembly.ocr import _read_at
from adrie_control_plane.assembly.ports import FrameSampler, TextReader
from adrie_control_plane.assembly.subtitles import OcrBox, OcrFrame, norm_text

CARD_MIN_LINES = 5
TOP, BOTTOM = 1 / 3, 2 / 3  # a card's lines reach both thirds
LOOK_SECONDS = 1.5  # past this the text is part of the video, not a cover before it
STEP = 0.25
GONE_SHARE = 0.3  # fewer of the card's lines than this, on their spots: the card is gone
SPOT = 0.05
SAME_TEXT = 0.8
TITLE_PLACE = 0.08, 0.3  # where the narration's title stands, and just under it
TITLE_CENTRE = 0.15
TITLE_STILL, TITLE_LOOK = 1.0, 12.0


def _middle(box: OcrBox) -> tuple[float, float]:
    return (box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2


def _is_card(frame: OcrFrame) -> bool:
    lines = [box for box in frame.boxes if norm_text(box.text)]
    middles = [_middle(box)[1] for box in lines]
    return (
        len(lines) >= CARD_MIN_LINES
        and any(y < TOP for y in middles)
        and any(y > BOTTOM for y in middles)
    )


def _still_there(line: OcrBox, frame: OcrFrame) -> bool:
    x, y = _middle(line)
    text = norm_text(line.text)
    return any(
        abs(_middle(box)[0] - x) <= SPOT
        and abs(_middle(box)[1] - y) <= SPOT
        and SequenceMatcher(None, text, norm_text(box.text)).ratio() >= SAME_TEXT
        for box in frame.boxes
    )


def _gone(lines: list[OcrBox], frame: OcrFrame) -> bool:
    kept = sum(1 for line in lines if _still_there(line, frame))
    return kept < GONE_SHARE * len(lines)


def _title(frame: OcrFrame) -> list[OcrBox]:
    """The lines stacked in the middle of the place the narration's own title takes."""
    top, bottom = TITLE_PLACE
    lines = [
        box
        for box in frame.boxes
        if norm_text(box.text)
        and top <= _middle(box)[1] <= bottom
        and abs(_middle(box)[0] - 0.5) <= TITLE_CENTRE
    ]
    rows = [_middle(line)[1] for line in lines]
    tallest = max((line.y1 - line.y0 for line in lines), default=0.0)
    return lines if rows and max(rows) - min(rows) > tallest / 2 else []


async def intro_card_end(video: Path, frames: FrameSampler, text: TextReader) -> float | None:
    """The second the opening title card or title ends, at most 1/16 s after it; None without."""

    async def read(second: float) -> OcrFrame:
        # A frame at or before the one asked for is a frame the video does not have.
        return (await _read_at(frames, video, text, second, second - 0.001 if second else None))[0]

    first = await read(0.0)
    if first.error:
        return None
    if _is_card(first):
        card = [box for box in first.boxes if norm_text(box.text)]
        inside, second = 0.0, STEP
        while second <= LOOK_SECONDS + 1e-9:
            row = await read(second)
            if row.error:
                return None
            if _gone(card, row):
                return await _narrowed(card, read, inside, second)
            inside, second = second, round(second + STEP, 6)
    title = _title(first)
    for second, stays in ((TITLE_STILL, True), (TITLE_LOOK, False)):
        row = await read(second) if title else first
        title = [line for line in title if _still_there(line, row) is stays]
        if row.error or len(title) < 2:
            return None
    end = await _narrowed(title, read, TITLE_STILL, TITLE_LOOK)
    if end is None:
        return None
    after = await read(end)
    return None if after.error or _title(after) else end


async def _narrowed(
    lines: list[OcrBox],
    read: Callable[[float], Awaitable[OcrFrame]],
    inside: float,
    outside: float,
) -> float | None:
    """Between a second with the lines and one without, the first without, within 1/16 s."""
    while outside - inside > 1 / 16 + 1e-9:
        middle = round((inside + outside) / 2, 6)
        row = await read(middle)
        if row.error:
            return None
        if _gone(lines, row):
            outside = middle
        else:
            inside = middle
    return outside
