"""ffmpeg frames at a second, ffprobe durations, and RapidOCR box geometry."""

from __future__ import annotations

import io
import shutil
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import pytest

from adrie_control_plane.attribution.ports import Frame

FFMPEG = shutil.which("ffmpeg")
FFPROBE = shutil.which("ffprobe")


def _require_module(name: str) -> None:
    # Operator, 2026-10-11/13: a required tool missing is a failure, never a skip.
    import importlib.util

    if importlib.util.find_spec(name) is None:
        pytest.fail(f"{name} is required for this test and is not installed")


def _require(binary: str | None, name: str) -> str:
    # Operator, 2026-10-11: a missing ffmpeg is an error, never a skip.
    if binary is None:
        pytest.fail(f"{name} is required for this test and is not installed")
    return binary


@pytest.fixture
def clip(tmp_path: Path) -> Path:
    video = tmp_path / "clip.mp4"
    subprocess.run(
        [
            _require(FFMPEG, "ffmpeg"),
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "testsrc=duration=4:size=1080x1920:rate=10",
            "-pix_fmt",
            "yuv420p",
            str(video),
        ],
        check=True,
    )
    return video


@pytest.mark.asyncio
async def test_frame_at_returns_one_jpeg_at_the_requested_width(clip: Path) -> None:
    from PIL import Image

    from adrie_control_plane.attribution.adapters.frames import FfmpegFrameSource

    frame = await FfmpegFrameSource(_require(FFMPEG, "ffmpeg")).frame_at(clip, 2.0, width=720)

    assert frame.second == 2.0
    with Image.open(io.BytesIO(frame.jpeg)) as image:
        assert image.size == (720, 1280)


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["JPEG", "PNG", "WEBP"])
async def test_frame_at_zero_reads_a_photo(tmp_path: Path, kind: str) -> None:
    # Until 2026-12-27 ffmpeg gave no frame for a JPEG behind `-ss 0`: every creator photo was lost.
    from PIL import Image

    from adrie_control_plane.attribution.adapters.frames import FfmpegFrameSource

    photo = tmp_path / f"photo.{'jpg' if kind == 'JPEG' else kind.lower()}"
    Image.new("RGB", (1080, 1440), (200, 30, 30)).save(photo, kind)
    frame = await FfmpegFrameSource(_require(FFMPEG, "ffmpeg")).frame_at(photo, 0.0, width=360)

    assert frame.second == 0.0
    with Image.open(io.BytesIO(frame.jpeg)) as image:
        assert image.size == (360, 480)


@pytest.mark.asyncio
async def test_frame_at_past_the_end_raises_frame_error(clip: Path) -> None:
    from adrie_control_plane.attribution.adapters.frames import FfmpegFrameSource, FrameError

    with pytest.raises(FrameError):
        await FfmpegFrameSource(_require(FFMPEG, "ffmpeg")).frame_at(clip, 99.0, width=720)


@pytest.mark.asyncio
async def test_frame_at_without_ffmpeg_raises_tool_missing(clip: Path) -> None:
    from adrie_control_plane.attribution.adapters.frames import FfmpegFrameSource, ToolMissing

    with pytest.raises(ToolMissing) as raised:
        await FfmpegFrameSource("/nonexistent/ffmpeg").frame_at(clip, 1.0, width=720)
    assert raised.value.code == "ffmpeg_missing"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("filename", "reported"), [("tail.mp4", None), ("tail.mp4", 5.385), ("tail.mkv", None)]
)
async def test_ocr_samples_the_picture_before_an_audio_tail(
    tmp_path: Path, filename: str, reported: float | None
) -> None:
    from adrie_control_plane.assembly.ocr import analyze_main_ocr
    from adrie_control_plane.attribution.adapters.frames import FfmpegFrameSource, FfprobeDuration

    # The Cideng clip had 158 frames at 30 fps but the file ran to 5.385 s.
    video = tmp_path / filename
    subprocess.run(
        [
            _require(FFMPEG, "ffmpeg"),
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "color=size=160x90:rate=30:duration=5.2666",
            "-f",
            "lavfi",
            "-i",
            "sine=duration=5.385",
            "-c:a",
            "pcm_s16le" if filename.endswith(".mkv") else "aac",
            str(video),
        ],
        check=True,
    )
    probe = FfprobeDuration(_require(FFPROBE, "ffprobe"))
    assert await probe.duration(video) == pytest.approx(5.385, abs=0.002)
    seconds = []

    class Reader:
        async def read(self, frame: Frame):
            seconds.append(frame.second)
            return []

    result = await analyze_main_ocr(
        video,
        reported,
        frames=FfmpegFrameSource(_require(FFMPEG, "ffmpeg")),
        probe=probe,
        text=Reader(),
        max_frames=12,
        now=datetime.now(UTC),
    )
    assert result.valid_frames == result.requested_frames == len(set(seconds)) == 12
    assert 5.2 < max(seconds) < 158 / 30


