"""One person cut out of a video frame (spec 2026-12-31 person cut-outs). SAM 2.1 small follows
the chosen face, and D-FINE small finds everybody else, also those seen from behind. A cut that is
not clean becomes a framed photo of this person alone, and where nobody can be shown alone there
is no picture."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from adrie_control_plane.attribution.matching import TextBox

CUTOUT_FILES = (
    "vision_encoder.onnx",
    "vision_encoder.onnx_data",
    "prompt_encoder_mask_decoder.onnx",
    "prompt_encoder_mask_decoder.onnx_data",
    "people.onnx",
)
Box = tuple[float, float, float, float]  # x, y, width, height
Words = Callable[[bytes], Sequence[TextBox]]  # the words of a JPEG
CANVAS = (1080, 1920)
#: How tall the person stands, as in the version the operator chose (2026-12-31).
HEIGHT = 590
MAX_WIDTH = 620
PHOTO = 440
#: The model's own score. On 101 frames of 39 source videos (2026-12-31) this and the rules of
#: `is_clean` took 19 masks, 18 of them good; at 0.90 it was 23 with 4 bad ones.
MIN_SCORE = 0.94
#: How sure the finder of people must be. Low, because a passer-by missed here is seen by everybody.
FOUND = 0.35
#: As much of a photo may be somebody else: outlines are not exact to the pixel.
CROWD = 0.003
#: From the top of the face to where the bust may end, in face heights: the longest that is clean.
BUSTS = (3.6, 3.1, 2.6)
#: The side of a photo in face heights. Wider, the face is lost at this size; tighter, the head is.
WIDEST, TIGHTEST = 2.2, 1.5
_SIDE = 1024
_FINDER_SIDE = 640
#: Tells SAM that a point is none, so the box alone counts.
_NO_POINT = -10
#: Where the outline is drawn: a little inside the mask, so no rim of the background shows.
_EDGE = 0.8
_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)


@dataclass(frozen=True)
class Sitting:
    """A frame, the face to cut out, and the faces of everybody else in it."""

    image: np.ndarray  # BGR
    face: Box
    others: list[Box]


@dataclass(frozen=True)
class Cutout:
    png: bytes  # CANVAS, transparent around the person
    framed: bool
    #: Which of the frames it was made from.
    used: int = 0

    def preview(self) -> bytes:
        """The same picture as a small JPEG, for the card where the operator chooses."""
        width, height = CANVAS
        top, left = (height - HEIGHT) // 2, (width - MAX_WIDTH) // 2
        whole = cv2.imdecode(np.frombuffer(self.png, np.uint8), cv2.IMREAD_UNCHANGED)
        part = whole[top : top + HEIGHT, left : left + MAX_WIDTH].astype(np.float32)
        cover = part[..., 3:] / 255.0
        shown = part[..., :3] * cover + 60.0 * (1.0 - cover)
        small = cv2.resize(shown.astype(np.uint8), (200, 190), interpolation=cv2.INTER_AREA)
        return cv2.imencode(".jpg", small, [cv2.IMWRITE_JPEG_QUALITY, 85])[1].tobytes()


@dataclass(frozen=True)
class _View:
    """The part of a frame around one person."""

    image: np.ndarray
    face: Box
    others: list[Box]
    words: list[Box]
    masks: list[tuple[float, np.ndarray]]  # the model's score and logits, surest first
    own: np.ndarray | None  # the outline of this person, None when they were not found
    crowd: np.ndarray  # everybody else
    #: Whether an edge above, and not the frame, ends this part.
    banded: bool


def _inner(mask: np.ndarray, box: Box) -> float:
    """How much of the middle of a face the mask holds."""
    x, y, w, h = box
    top, left = max(0, int(y + 0.2 * h)), max(0, int(x + 0.2 * w))
    part = mask[top : max(0, int(y + 0.8 * h)), left : max(0, int(x + 0.8 * w))]
    return float(part.mean()) if part.size else 0.0


def _alone(mask: np.ndarray, face: Box, others: Sequence[Box]) -> bool:
    """The chosen face and no other, in one piece."""
    if _inner(mask, face) < 0.95 or any(_inner(mask, other) > 0.15 for other in others):
        return False
    _, _, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8))
    return bool(stats[1:, cv2.CC_STAT_AREA].max() >= 0.96 * mask.sum())


def _slit(mask: np.ndarray, face: Box) -> bool:
    """Whether a narrow gap runs through the body, where a pole or a cable stood before it."""
    _, _, w, h = face
    k = int(0.2 * w) | 1
    wide = cv2.copyMakeBorder(mask.astype(np.uint8), k, k, k, k, cv2.BORDER_REPLICATE)
    round_ = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    gaps = cv2.morphologyEx(wide, cv2.MORPH_CLOSE, round_) - wide
    _, _, stats, _ = cv2.connectedComponentsWithStats(gaps)
    return bool(stats[1:, cv2.CC_STAT_AREA].max(initial=0) > 0.1 * w * h)


def _apart(
    outlines: Sequence[np.ndarray], size: tuple[int, int], face: Box, others: Sequence[Box]
) -> tuple[np.ndarray | None, np.ndarray]:
    """The outline that holds this face, and all that belongs to somebody else."""
    crowd = np.zeros(size, dtype=bool)
    mine = [outline for outline in outlines if _inner(outline, face) > 0.5]
    # Two people in one outline would hide the second, so the smaller one is believed.
    own = min(mine, key=lambda outline: int(outline.sum()), default=None)
    for outline in outlines:
        if _inner(outline, face) <= 0.5 and (
            own is None or (outline & own).sum() < 0.5 * outline.sum()
        ):
            crowd |= outline
    for a, b, c, d in others:
        crowd[max(0, int(b)) : max(0, int(b + d)), max(0, int(a)) : max(0, int(a + c))] = True
    return own, crowd if own is None else crowd & ~own


def _sliced(own: np.ndarray, face: Box) -> bool:
    """Whether a straight upright line cuts this person off inside the frame, as the edge of a
    small picture in the picture does. No arm is that straight for almost a face's height."""
    _, y, _, h = face
    rows = own[max(0, int(y - 0.3 * h)) : int(y + 2.2 * h)]
    for side in (rows, rows[:, ::-1]):
        ends = side.argmax(axis=1)[side.any(axis=1)]
        counts = np.bincount(ends, minlength=own.shape[1])[3:]
        near = np.convolve(counts, np.ones(2 * max(1, int(0.01 * h)) + 1))
        if near.max(initial=0) > 0.9 * h:
            return True
    return False


