"""One person cut out of a video frame (spec 2026-12-31 person cut-outs). SAM 2.1 small follows
the chosen face and is told which other faces to leave out; a cut that is not clean becomes a
framed photo, and a photo that would show somebody else as well becomes nothing."""

from __future__ import annotations

import logging
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import cv2
import numpy as np

logger = logging.getLogger(__name__)

CUTOUT_FILES = (
    "vision_encoder.onnx",
    "vision_encoder.onnx_data",
    "prompt_encoder_mask_decoder.onnx",
    "prompt_encoder_mask_decoder.onnx_data",
)
Box = tuple[float, float, float, float]  # x, y, width, height
CANVAS = (1080, 1920)
#: How tall the person stands, as in the version the operator chose (2026-12-31).
HEIGHT = 590
MAX_WIDTH = 620
PHOTO = 440
#: The model's own score. On 101 frames of 39 source videos (2026-12-31) this and the rules of
#: `is_clean` took 19 masks, 18 of them good; at 0.90 it was 23 with 4 bad ones.
MIN_SCORE = 0.94
#: From the top of the face to where the bust ends, in face heights.
BUST = 3.6
_SIDE = 1024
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


def _inner(mask: np.ndarray, box: Box) -> float:
    """How much of the middle of a face the mask holds."""
    x, y, w, h = box
    top, left = max(0, int(y + 0.2 * h)), max(0, int(x + 0.2 * w))
    part = mask[top : max(0, int(y + 0.8 * h)), left : max(0, int(x + 0.8 * w))]
    return float(part.mean()) if part.size else 0.0


def is_clean(score: float, mask: np.ndarray, face: Box, others: Sequence[Box]) -> bool:
    """One whole person: the chosen face and no other, in one piece, with shoulders, and not cut
    off by the top or a side of the picture. The bottom is hidden behind the video."""
    if score < MIN_SCORE or _inner(mask, face) < 0.95:
        return False
    if any(_inner(mask, other) > 0.15 for other in others):
        return False
    height = len(mask)
    if max(mask[:, 0].sum(), mask[:, -1].sum()) > 0.02 * height or mask[0].any():
        return False
    _, _, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8))
    if stats[1:, cv2.CC_STAT_AREA].max() < 0.97 * mask.sum():
        return False
    _, y, w, h = face
    chest = mask[min(height - 1, int(y + 1.9 * h))]
    return bool(chest.sum() >= 1.6 * w)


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

    def __init__(self, models_dir: Path) -> None:
        self._encoder: Any = None
        missing = [name for name in CUTOUT_FILES if not (models_dir / name).is_file()]
        if missing:
            logger.warning("cut-out model missing (%s): framed photos instead", missing[0])
            return
        import onnxruntime

        options = onnxruntime.SessionOptions()
        options.enable_cpu_mem_arena = False
        self._encoder, self._decoder = (
            onnxruntime.InferenceSession(
                str(models_dir / name), options, providers=["CPUExecutionProvider"]
            )
            for name in (CUTOUT_FILES[0], CUTOUT_FILES[2])
        )

    def picture(self, sittings: Sequence[Sitting]) -> Cutout | None:
        """The first frame that gives a clean cut-out, else the first that makes a photo of this
        person alone, else None; blocking."""
        if self._encoder is not None:
            for sitting in sittings:
                if (png := self._cut(sitting)) is not None:
                    return Cutout(png, framed=False)
        for sitting in sittings:
            if (png := _photo(sitting)) is not None:
                return Cutout(png, framed=True)
        return None

    def _cut(self, sitting: Sitting) -> bytes | None:
        height, width = sitting.image.shape[:2]
        x, y, w, h = sitting.face
        reach = 2.9 * max(w, 0.8 * h)
        left, right = max(0, int(x + w / 2 - reach)), min(width, int(x + w / 2 + reach))
        top, bottom = max(0, int(y - 1.1 * h)), min(height, int(y + 4.4 * h))
        crop = sitting.image[top:bottom, left:right]
        face = (x - left, y - top, w, h)
        others = [(a - left, b - top, c, d) for a, b, c, d in sitting.others]
        score, logits = self._mask(crop, face, others)
        logits = cv2.resize(logits, (crop.shape[1], crop.shape[0]), interpolation=cv2.INTER_CUBIC)
        mask = logits > 0
        if not is_clean(score, mask, face, others):
            return None
        rows, columns = np.flatnonzero(mask.any(axis=1)), np.flatnonzero(mask.any(axis=0))
        end = min(rows[-1] + 1, int(face[1] + BUST * h))
        window = (slice(rows[0], end), slice(columns[0], columns[-1] + 1))
        crop, logits = crop[window], logits[window]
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

    def _mask(self, crop: np.ndarray, face: Box, others: Sequence[Box]) -> tuple[float, np.ndarray]:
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
        pixels = cv2.cvtColor(cv2.resize(crop, (_SIDE, _SIDE)), cv2.COLOR_BGR2RGB)
        pixels = (pixels.astype(np.float32) / 255.0 - _MEAN) / _STD
        names = [output.name for output in self._encoder.get_outputs()]
        seen = self._encoder.run(None, {"pixel_values": pixels.transpose(2, 0, 1)[None]})
        scale = np.array([_SIDE / width, _SIDE / height], dtype=np.float32)
        scores, masks, _ = self._decoder.run(
            None,
            {
                "input_points": (np.array(points, dtype=np.float32) * scale)[None, None],
                "input_labels": np.array(labels, dtype=np.int64)[None, None],
                "input_boxes": np.zeros((1, 0, 4), dtype=np.float32),
                **dict(zip(names, seen, strict=True)),
            },
        )
        best = int(scores[0, 0].argmax())
        # The raw mask carries a fine dot pattern where the model is unsure.
        return float(scores[0, 0][best]), _without_holes(
            cv2.GaussianBlur(masks[0, 0][best], (0, 0), 1.2)
        )


def _photo(sitting: Sitting) -> bytes | None:
    """The face and shoulders in a white frame; None when somebody else would be in it."""
    height, width = sitting.image.shape[:2]
    x, y, w, h = sitting.face
    for reach in (3.0, 2.2):
        side = int(min(reach * h, height, width))
        left = int(np.clip(x + w / 2 - side / 2, 0, width - side))
        top = int(np.clip(y + h / 2 - 0.45 * side, 0, height - side))
        if any(
            max(0.0, min(a + c, left + side) - max(a, left))
            * max(0.0, min(b + d, top + side) - max(b, top))
            > 0.25 * c * d
            for a, b, c, d in sitting.others
        ):
            continue
        rim, corner = 10, 22
        photo = np.full((PHOTO, PHOTO, 3), 255, dtype=np.uint8)
        photo[rim:-rim, rim:-rim] = cv2.resize(
            sitting.image[top : top + side, left : left + side],
            (PHOTO - 2 * rim, PHOTO - 2 * rim),
            interpolation=cv2.INTER_CUBIC if side < PHOTO else cv2.INTER_AREA,
        )
        alpha = np.zeros((PHOTO, PHOTO), dtype=np.uint8)
        cv2.rectangle(alpha, (corner, 0), (PHOTO - 1 - corner, PHOTO - 1), 255, -1)
        cv2.rectangle(alpha, (0, corner), (PHOTO - 1, PHOTO - 1 - corner), 255, -1)
        for cx in (corner, PHOTO - 1 - corner):
            for cy in (corner, PHOTO - 1 - corner):
                cv2.circle(alpha, (cx, cy), corner, 255, -1, cv2.LINE_AA)
        return _canvas(photo.astype(np.float32), alpha.astype(np.float32) / 255.0)
    return None
