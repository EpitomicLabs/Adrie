"""Faces of a video (spec 2026-11-15, 10.12): YuNet finds them at 1 fps, each is aligned to the
ArcFace 112 px template and embedded with ArcFace r50 (InsightFace buffalo_l). Both models are
baked into the worker image; a missing file is an explicit error."""

from __future__ import annotations

import functools
from pathlib import Path

import numpy as np

from adrie_control_plane.footage.faces import DETECT_SCORE, FACE_FPS, MIN_FACE, Face

FACE_FILES = ("yunet.onnx", "arcface.onnx")
CROP_SIZE = 112
THUMB_SIZE = 96
#: YuNet finds faces up to about 300 px; a photo from a camera holds far larger ones.
PHOTO_SIDE = 1280
# Where ArcFace expects the eyes, nose and mouth corners in its 112 px crop (InsightFace).
ARCFACE_POINTS = np.array(
    [
        [38.2946, 51.6963],
        [73.5318, 51.5014],
        [56.0252, 71.7366],
        [41.5493, 92.3655],
        [70.7299, 92.2041],
    ],
    dtype=np.float32,
)


def similarity(source: np.ndarray, target: np.ndarray) -> np.ndarray:
    """The 2x3 rotation, scale and shift that best maps `source` points onto `target` (Umeyama,
    least squares), as InsightFace's alignment estimates it."""
    mean_s, mean_t = source.mean(axis=0), target.mean(axis=0)
    centred_s, centred_t = source - mean_s, target - mean_t
    u, singular, vt = np.linalg.svd(centred_t.T @ centred_s / len(source))
    sign = np.eye(2)
    if np.linalg.det(u) * np.linalg.det(vt) < 0:
        sign[1, 1] = -1
    rotation = u @ sign @ vt
    scale = float((singular * np.diag(sign)).sum() / centred_s.var(axis=0).sum())
    shift = mean_t - scale * rotation @ mean_s
    return np.hstack([scale * rotation, shift[:, None]]).astype(np.float32)


def crowded(box: tuple[float, ...], others: list[tuple[float, ...]]) -> bool:
    """Whether another face is so close that its owner touches this one's picture."""
    x, y, w, h = box
    return any(
        max(abs(a + c / 2 - x - w / 2), abs(b + d / 2 - y - h / 2)) < 2 * h for a, b, c, d in others
    )