def _shoulders(mask: np.ndarray, face: Box, below: float) -> bool:
    """Whether the body is wider than the head, `below` face heights under the face's top."""
    row = int(face[1] + below * face[3])
    return row < len(mask) and bool(mask[row].sum() >= 1.5 * face[2])


def is_clean(mask: np.ndarray, face: Box, others: Sequence[Box]) -> bool:
    """One whole person, with shoulders, not cut off by the top or a side of the picture, and
    solid under the chin and at the lower edge of the mask, where a microphone or anything else
    in front of them would leave a hole."""
    x, y, w, h = face
    if mask[0].any() or not _shoulders(mask, face, 1.9) or not _alone(mask, face, others):
        return False
    if max(mask[:, 0].sum(), mask[:, -1].sum()) > 0.02 * len(mask) or _slit(mask, face):
        return False
    neck = mask[int(y + h) : int(y + 1.9 * h), int(x + 0.3 * w) : int(x + 0.7 * w)]
    if neck.mean() < 0.9:
        return False
    foot = mask[-max(2, int(0.12 * h)) :, max(0, int(x - 0.3 * w)) : int(x + 1.3 * w)]
    return float(foot.mean()) >= 0.97


def _edges(gray: np.ndarray) -> np.ndarray:
    """The columns where a straight edge runs from top to bottom."""
    return np.flatnonzero((np.abs(np.diff(gray, axis=1)) > 10).mean(axis=0) >= 0.85) + 1


