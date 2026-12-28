from __future__ import annotations

import asyncio
import logging
import shutil
import subprocess
import threading
import time
from pathlib import Path
from typing import Any

import pytest

from adrie_control_plane.acquisition.accounts.route import SignedOutRoute
from adrie_control_plane.acquisition.adapters.tikwm import TikWmError
from adrie_control_plane.acquisition.youtube_service import _Silent
from adrie_control_plane.attribution.ports import AttributionError, Frame
from adrie_control_plane.footage.adapters import downloader as downloader_module
from adrie_control_plane.footage.adapters import ranged
from adrie_control_plane.footage.adapters.downloader import ClipError, YtDlpClipDownloader
from adrie_control_plane.footage.adapters.vision import (
    FOOTAGE_PROMPT,
    AgnoFootageJudge,
    FootageAnswer,
    _PlainFootageAnswer,
)


def test_the_prompt_names_the_visual_and_the_stage4_classes() -> None:
    assert "{visual}" in FOOTAGE_PROMPT
    assert "commentary" in FOOTAGE_PROMPT and "reaction" in FOOTAGE_PROMPT


async def test_the_judge_asks_with_the_visual(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict[str, Any] = {}

    async def fake_run(self: Any, schema: Any, prompt: str, frames: Any) -> FootageAnswer:
        seen.update(schema=schema, prompt=prompt, frames=len(frames))
        return FootageAnswer(kind="footage", shows_object="yes", description="A flooded street.")

    monkeypatch.setattr(AgnoFootageJudge, "_run", fake_run)
    frames = [Frame(second=float(n), jpeg=b"x") for n in range(5)]
    answer = await AgnoFootageJudge("k", "m").judge(frames, "a flooded street")
    assert answer.kind == "footage"
    assert seen["schema"] is _PlainFootageAnswer and seen["frames"] == 3  # no scene unasked
    assert "a flooded street" in seen["prompt"]


async def test_a_failed_download_is_a_clip_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def boom(url: str, options: dict[str, Any]) -> None:
        raise RuntimeError("network")

    monkeypatch.setattr(downloader_module, "_run_yt_dlp", boom)
    with pytest.raises(ClipError):
        await YtDlpClipDownloader("ffmpeg").download(
            "https://www.tiktok.com/@a/video/7400000000000000001", (4.0, 24.0), tmp_path / "c.mp4"
        )
    assert list(tmp_path.iterdir()) == []


async def test_a_window_reaches_yt_dlp_and_the_file_lands(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: dict[str, Any] = {}

    def fake(url: str, options: dict[str, Any]) -> None:
        seen.update(options)
        Path(options["outtmpl"].replace("%(ext)s", "mp4")).write_bytes(b"\x00" * 64)

    monkeypatch.setattr(downloader_module, "_run_yt_dlp", fake)
    target = tmp_path / "c.mp4"
    assert (
        await YtDlpClipDownloader("ffmpeg").download("https://youtu.be/x", (4.0, 24.0), target)
        == target
    )
    assert target.read_bytes() == b"\x00" * 64
    assert seen["proxy"] == "" and seen["noprogress"] is True
    assert isinstance(seen["logger"], _Silent)
    assert seen["force_keyframes_at_cuts"] is True and "download_ranges" in seen
    assert not any(p.name.endswith(".part") for p in tmp_path.iterdir())

    seen.clear()
    await YtDlpClipDownloader("ffmpeg").download("https://youtu.be/y", None, tmp_path / "d.mp4")
    assert "download_ranges" not in seen


async def test_a_judge_failure_propagates(monkeypatch: pytest.MonkeyPatch) -> None:
    async def failing(self: Any, schema: Any, prompt: str, frames: Any) -> FootageAnswer:
        raise AttributionError("vision_unavailable")

    monkeypatch.setattr(AgnoFootageJudge, "_run", failing)
    with pytest.raises(AttributionError) as raised:
        await AgnoFootageJudge("k", "m").judge([Frame(second=1.0, jpeg=b"x")], "a street")
    assert raised.value.code == "vision_unavailable"


async def test_a_timed_out_download_stops_before_cleanup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    state = {"stopped": False}

    def fake(url: str, options: dict[str, Any]) -> None:
        scratch = Path(options["outtmpl"]).parent
        try:
            while True:
                (scratch / "clip.f137.mp4").write_bytes(b"\x00")
                for hook in options["progress_hooks"]:
                    hook({})
                time.sleep(0.01)
        except BaseException:
            state["stopped"] = True
            raise

    monkeypatch.setattr(downloader_module, "_run_yt_dlp", fake)
    with pytest.raises(ClipError):
        await YtDlpClipDownloader("ffmpeg", timeout=0.05).download(
            "https://youtu.be/x", (4.0, 24.0), tmp_path / "c.mp4"
        )
    assert state["stopped"] is True
    assert list(tmp_path.iterdir()) == []


async def test_only_the_merged_clip_counts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def fake(url: str, options: dict[str, Any]) -> None:
        Path(options["outtmpl"].replace("%(ext)s", "f137.mp4")).write_bytes(b"\x00" * 64)

    monkeypatch.setattr(downloader_module, "_run_yt_dlp", fake)
    with pytest.raises(ClipError):
        await YtDlpClipDownloader("ffmpeg").download("https://youtu.be/x", None, tmp_path / "c.mp4")
    assert list(tmp_path.iterdir()) == []


async def test_a_download_that_ignores_the_stop_is_abandoned(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    release = threading.Event()

    def stuck(url: str, options: dict[str, Any]) -> None:
        release.wait(30)

    monkeypatch.setattr(downloader_module, "_run_yt_dlp", stuck)
    monkeypatch.setattr(downloader_module, "STOP_GRACE_SECONDS", 0.05)
    try:
        with pytest.raises(ClipError):
            await asyncio.wait_for(
                YtDlpClipDownloader("ffmpeg", timeout=0.05).download(
                    "https://youtu.be/x", None, tmp_path / "c.mp4"
                ),
                5,
            )
    finally:
        release.set()


async def test_the_person_prompt_adds_the_exception_only_for_a_person(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prompts: list[str] = []

    async def fake_run(self: Any, schema: Any, prompt: str, frames: Any) -> FootageAnswer:
        prompts.append(prompt)
        return FootageAnswer(kind="footage", shows_object="yes", description="")

    monkeypatch.setattr(AgnoFootageJudge, "_run", fake_run)
    frames = [Frame(second=1.0, jpeg=b"x")]
    judge = AgnoFootageJudge("k", "m")
    await judge.judge(frames, "a speaker")
    await judge.judge(frames, "a speaker", person=True)
    assert prompts[0] == FOOTAGE_PROMPT.format(visual="a speaker")
    assert "talking to the camera" in prompts[0] and "commentary" in prompts[0]
    assert prompts[1] != prompts[0] and "a speaker" in prompts[1]
    assert "themself" in prompts[1]
    assert "talking to the camera" not in prompts[1]  # the person rule replaces that sentence


def test_the_kind_field_description_does_not_define_commentary() -> None:
    description = FootageAnswer.model_json_schema()["properties"]["kind"]["description"]
    assert "talking" not in description and "head" not in description


async def test_a_tiktok_url_is_resolved_and_the_direct_url_downloaded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: dict[str, Any] = {}
    asked: list[str] = []

    def fake(url: str, options: dict[str, Any]) -> None:
        seen.update(options, url=url)
        Path(options["outtmpl"].replace("%(ext)s", "mp4")).write_bytes(b"\x00" * 64)

    async def resolve(url: str) -> str:
        asked.append(url)
        return "https://cdn.example/direct.mp4"

    monkeypatch.setattr(downloader_module, "_run_yt_dlp", fake)
    page = "https://www.tiktok.com/@a/video/7400000000000000001"
    await YtDlpClipDownloader("ffmpeg", resolve_tiktok=resolve).download(
        page, (4.0, 24.0), tmp_path / "c.mp4"
    )
    assert asked == [page] and seen["url"] == "https://cdn.example/direct.mp4"
    assert "download_ranges" in seen and seen["proxy"] == ""


async def test_a_threads_clip_downloads_its_resolved_media(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """yt-dlp has no Threads reader; the post page names the file, signed out."""
    seen: list[str] = []

    def fake(url: str, options: dict[str, Any]) -> None:
        seen.append(url)
        Path(options["outtmpl"].replace("%(ext)s", "mp4")).write_bytes(b"\x00" * 8)

    async def resolve(url: str) -> str:
        seen.append(url)
        return "https://cdn.example/threads.mp4"

    monkeypatch.setattr(downloader_module, "_run_yt_dlp", fake)
    page = "https://www.threads.com/@a/post/AAA1"
    await YtDlpClipDownloader("ffmpeg", resolve_threads=resolve).download(
        page, None, tmp_path / "c.mp4"
    )
    assert seen == [page, "https://cdn.example/threads.mp4"]


async def test_a_failing_tiktok_resolver_is_a_clip_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def resolve(url: str) -> str:
        raise RuntimeError("cdn_unavailable")

    monkeypatch.setattr(downloader_module, "_run_yt_dlp", _refused)

    with pytest.raises(ClipError):
        await YtDlpClipDownloader("ffmpeg", resolve_tiktok=resolve).download(
            "https://vm.tiktok.com/abc/", None, tmp_path / "c.mp4"
        )
    assert list(tmp_path.iterdir()) == []


async def test_a_youtube_url_skips_the_tiktok_resolver(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: dict[str, Any] = {}

    def fake(url: str, options: dict[str, Any]) -> None:
        seen["url"] = url
        Path(options["outtmpl"].replace("%(ext)s", "mp4")).write_bytes(b"\x00" * 8)

    async def resolve(url: str) -> str:
        raise AssertionError("not for youtube")

    monkeypatch.setattr(downloader_module, "_run_yt_dlp", fake)
    await YtDlpClipDownloader("ffmpeg", resolve_tiktok=resolve).download(
        "https://youtu.be/x", None, tmp_path / "c.mp4"
    )
    assert seen["url"] == "https://youtu.be/x"


async def test_the_scene_question_is_asked_only_with_a_reference(
    monkeypatch: pytest.MonkeyPatch,
) -> None:  # spec 10.5 and 10.12
    seen: list[tuple[str, list[Frame]]] = []

    async def fake_run(self: Any, schema: Any, prompt: str, frames: Any) -> FootageAnswer:
        seen.append((prompt, list(frames)))
        return FootageAnswer(kind="footage", shows_object="yes", same_event="yes")

    monkeypatch.setattr(AgnoFootageJudge, "_run", fake_run)
    frames = [Frame(second=float(n), jpeg=b"x") for n in range(5)]
    main = Frame(second=0.0, jpeg=b"main")
    judge = AgnoFootageJudge("k", "m")
    await judge.judge(frames, "a street")
    answer = await judge.judge(frames, "a street", reference=main)
    assert "same_event" not in seen[0][0] and len(seen[0][1]) == 3
    assert "same_event" in seen[1][0] and "first image" in seen[1][0]
    assert seen[1][1][0] is main and len(seen[1][1]) == 4
    assert answer.same_event == "yes"
    assert FootageAnswer(kind="footage", shows_object="no").same_event is None  # not asked


async def test_a_background_clip_is_also_asked_for_a_suspect(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prompts: list[str] = []
    answers = iter(["yes", None])

    async def fake_run(self: Any, schema: Any, prompt: str, frames: Any) -> FootageAnswer:
        prompts.append(prompt)
        return FootageAnswer(
            kind="footage", shows_object="yes", same_event="yes", shows_suspect=next(answers)
        )

    monkeypatch.setattr(AgnoFootageJudge, "_run", fake_run)
    judge, frames = AgnoFootageJudge("k", "m"), [Frame(second=1.0, jpeg=b"x")]
    answer = await judge.judge(frames, "victims", background=True)
    assert "shows_suspect" in prompts[0] and "Answer four things." in prompts[0]
    assert answer.shows_suspect == "yes" and answer.same_event is None  # no scene was asked
    with pytest.raises(AttributionError, match="vision_unavailable"):  # never passes as "no"
        await judge.judge(frames, "victims", background=True)


async def test_an_unreferenced_check_never_carries_a_scene_answer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:  # wf_3bde7dc3: Vision filled same_event unasked and rejected clean FFI stage clips
    schemas: list[Any] = []

    async def fake_run(self: Any, schema: Any, prompt: str, frames: Any) -> FootageAnswer:
        schemas.append(schema)
        return FootageAnswer(kind="footage", shows_object="yes", same_event="yes")

    monkeypatch.setattr(AgnoFootageJudge, "_run", fake_run)
    frames = [Frame(second=1.0, jpeg=b"x")]
    judge = AgnoFootageJudge("k", "m")
    plain = await judge.judge(frames, "a street")
    scene = await judge.judge(frames, "a street", reference=Frame(second=0.0, jpeg=b"m"))
    assert "same_event" not in schemas[0].model_fields and plain.same_event is None
    assert (plain.kind, plain.shows_object) == ("footage", "yes")
    assert schemas[1] is FootageAnswer and scene.same_event == "yes"


@pytest.mark.parametrize(
    ("message", "cause"),
    [
        ("ERROR: [youtube] x: Sign in to confirm you're not a bot. Use --cookies", "bot_check"),
        ("ERROR: unable to download video data: HTTP Error 403: Forbidden", "http_403"),
        ("ERROR: HTTP Error 429: Too Many Requests", "http_429"),
        ("ERROR: something else https://www.youtube.com/watch?v=x", "DownloadError"),
    ],
)
async def test_a_download_error_names_its_cause_without_the_url(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, message: str, cause: str
) -> None:  # spec 10.8 and 10.12: a YouTube bot check shows in the causes
    from yt_dlp.utils import DownloadError

    def boom(url: str, options: dict[str, Any]) -> None:
        raise DownloadError(message)

    monkeypatch.setattr(downloader_module, "_run_yt_dlp", boom)
    with pytest.raises(ClipError) as raised:
        await YtDlpClipDownloader("ffmpeg").download(
            "https://www.youtube.com/watch?v=x", (4.0, 24.0), tmp_path / "c.mp4"
        )
    assert str(raised.value) == cause


async def test_an_answer_without_the_asked_scene_is_unusable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:  # final review, minor 12: a missing answer never passes as "no"
    from adrie_control_plane.attribution.ports import AttributionError

    async def fake_run(self: Any, schema: Any, prompt: str, frames: Any) -> FootageAnswer:
        return FootageAnswer(kind="footage", shows_object="yes")

    monkeypatch.setattr(AgnoFootageJudge, "_run", fake_run)
    frames = [Frame(second=1.0, jpeg=b"x")]
    judge = AgnoFootageJudge("k", "m")
    assert (await judge.judge(frames, "a street")).same_event is None
    with pytest.raises(AttributionError, match="vision_unavailable"):
        await judge.judge(frames, "a street", reference=Frame(second=0.0, jpeg=b"m"))


# Footage sourcing v2 (spec 2026-11-27, 3.2 and 5.1): bun for YouTube's JS, TikWm codes kept,
# and (2026-12-28) signed-out retries only: a refused leased one cost the account a day.

TIKTOK = "https://www.tiktok.com/@podmuses/video/7400000000000000001"


def _writes(url: str, options: dict[str, Any]) -> None:
    Path(options["outtmpl"].replace("%(ext)s", "mp4")).write_bytes(b"\x00" * 64)


async def test_direct_downloads_solve_youtube_js_with_bun(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: dict[str, Any] = {}

    def fake(url: str, options: dict[str, Any]) -> None:
        seen.update(options)
        _writes(url, options)

    monkeypatch.setattr(downloader_module, "_run_yt_dlp", fake)
    await YtDlpClipDownloader("ffmpeg").download(
        "https://www.youtube.com/watch?v=x", (4.0, 12.0), tmp_path / "c.mp4"
    )
    assert seen["js_runtimes"] == {"bun": {}}
    assert seen["proxy"] == ""


def _refused(url: str, options: dict[str, Any]) -> None:
    raise RuntimeError("HTTP Error 403: Forbidden")


@pytest.mark.parametrize("code", ["cdn_rate_limited", "cdn_unavailable"])
async def test_a_tikwm_failure_keeps_its_code(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, code: str, caplog: pytest.LogCaptureFixture
) -> None:
    async def resolve(url: str) -> str:
        raise TikWmError(code)  # type: ignore[arg-type]

    monkeypatch.setattr(downloader_module, "_run_yt_dlp", _refused)
    with pytest.raises(ClipError) as raised:
        await YtDlpClipDownloader("ffmpeg", resolve_tiktok=resolve).download(
            TIKTOK, None, tmp_path / "c.mp4"
        )
    assert f"cause=tikwm_{code}" in caplog.text and str(raised.value) == "http_403"
    assert "tiktok.com" not in caplog.text


async def _cdn(url: str) -> str:
    return "https://cdn.example/v.mp4"


@pytest.mark.parametrize("window", [None, (2.0, 10.0)])
async def test_a_failed_tiktok_download_takes_the_whole_page_video_signed_out(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, window: Any, caplog: pytest.LogCaptureFixture
) -> None:
    runs: list[tuple[str, dict[str, Any]]] = []
    cuts: list[tuple[float, float]] = []

    def fake(url: str, options: dict[str, Any]) -> None:
        runs.append((url, dict(options)))
        if url != TIKTOK:
            raise RuntimeError("connection reset")
        _writes(url, options)

    def cut(
        ffmpeg: str, source: Path, span: tuple[float, float], out: Path, timeout: float
    ) -> None:
        cuts.append(span)
        out.write_bytes(source.read_bytes())

    monkeypatch.setattr(downloader_module, "_run_yt_dlp", fake)
    monkeypatch.setattr(downloader_module, "_cut", cut)
    target = tmp_path / "c.mp4"
    with caplog.at_level(logging.INFO, logger=downloader_module.__name__):
        await YtDlpClipDownloader("ffmpeg", resolve_tiktok=_cdn).download(TIKTOK, window, target)
    (first, _), (page, options) = runs
    assert (first, page) == ("https://cdn.example/v.mp4", TIKTOK)
    assert options["proxy"] == "" and "cookiefile" not in options
    assert "download_ranges" not in options  # a span read from the site stalls, the file does not
    assert cuts == ([window] if window else [])
    assert [path.name for path in tmp_path.iterdir()] == ["c.mp4"]
    assert "footage download fallback platform=tiktok cause=RuntimeError" in caplog.text
    assert "tiktok.com" not in caplog.text


async def test_a_real_cut_keeps_the_span(tmp_path: Path) -> None:
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        pytest.skip("ffmpeg")
    source, out = tmp_path / "s.mp4", tmp_path / "o.mp4"
    make = f"{ffmpeg} -v error -f lavfi -i testsrc=d=6:s=64x64:r=10 -pix_fmt yuv420p {source}"
    subprocess.run(make.split(), check=True)
    downloader_module._cut(ffmpeg, source, (2.0, 5.0), out, 30.0)
    probe = subprocess.run([ffmpeg, "-i", str(out)], capture_output=True, text=True, check=False)
    assert "Duration: 00:00:03.0" in probe.stderr


async def test_a_stalled_tiktok_download_leaves_time_for_the_page(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The stalled one does not hear the stop, as ffmpeg's reads of a site do not."""
    release = threading.Event()

    def fake(url: str, options: dict[str, Any]) -> None:
        if url != TIKTOK:
            release.wait(30)
            return
        _writes(url, options)

    monkeypatch.setattr(downloader_module, "_run_yt_dlp", fake)
    monkeypatch.setattr(downloader_module, "FIRST_TRY_SECONDS", 0.05)
    monkeypatch.setattr(downloader_module, "SHORT_GRACE_SECONDS", 0.05)
    monkeypatch.setattr(downloader_module, "MIN_FALLBACK_SECONDS", 1.0)
    target = tmp_path / "c.mp4"
    try:
        await asyncio.wait_for(
            YtDlpClipDownloader("ffmpeg", resolve_tiktok=_cdn).download(TIKTOK, None, target), 5
        )
    finally:
        release.set()
    assert target.is_file()


async def test_a_slow_resolver_does_not_use_up_the_page_download(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def slow(url: str) -> str:
        await asyncio.sleep(30)
        return "never"

    monkeypatch.setattr(downloader_module, "_run_yt_dlp", _writes)
    monkeypatch.setattr(downloader_module, "FIRST_TRY_SECONDS", 0.05)
    target = tmp_path / "c.mp4"
    await asyncio.wait_for(
        YtDlpClipDownloader("ffmpeg", resolve_tiktok=slow).download(TIKTOK, None, target), 5
    )
    assert target.is_file()


async def test_too_little_time_left_skips_the_page(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    urls: list[str] = []

    def fake(url: str, options: dict[str, Any]) -> None:
        urls.append(url)
        raise RuntimeError("HTTP Error 403: Forbidden")

    monkeypatch.setattr(downloader_module, "_run_yt_dlp", fake)
    with pytest.raises(ClipError) as raised:
        await YtDlpClipDownloader("ffmpeg", timeout=5.0, resolve_tiktok=_cdn).download(
            TIKTOK, None, tmp_path / "c.mp4"
        )
    assert str(raised.value) == "http_403" and urls == ["https://cdn.example/v.mp4"]


async def _rotating() -> str | None:
    return "http://user:secret@gw.dataimpulse.com:823"


BOT = "Sign in to confirm you\u2019re not a bot"


class YouTube:
    """YouTube by address: the first `passing` ways through the proxy describe the video, and the
    first `broken` files read are refused."""

    def __init__(self, passing: int, message: str = BOT, broken: int = 0) -> None:
        self.passing = passing
        self.message = message
        self.broken = broken
        self.asked: list[str] = []
        self.read: list[tuple[str, Any]] = []
        self.good: list[str] = []
        self.lock = threading.Lock()

    def describe(self, url: str, options: dict[str, Any]) -> dict[str, Any]:
        way = options["proxy"]
        assert "cookiefile" not in options and options["js_runtimes"] == {"bun": {}}
        assert options["extractor_retries"] == 0  # another address is the retry
        with self.lock:
            self.asked.append(way)
            if way and len(self.good) < self.passing:
                self.good.append(way)
                return {"url": f"https://media.example/{len(self.good)}"}
        raise RuntimeError(self.message)

    def span(self, info: dict[str, Any], proxy: str, window: Any, out: Path, **_: Any) -> float:
        with self.lock:
            self.read.append((proxy, window))
            if len(self.read) <= self.broken:
                raise ranged.RangeError("http_403")
        out.write_bytes(b"\x00" * 64)
        return 3.0


def _youtube(monkeypatch: pytest.MonkeyPatch, site: YouTube) -> YtDlpClipDownloader:
    monkeypatch.setattr(downloader_module, "_describe", site.describe)
    monkeypatch.setattr(downloader_module, "read_span", site.span)
    return YtDlpClipDownloader("ffmpeg", route=SignedOutRoute(_rotating))


async def test_a_youtube_clip_is_read_from_the_answer_of_a_fresh_address(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Asking twice is refused half the time, even from the address that just answered."""
    site = YouTube(passing=1)
    cuts: list[Any] = []

    def cut(ffmpeg: str, source: Path, span: Any, out: Path, timeout: float) -> None:
        cuts.append(span)
        out.write_bytes(source.read_bytes())

    monkeypatch.setattr(downloader_module, "_cut", cut)
    target = tmp_path / "c.mp4"
    await _youtube(monkeypatch, site).download("https://youtu.be/abc", (4.0, 24.0), target)
    assert "" in site.asked and len(site.asked) == len(set(site.asked)) == 4
    assert site.read == [(site.good[0], (4.0, 24.0))]
    assert cuts == [(1.0, 21.0)]  # what was read starts at the keyframe before, at 3.0
    assert [path.name for path in tmp_path.iterdir()] == ["c.mp4"]


async def test_a_refused_youtube_file_is_read_through_another_answer(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    site = YouTube(passing=9, broken=1)
    await _youtube(monkeypatch, site).download("https://youtu.be/abc", None, tmp_path / "c.mp4")
    assert len(site.asked) == 4 and len({way for way, _ in site.read}) == 2
    assert "footage download fallback platform=youtube cause=http_403" in caplog.text
    assert "youtu.be" not in caplog.text and "media.example" not in caplog.text


async def test_refused_addresses_are_replaced_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    site = YouTube(passing=0)
    with pytest.raises(ClipError, match="bot_check"):
        await _youtube(monkeypatch, site).download("https://youtu.be/abc", None, tmp_path / "c.mp4")
    assert len(site.asked) == 8 and site.read == []


async def test_a_video_that_is_gone_is_not_asked_for_again(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    site = YouTube(passing=0, message="Video unavailable")
    with pytest.raises(ClipError, match="RuntimeError"):
        await _youtube(monkeypatch, site).download("https://youtu.be/abc", None, tmp_path / "c.mp4")
    assert len(site.asked) == 4


async def test_a_stalled_youtube_file_ends_with_the_clip(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    stopped = threading.Event()

    def stalled(info: Any, proxy: str, window: Any, out: Path, stop: threading.Event) -> float:
        stop.wait(30)
        stopped.set()
        raise ranged.RangeError("stopped")

    downloader = _youtube(monkeypatch, YouTube(passing=9))
    monkeypatch.setattr(downloader_module, "read_span", stalled)
    downloader._timeout = 0.3
    with pytest.raises(ClipError, match="TimeoutError"):
        await asyncio.wait_for(
            downloader.download("https://youtu.be/abc", None, tmp_path / "c.mp4"), 5
        )
    assert stopped.is_set() and list(tmp_path.iterdir()) == []


def _picked(options: dict[str, Any], sizes: list[tuple[int, int]], *, joined: bool) -> str:
    """The picture yt-dlp itself chooses with `options` among H.264 files of `sizes`."""
    from yt_dlp import YoutubeDL

    def file(name: str, **more: Any) -> dict[str, Any]:
        url = f"https://h/{name}.mp4"
        return {"format_id": name, "url": url, "protocol": "https", "ext": "mp4", **more}

    sound = "mp4a.40.2" if joined else "none"
    formats = [
        file(f"{w}x{h}", width=w, height=h, vcodec="avc1.64", acodec=sound) for w, h in sizes
    ]
    if not joined:
        formats.insert(0, file("sound", vcodec="none", acodec="mp4a.40.2") | {"ext": "m4a"})
    info = {"id": "x", "title": "x", "extractor": "t", "extractor_key": "T", "formats": formats}
    keep = {k: options[k] for k in ("format", "format_sort") if k in options}
    with YoutubeDL({"quiet": True, "logger": _Silent(), **keep}) as ydl:
        chosen = ydl.process_video_result(info, download=False)
    return str((chosen.get("requested_formats") or [chosen])[0]["format_id"])


UPRIGHT = [(360, 640), (720, 1280), (1080, 1920)]
WIDE = [(640, 360), (1280, 720), (1920, 1080)]


@pytest.mark.parametrize(
    ("limit", "sizes", "expected"),
    [
        (720, UPRIGHT, "720x1280"),  # every Short came as 360x640 (2026-12-28)
        (720, WIDE, "1280x720"),
        (1080, UPRIGHT, "1080x1920"),
        (720, [(360, 640), (1080, 1920)], "360x640"),
    ],
)
async def test_a_youtube_clip_is_limited_by_its_short_side(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    limit: int,
    sizes: list[tuple[int, int]],
    expected: str,
) -> None:
    seen: list[dict[str, Any]] = []

    async def lookup() -> str | None:
        return None

    def describe(url: str, options: dict[str, Any]) -> dict[str, Any]:
        seen.append(options)
        return {}

    def read(info: dict[str, Any], way: str, window: object, out: Path, stop: object) -> float:
        out.write_bytes(b"x")
        return 0.0

    monkeypatch.setattr(downloader_module, "_describe", describe)
    monkeypatch.setattr(downloader_module, "read_span", read)
    clips = YtDlpClipDownloader("ffmpeg", route=SignedOutRoute(lookup), short_side=limit)
    await clips.download("https://youtu.be/x", None, tmp_path / "c.mp4")
    assert _picked(seen[0], sizes, joined=False) == expected


@pytest.mark.parametrize(
    ("sizes", "expected"),
    [(UPRIGHT, "720x1280"), (WIDE, "1280x720"), ([(320, 568), (720, 1280)], "720x1280")],
)
async def test_an_upright_x_clip_is_not_the_small_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, sizes: list[tuple[int, int]], expected: str
) -> None:
    """Nine of twelve stored X clips were 320 or 384 wide; three of four posts offer 720x1280."""
    seen: list[dict[str, Any]] = []

    def fake(url: str, options: dict[str, Any]) -> None:
        seen.append(options)
        Path(options["outtmpl"].replace("%(ext)s", "mp4")).write_bytes(b"x")

    monkeypatch.setattr(downloader_module, "_run_yt_dlp", fake)
    await YtDlpClipDownloader("ffmpeg").download(
        "https://x.com/a/status/1", None, tmp_path / "c.mp4"
    )
    assert _picked(seen[0], sizes, joined=True) == expected