def _quality(row: np.ndarray, frame: np.ndarray) -> float:
    """How good a picture this face would make, from 0 to 1: large, sharp and turned to the
    camera. 0 for a face in the dark, washed out, blurred, or seen from the side: of 99
    such pictures shown to a blind judge few were fit to publish (2026-12-31)."""
    import cv2

    x, y, w, h = (float(v) for v in row[:4])
    right_eye, left_eye, nose = float(row[4]), float(row[6]), float(row[8])
    turned = abs((nose - right_eye) / max(left_eye - right_eye, 1.0) - 0.5)
    frontal = max(0.0, 1.0 - 2.0 * turned)
    top, left = max(0, int(y)), max(0, int(x))
    gray = cv2.cvtColor(frame[top : int(y) + int(h), left : int(x) + int(w)], cv2.COLOR_BGR2GRAY)
    darkest, low, middle, high = np.percentile(gray, (1, 5, 50, 95))
    # At one size the detail of two faces can be compared.
    size = (max(1, 170 * gray.shape[1] // gray.shape[0]), 170)
    how = cv2.INTER_AREA if len(gray) > 170 else cv2.INTER_CUBIC
    same = cv2.resize(gray, size, interpolation=how).astype(np.float32)
    sharp = float(cv2.Laplacian(same, cv2.CV_32F).var() / max(float(same.var()), 1.0)) * 1000.0
    # Below this a blind judge called the face blurred at the size the video shows it.
    detail = min(1.0, sharp / 40.0) * min(1.0, h / 120.0)
    if not 45 <= middle <= 205 or high - low < 85 or detail < 0.6 or frontal < 0.4:
        return 0.0
    # Eyes and nostrils are dark, unless the next picture already lies over them. A brightly lit
    # face looks the same, so the frame is not refused: any other of this person goes first.
    faded = 0.5 if darkest > 68 else 1.0
    return faded * (0.3 + 0.7 * frontal) * detail


@functools.cache
def shared_reader(models_dir: Path) -> FaceReader:
    """One reader per worker: the subject stage and the screening share its ArcFace session
    (final review, 5: two sessions held two copies of the model)."""
    return FaceReader(models_dir)


class FaceReader:
    def __init__(self, models_dir: Path) -> None:
        import onnxruntime

        missing = [name for name in FACE_FILES if not (models_dir / name).is_file()]
        if missing:
            raise FileNotFoundError(f"face models missing: {', '.join(missing)}")
        self._yunet = str(models_dir / "yunet.onnx")
        self._session = onnxruntime.InferenceSession(
            str(models_dir / "arcface.onnx"), providers=["CPUExecutionProvider"]
        )
        self._input = self._session.get_inputs()[0].name

    def faces(self, path: Path, start: float = 0.0, duration: float | None = None) -> list[Face]:
        """Every face of at least MIN_FACE px, one frame a second from `start`; blocking."""
        import cv2

        # The detector keeps each frame's size, so every read has its own; the ArcFace
        # session is shared, and onnxruntime runs it from several threads.
        detector = cv2.FaceDetectorYN.create(self._yunet, "", (320, 320), DETECT_SCORE)
        capture = cv2.VideoCapture(str(path))
        try:
            rate = capture.get(cv2.CAP_PROP_FPS) or 25.0
            step = max(1, round(rate / FACE_FPS))
            if start:
                capture.set(cv2.CAP_PROP_POS_MSEC, start * 1000.0)
            found: list[Face] = []
            index = 0
            while True:
                at = index / rate
                if duration is not None and at > duration:
                    break
                if index % step:
                    if not capture.grab():  # skipped frames are not decoded
                        break
                else:
                    ok, frame = capture.read()
                    if not ok:
                        break
                    found += self._frame_faces(detector, frame, start + at)
                index += 1
            return found
        finally:
            capture.release()

    def across(self, path: Path, most: int) -> tuple[list[Face], float]:
        """The faces of at most `most` frames from end to end, and the seconds between them."""
        import cv2

        capture = cv2.VideoCapture(str(path))
        try:
            rate = capture.get(cv2.CAP_PROP_FPS) or 25.0
            every = capture.get(cv2.CAP_PROP_FRAME_COUNT) / rate / most
            if every <= 1.0:
                return self.faces(path, 0.0, most), 1.0
            detector = cv2.FaceDetectorYN.create(self._yunet, "", (320, 320), DETECT_SCORE)
            found: list[Face] = []
            for index in range(most):
                # A jump costs the same in a stream of hours, where reading on would not.
                capture.set(cv2.CAP_PROP_POS_MSEC, index * every * 1000.0)
                ok, frame = capture.read()
                if ok:
                    found += self._frame_faces(detector, frame, index * every)
            return found, every
        finally:
            capture.release()

    def frame(self, path: Path, at: float) -> tuple[np.ndarray | None, list[Face]]:
        """One frame of a video, or a photo, with the faces in it; None when it cannot be read."""
        import cv2

        image = cv2.imread(str(path))
        if image is None:
            capture = cv2.VideoCapture(str(path))
            try:
                capture.set(cv2.CAP_PROP_POS_MSEC, at * 1000.0)
                image = capture.read()[1]
            finally:
                capture.release()
        elif (longest := max(image.shape[:2])) > PHOTO_SIDE:
            shrink = PHOTO_SIDE / longest
            image = cv2.resize(image, None, fx=shrink, fy=shrink, interpolation=cv2.INTER_AREA)
        if image is None:
            return None, []
        detector = cv2.FaceDetectorYN.create(self._yunet, "", (320, 320), DETECT_SCORE)
        return image, self._frame_faces(detector, image, at)

    def _frame_faces(self, detector: object, frame: np.ndarray, at: float) -> list[Face]:
        import cv2

        height, width = frame.shape[:2]
        detector.setInputSize((width, height))  # type: ignore[attr-defined]
        _, detected = detector.detect(frame)  # type: ignore[attr-defined]
        crops = []
        for row in detected if detected is not None else []:
            if min(row[2], row[3]) < MIN_FACE:
                continue
            matrix = similarity(row[4:14].reshape(5, 2).astype(np.float32), ARCFACE_POINTS)
            crop = cv2.warpAffine(frame, matrix, (CROP_SIZE, CROP_SIZE))
            crops.append((crop, _quality(row, frame), tuple(float(v) for v in row[:4])))
        if not crops:
            return []
        faces = []
        for crop, quality, box in crops:
            if crowded(box, [other for _, _, other in crops if other is not box]):
                quality *= 0.4
            # The buffalo_l export fixes its batch at one face.
            blob = cv2.dnn.blobFromImage(
                crop, 1 / 127.5, (CROP_SIZE, CROP_SIZE), (127.5, 127.5, 127.5), swapRB=True
            )
            vector = self._session.run(None, {self._input: blob})[0][0]
            vector = vector / max(float(np.linalg.norm(vector)), 1e-9)
            thumb = cv2.imencode(".jpg", cv2.resize(crop, (THUMB_SIZE, THUMB_SIZE)))[1].tobytes()
            faces.append(
                Face(
                    second=int(at),
                    embedding=vector.astype(np.float32),
                    crop=thumb,
                    at=at,
                    quality=quality,
                    box=box,
                )
            )
        return faces