def limits(image: np.ndarray, face: Box, words: Sequence[Box]) -> Box | None:
    """Left, top, right and bottom of what may be shown around a face: up to the straight edges
    of a picture in the picture, and without the words an editor put there. None when an edge
    or words run across the face."""
    x, y, w, h = face
    height, width = image.shape[:2]
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY).astype(np.float32)
    left, top, right, bottom = 0.0, 0.0, float(width), float(height)
    for at in _edges(gray[:, int(max(0, x - 0.7 * w)) : int(x + 1.7 * w)].T):
        if at <= y + 0.1 * h:
            top = max(top, float(at))
        elif at >= y + 0.9 * h:
            bottom = min(bottom, float(at))
        else:
            return None
    # A pole or a door frame behind somebody ends sooner than the side of a picture.
    for at in _edges(gray[int(max(top, y - h)) : int(min(bottom, y + 3 * h))]):
        if at <= x + 0.1 * w:
            left = max(left, float(at))
        elif at >= x + 0.9 * w:
            right = min(right, float(at))
        else:
            return None
    for a, b, c, d in words:
        if a + c < x - 1.2 * w or a > x + 2.2 * w or b + d < y - h or b > y + 2.2 * h:
            continue
        if b >= y + 0.95 * h:
            bottom = min(bottom, b - 0.03 * h)
        elif b + d <= y + 0.02 * h:
            top = max(top, b + d)
        elif a + c <= x:
            left = max(left, a + c)
        elif a >= x + w:
            right = min(right, a)
        else:
            return None
    return left, top, right, bottom


def _without_holes(logits: np.ndarray) -> np.ndarray:
    """Small holes inside the outline filled, such as the glass of spectacles."""
    outside = (logits < 2 * _EDGE).astype(np.uint8)
    _, labels, stats, _ = cv2.connectedComponentsWithStats(outside, connectivity=4)
    small = 0.02 * (outside.size - outside.sum())
    height, width = outside.shape
    filled = logits.copy()
    for label in range(1, len(stats)):
        x, y, w, h, area = stats[label]
        if area < small and x > 0 and y > 0 and x + w < width and y + h < height:
            filled[labels == label] = 5.0
    return filled


def _canvas(picture: np.ndarray, alpha: np.ndarray) -> bytes:
    """The picture on a transparent canvas, its foot HEIGHT / 2 below the middle, with a soft
    shadow."""
    width, height = CANVAS
    h, w = alpha.shape
    top, left = (height + HEIGHT) // 2 - h, (width - w) // 2
    colour = np.zeros((height, width, 3), dtype=np.float32)
    cover = np.zeros((height, width), dtype=np.float32)
    colour[top : top + h, left : left + w] = picture
    cover[top : top + h, left : left + w] = alpha
    shadow = np.minimum(cv2.GaussianBlur(cover, (0, 0), 16) * 0.75, 1.0)
    whole = cover + shadow * (1.0 - cover)
    colour *= (cover / np.maximum(whole, 1e-4))[..., None]
    rgba = np.dstack([colour, whole * 255.0]).clip(0, 255).astype(np.uint8)
    return cv2.imencode(".png", rgba)[1].tobytes()


