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


def _quality(row: np.ndarray, crop: np.ndarray, width: int) -> float:
    """How good a picture this face would make: large, sharp, turned to the camera, and with
    room for the hair and shoulders (spec 2026-12-31)."""
    import cv2

    x, y, w, h = (float(v) for v in row[:4])
    right_eye, left_eye, nose = float(row[4]), float(row[6]), float(row[8])
    turned = abs((nose - right_eye) / max(left_eye - right_eye, 1.0) - 0.5)
    frontal = max(0.0, 1.0 - 2.0 * turned)
    detail = cv2.Laplacian(cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var()
    sharp = min(1.0, float(detail) / 100.0)
    roomy = y >= 0.35 * h and x >= 0.8 * w and x + 1.8 * w <= width
    return h * (0.3 + 0.7 * frontal) * (0.3 + 0.7 * sharp) * (1.0 if roomy else 0.4)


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
            crops.append((crop, _quality(row, crop, width), tuple(float(v) for v in row[:4])))
        if not crops:
            return []
        faces = []
        for crop, quality, box in crops:
            if crowded(box, [other for _, _, other in crops if other is not box]):
                quality *= 0.2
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