@pytest.mark.asyncio
async def test_picture_end_uses_the_input_clock_and_declines_ambiguous_tracks(
    tmp_path: Path,
) -> None:
    from adrie_control_plane.attribution.adapters.frames import FfprobeDuration

    ffmpeg = _require(FFMPEG, "ffmpeg")
    probe = FfprobeDuration(_require(FFPROBE, "ffprobe"))
    # The picture starts one second into the file and lasts two seconds.
    video = tmp_path / "offset.mp4"
    subprocess.run(
        [
            ffmpeg,
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "color=size=160x90:duration=2",
            "-f",
            "lavfi",
            "-i",
            "sine=duration=4",
            "-vf",
            "setpts=PTS+1/TB",
            "-fps_mode",
            "passthrough",
            str(video),
        ],
        check=True,
    )
    assert await probe.ocr_timing(video) == pytest.approx((3.0, 4.0))
    for filename, maps in (("multi.mp4", ["-map", "0:v", "-map", "0:v"]), ("offset.mkv", [])):
        remux = tmp_path / filename
        subprocess.run(
            [ffmpeg, "-v", "error", "-i", str(video), *maps, "-c", "copy", str(remux)], check=True
        )
        if filename == "offset.mkv":
            assert await probe.ocr_timing(remux) == pytest.approx((3.0, 4.0), abs=0.04)
        else:
            assert await probe.ocr_timing(remux) is None
        assert await probe.duration(remux) > 0


@pytest.mark.asyncio
async def test_ffprobe_reads_the_duration(clip: Path) -> None:
    from adrie_control_plane.attribution.adapters.frames import FfprobeDuration

    duration = await FfprobeDuration(_require(FFPROBE, "ffprobe")).duration(clip)

    assert duration == pytest.approx(4.0, abs=0.05)


@pytest.mark.asyncio
async def test_ffprobe_failures_are_told_apart(tmp_path: Path) -> None:
    from adrie_control_plane.attribution.adapters.frames import (
        DurationError,
        FfprobeDuration,
        ToolMissing,
    )

    with pytest.raises(ToolMissing) as raised:
        await FfprobeDuration("/nonexistent/ffprobe").duration(tmp_path / "x.mp4")
    assert raised.value.code == "ffprobe_missing"
    with pytest.raises(DurationError):
        await FfprobeDuration(_require(FFPROBE, "ffprobe")).duration(tmp_path / "missing.mp4")


@pytest.mark.asyncio
async def test_rapidocr_boxes_carry_left_and_right() -> None:
    _require_module("rapidocr")
    from PIL import Image, ImageDraw, ImageFont

    from adrie_control_plane.attribution.adapters.ocr import RapidOcrReader

    image = Image.new("RGB", (720, 1280), "white")
    ImageDraw.Draw(image).text(
        (400, 600), "KABAR TERKINI", fill="black", font=ImageFont.load_default(size=40)
    )
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=90)

    boxes = await RapidOcrReader(angle=False).read(Frame(0.0, buffer.getvalue()))

    found = [box for box in boxes if "TERKINI" in box.text]
    assert found, [box.text for box in boxes]
    assert 0.5 < found[0].left < found[0].right <= 1.0
    assert 0.4 < found[0].top < found[0].bottom < 0.55


def test_rapidocr_runs_on_two_threads(monkeypatch: pytest.MonkeyPatch) -> None:
    # Default ONNX Runtime threads take every core; four parallel reads cost 4x the CPU for the
    # same wall time and starved the Temporal workflow thread (2026-10-16).
    _require_module("rapidocr")
    import rapidocr

    from adrie_control_plane.attribution.adapters.ocr import RapidOcrReader

    built: list[dict[str, object]] = []
    monkeypatch.setattr(rapidocr, "RapidOCR", lambda params=None: built.append(params or {}))
    RapidOcrReader()._get()
    assert built == [
        {
            "EngineConfig.onnxruntime.intra_op_num_threads": 2,
            "EngineConfig.onnxruntime.inter_op_num_threads": 1,
        }
    ]