class PersonCutter:
    """Holds the model for the pictures of one narration only: it needs 1.3 GB at its peak."""

    def __init__(self, models_dir: Path, words: Words) -> None:
        missing = [name for name in CUTOUT_FILES if not (models_dir / name).is_file()]
        if missing:
            raise FileNotFoundError(f"cut-out model missing: {', '.join(missing)}")
        import onnxruntime

        self._words = words
        options = onnxruntime.SessionOptions()
        options.enable_cpu_mem_arena = False
        self._encoder, self._decoder, self._finder = (
            onnxruntime.InferenceSession(
                str(models_dir / name), options, providers=["CPUExecutionProvider"]
            )
            for name in (CUTOUT_FILES[0], CUTOUT_FILES[2], CUTOUT_FILES[4])
        )

    def picture(self, sittings: Sequence[Sitting]) -> Cutout | None:
        """The first frame that gives a clean cut-out, else the first that makes a photo of this
        person alone, else None; blocking."""
        photo: Cutout | None = None
        for used, sitting in enumerate(sittings):
            view = self._view(sitting)
            if view is None:
                continue
            for score, logits in view.masks:
                if score >= MIN_SCORE and (png := _cut(view, logits)) is not None:
                    return Cutout(png, framed=False, used=used)
            if photo is None and (png := _photo(view)) is not None:
                photo = Cutout(png, framed=True, used=used)
        return photo

    def _view(self, sitting: Sitting) -> _View | None:
        x, y, w, h = sitting.face
        inside = limits(sitting.image, sitting.face, [])
        if inside is None:
            return None
        reach = 2.9 * max(w, 0.8 * h)
        left, right = max(inside[0], x + w / 2 - reach), min(inside[2], x + w / 2 + reach)
        top, bottom = max(inside[1], y - 1.1 * h), min(inside[3], y + 4.4 * h)
        left, top, right, bottom = int(np.ceil(left)), int(np.ceil(top)), int(right), int(bottom)
        image = sitting.image[top:bottom, left:right]
        height, width = image.shape[:2]
        face = (x - left, y - top, w, h)
        others = [(a - left, b - top, c, d) for a, b, c, d in sitting.others]
        words = [
            (
                box.left * width,
                box.top * height,
                (box.right - box.left) * width,
                (box.bottom - box.top) * height,
            )
            for box in self._words(cv2.imencode(".jpg", image)[1].tobytes())
            if len(box.text.strip()) >= 2
        ]
        masks, outlines = self._look(image, face, others)
        masks.sort(key=lambda mask: -mask[0])
        own, crowd = _apart(outlines, (height, width), face, others)
        if own is not None and _sliced(own, face):
            return None
        return _View(image, face, others, words, masks, own, crowd, banded=inside[1] > 0)

    def _look(
        self, crop: np.ndarray, face: Box, others: Sequence[Box]
    ) -> tuple[list[tuple[float, np.ndarray]], list[np.ndarray]]:
        """The masks this person may have, and the outline of everybody in the picture. Three
        masks come from the points on this person and three from a box around them: which one
        holds the whole person and not the face alone differs from frame to frame."""
        height, width = crop.shape[:2]
        x, y, w, h = face
        points, labels = [(x + w / 2, y + h / 2)], [1]
        if y + 2.1 * h < height - 4:
            points.append((x + w / 2, y + 2.1 * h))
            labels.append(1)
        for a, b, c, d in others:
            if 0 < a + c / 2 < width and 0 < b + d / 2 < height:
                points.append((a + c / 2, b + d / 2))
                labels.append(0)
        bust = (max(0, x - 1.1 * w), max(0, y - 0.45 * h), x + 2.1 * w, y + 3.2 * h)
        bust = (*bust[:2], min(width, bust[2]), min(height, bust[3]))
        pixels = cv2.cvtColor(cv2.resize(crop, (_SIDE, _SIDE)), cv2.COLOR_BGR2RGB)
        pixels = (pixels.astype(np.float32) / 255.0 - _MEAN) / _STD
        names = [output.name for output in self._encoder.get_outputs()]
        seen = self._encoder.run(None, {"pixel_values": pixels.transpose(2, 0, 1)[None]})
        embedded = dict(zip(names, seen, strict=True))
        scale = np.array([_SIDE / width, _SIDE / height], dtype=np.float32)

        def ask(
            spots: Sequence[tuple[float, float]], kinds: Sequence[int], boxes: Sequence[Box]
        ) -> list[tuple[float, np.ndarray]]:
            corners = np.array(boxes, dtype=np.float32).reshape(1, -1, 4) * np.tile(scale, 2)
            scores, masks, _ = self._decoder.run(
                None,
                {
                    "input_points": (np.array(spots, dtype=np.float32) * scale)[None, None],
                    "input_labels": np.array(kinds, dtype=np.int64)[None, None],
                    "input_boxes": corners,
                    **embedded,
                },
            )
            return [
                # The raw mask carries a fine dot pattern where the model is unsure.
                (float(score), _without_holes(cv2.GaussianBlur(mask, (0, 0), 1.2)))
                for score, mask in zip(scores[0, 0], masks[0, 0], strict=True)
            ]

        def full(logits: np.ndarray) -> np.ndarray:
            return cv2.resize(logits, (width, height), interpolation=cv2.INTER_CUBIC)

        found = [*ask(points, labels, []), *ask(points, labels, [bust])]
        outlines = [
            max(ask([(0.0, 0.0)], [_NO_POINT], [box]), key=lambda mask: mask[0])[1]
            for box in self._people(crop)
        ]
        return [(score, full(mask)) for score, mask in found], [full(m) > 0 for m in outlines]

    def _people(self, crop: np.ndarray) -> list[Box]:
        """Left, top, right and bottom of everybody in the picture, with or without a face."""
        height, width = crop.shape[:2]
        size = (_FINDER_SIDE, _FINDER_SIDE)
        pixels = cv2.cvtColor(cv2.resize(crop, size), cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
        logits, boxes = self._finder.run(
            ["logits", "pred_boxes"], {"pixel_values": pixels.transpose(2, 0, 1)[None]}
        )
        sure = 1.0 / (1.0 + np.exp(-logits[0, :, 0])) >= FOUND  # class 0 of COCO is a person
        middle, half = boxes[0, sure, :2], boxes[0, sure, 2:] / 2
        corners = np.hstack([middle - half, middle + half]).clip(0, 1)
        return [tuple(row) for row in (corners * [width, height, width, height]).tolist()]


def _cut(view: _View, logits: np.ndarray) -> bytes | None:
    """The person free of the background, down to where the bust is whole and without words."""
    x, y, w, h = view.face
    for bust in BUSTS:
        end = int(y + bust * h)
        if end > len(logits) - 2:
            end = len(logits)
        for a, b, c, _ in view.words:
            if y + 1.9 * h < b < end and a < x + 1.6 * w and a + c > x - 0.6 * w:
                end = int(b - 0.04 * h)
        if end < int(y + BUSTS[-1] * h):
            return None
        mask = logits[:end] > 0
        if (
            is_clean(mask, view.face, view.others)
            and not _written_on(mask, view.words)
            and not _touched(mask, view)
            and not _vague(logits[:end], h)
        ):
            break
    else:
        return None
    rows, columns = np.flatnonzero(mask.any(axis=1)), np.flatnonzero(mask.any(axis=0))
    window = (slice(rows[0], end), slice(columns[0], columns[-1] + 1))
    crop, logits = view.image[window], logits[window]
    grow = min(HEIGHT / crop.shape[0], MAX_WIDTH / crop.shape[1])
    size = (round(crop.shape[1] * grow), round(crop.shape[0] * grow))
    picture = cv2.resize(crop, size, interpolation=cv2.INTER_CUBIC).astype(np.float32)
    if grow > 1:
        picture += 0.5 * (picture - cv2.GaussianBlur(picture, (0, 0), 2.2))
    picture = picture.clip(0, 255)
    edge = cv2.resize(logits, size, interpolation=cv2.INTER_CUBIC)
    alpha = 1.0 / (1.0 + np.exp(-3.0 * (edge - _EDGE).clip(-10, 10)))
    foot = np.clip((size[1] - np.arange(size[1])) / 10.0, 0, 1)[:, None]
    return _canvas(picture, (alpha * foot).astype(np.float32))


def _written_on(mask: np.ndarray, words: Sequence[Box]) -> bool:
    parts = (mask[max(0, int(b)) : int(b + d), max(0, int(a)) : int(a + c)] for a, b, c, d in words)
    return any(part.size and part.mean() > 0.05 for part in parts)


def _vague(logits: np.ndarray, h: float) -> bool:
    """Whether the model is unsure along the outline, as with black clothes before a dark door:
    the edge would be a smear. Good cuts had a band of at most 0.135 face heights, smears 0.19."""
    inside = (logits > 0).astype(np.uint8)
    around = cv2.morphologyEx(inside, cv2.MORPH_GRADIENT, np.ones((3, 3))).sum() / 2
    return bool((np.abs(logits) < 2).sum() > 0.15 * h * around)


def _touched(mask: np.ndarray, view: _View) -> bool:
    """Whether somebody else stands against this person: who is in front cannot be told, and a
    piece of them may be missing. A mask can lose just that piece, so the outline counts too."""
    _, _, w, h = view.face
    whole = mask if view.own is None else mask | view.own[: len(mask)]
    near = cv2.dilate(whole.astype(np.uint8), np.ones((int(0.1 * w) | 1,) * 2)) > 0
    return bool((near & view.crowd[: len(mask)]).sum() > 0.01 * w * h)


def _square(face: Box, inside: Box, widest: float) -> tuple[int, int, int] | None:
    """Left, top and side of the largest square around the whole head within the limits."""
    x, y, w, h = face
    left, top, right, bottom = inside
    side = min(widest * h, right - left, bottom - top)
    if side < TIGHTEST * h:
        return None
    a = min(max(x + w / 2 - side / 2, left), right - side)
    b = min(max(y + h / 2 - 0.45 * side, top), bottom - side)
    if a > x - 0.12 * w or a + side < x + 1.12 * w or b > y - 0.1 * h or b + side < y + 1.08 * h:
        return None
    return int(np.ceil(a)), int(np.ceil(b)), int(side) - 1


def _photo(view: _View) -> bytes | None:
    """The face and shoulders in a white frame, in the widest square that shows nobody else."""
    x, y, w, h = view.face
    inside = limits(view.image, view.face, view.words)
    if view.own is None or inside is None or inside[1] > y - 0.2 * h:
        return None
    edge = int(np.ceil(inside[1]))
    if edge or view.banded:
        head = view.own[edge : edge + max(2, int(0.03 * h)), max(0, int(x - 0.3 * w)) :]
        if head[:, : int(1.6 * w)].any():
            return None  # a band or words cut the head off
    for widest in np.arange(WIDEST, TIGHTEST - 0.01, -0.1):
        square = _square(view.face, inside, float(widest))
        if square is None:
            return None
        a, b, side = square
        window = (slice(b, b + side), slice(a, a + side))
        if view.crowd[window].mean() <= CROWD:
            return _framed(view.image[window])
    return None


def _framed(picture: np.ndarray) -> bytes:
    rim, corner = 10, 22
    photo = np.full((PHOTO, PHOTO, 3), 255, dtype=np.uint8)
    photo[rim:-rim, rim:-rim] = cv2.resize(
        picture,
        (PHOTO - 2 * rim, PHOTO - 2 * rim),
        interpolation=cv2.INTER_CUBIC if len(picture) < PHOTO else cv2.INTER_AREA,
    )
    alpha = np.zeros((PHOTO, PHOTO), dtype=np.uint8)
    cv2.rectangle(alpha, (corner, 0), (PHOTO - 1 - corner, PHOTO - 1), 255, -1)
    cv2.rectangle(alpha, (0, corner), (PHOTO - 1, PHOTO - 1 - corner), 255, -1)
    for cx in (corner, PHOTO - 1 - corner):
        for cy in (corner, PHOTO - 1 - corner):
            cv2.circle(alpha, (cx, cy), corner, 255, -1, cv2.LINE_AA)
    return _canvas(photo.astype(np.float32), alpha.astype(np.float32) / 255.0)
