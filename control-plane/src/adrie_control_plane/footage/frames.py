"""Pure helpers for the clip checks: the download window, vision sample times, and dHash."""

from __future__ import annotations

from collections.abc import Sequence
from itertools import pairwise
from statistics import median

from adrie_control_plane.assembly.subtitles import OcrFrame

WINDOW_SECONDS = 20.0
WHOLE_UP_TO = 30.0
UNKNOWN_WINDOW = (0.0, 30.0)
LEAD_SHARE = 0.1
MIN_LEAD = 3.0
VISION_SHARES = (0.2, 0.5, 0.8)
HASH_SIZE = 8
DUPLICATE_DISTANCE = 10
STILL_FPS = 2.0
# Of 185 stored clips the three made of still pictures measured 0.999 and more; the next, a fixed
# camera on a man who sits and listens, 0.984, and all others below 0.95 (2026-12-27).
STILL_SHARE = 0.99
STILL_STEPS = 70  # percent of the steps that must be that still: the rest change the picture
UNCHANGED = 6  # grey levels, of 255: the JPEG frames of one picture differ by a few
# Read off the text of the same stored clips: story paragraphs have 6 lines and more on a tenth of
# the picture, news banners and charts about 3.
HEAVY_LINES = 6
HEAVY_SHARE = 0.09
LINE_WIDTH = 0.18
DARK = 16  # black bars never change and say nothing


def clip_window(duration: float | None) -> tuple[float, float] | None:
    """The span to download, or None for the whole clip (spec amendment 1)."""
    if duration is None:
        return UNKNOWN_WINDOW
    if duration <= WHOLE_UP_TO:
        return None
    start = min(max(MIN_LEAD, LEAD_SHARE * duration), duration - WINDOW_SECONDS)
    start = round(start, 3)
    return start, round(start + WINDOW_SECONDS, 3)


def vision_seconds(trim_start: float, duration: float) -> list[float]:
    span = max(duration - trim_start, 0.0)
    return [round(trim_start + span * share, 3) for share in VISION_SHARES]


def dhash(jpeg: bytes) -> int:
    import cv2
    import numpy as np

    image = cv2.imdecode(np.frombuffer(jpeg, dtype=np.uint8), cv2.IMREAD_GRAYSCALE)
    if image is None:
        raise ValueError("not an image")
    small = cv2.resize(image, (HASH_SIZE + 1, HASH_SIZE), interpolation=cv2.INTER_AREA)
    bits = (small[:, 1:] > small[:, :-1]).flatten()
    value = 0
    for bit in bits:
        value = (value << 1) | int(bit)
    return value


def still_share(jpegs: Sequence[bytes]) -> float:
    """How much of the picture stays as it was from one frame to the next, in STILL_STEPS of a
    clip's steps: near 1.0 is a row of still pictures. 0.0 when unknown."""
    import cv2
    import numpy as np

    grey = []
    for jpeg in jpegs:
        image = cv2.imdecode(np.frombuffer(jpeg, dtype=np.uint8), cv2.IMREAD_GRAYSCALE)
        if image is None:
            return 0.0
        grey.append(cv2.resize(image, (48, 80), interpolation=cv2.INTER_AREA).astype(np.int16))
    shares = []
    for before, after in pairwise(grey):
        lit = np.maximum(before, after) > DARK
        same = (np.abs(after - before) <= UNCHANGED) & lit
        shares.append(same.sum() / max(1, lit.sum()))
    return float(np.percentile(shares, 100 - STILL_STEPS)) if len(shares) > 1 else 0.0


def text_heavy(rows: Sequence[OcrFrame], trim_start: float) -> bool:
    """Whether paragraphs stand over most of a clip: a story to read, not a scene to show. A
    headline, a news banner or a chart has fewer lines."""
    shown = [row for row in rows if not row.error and row.t >= trim_start]
    if not shown:
        return False
    lines = median(sum(b.x1 - b.x0 >= LINE_WIDTH for b in row.boxes) for row in shown)
    share = median(sum((b.x1 - b.x0) * (b.y1 - b.y0) for b in row.boxes) for row in shown)
    return lines >= HEAVY_LINES and share >= HEAVY_SHARE


def is_duplicate(
    hashes: Sequence[int], others: Sequence[Sequence[int]], distance: int = DUPLICATE_DISTANCE
) -> bool:
    """Duplicate when at least half the frames sit within `distance` bits of a frame of one
    other clip (the main or an admitted clip)."""
    if not hashes:
        return False
    for other in others:
        close = sum(1 for h in hashes if any((h ^ o).bit_count() <= distance for o in other))
        if close * 2 >= len(hashes) and other:
            return True
    return False
