"""Download a footage clip, or only its window, always signed out: a refused download through an
account cost that account a day's pause (2026-12-28). A YouTube clip is read from the answer of an
address YouTube accepts; a TikTok clip that fails is taken whole from its page and cut here. The
file lands through `.part` and `os.replace`."""

from __future__ import annotations

import asyncio
import logging
import os
import shutil
import subprocess
import tempfile
import threading
import time
from collections.abc import Awaitable, Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from adrie_control_plane.acquisition.accounts.route import SignedOutRoute
from adrie_control_plane.acquisition.adapters.tikwm import TikWmError
from adrie_control_plane.acquisition.platforms import platform_of
from adrie_control_plane.acquisition.youtube_service import STOP_GRACE_SECONDS, _Silent
from adrie_control_plane.footage.adapters.ranged import RangeError, read_span

logger = logging.getLogger(__name__)

FORMAT = "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/b"
#: The largest short side of a clip, as yt-dlp's `res` sorts: 1280x720 and 720x1280 alike. A limit
#: on the height gave upright clips 360x640 and 320x568 (2026-12-28).
SHORT_SIDE = 720
TIMEOUT_SECONDS = 75.0
#: A TikTok clip's first try leaves at least 30 s for its page: six whole clips took 6 to 38 s.
FIRST_TRY_SECONDS = 40.0
MIN_FALLBACK_SECONDS = 10.0
#: How long a try that has a successor may take to stop. It keeps to its own scratch folder.
SHORT_GRACE_SECONDS = 5.0
#: What the parts reader takes: H.264, which it can copy, in files served over plain HTTP.
YOUTUBE_FORMAT = (
    "bv*[ext=mp4][vcodec^=avc1][protocol=https]+ba[ext=m4a][protocol=https]"
    "/b[ext=mp4][protocol=https]"
)
#: Addresses asked at once, next to the direct way. On 2026-12-28 between a quarter and a half
#: of them answered, after 3 to 30 s: the mobile proxy's speed changes by the hour.
FRESH_ADDRESSES = 3
ANSWER_SECONDS = 20.0
#: Kept for cutting the window after a read, which may use all the rest: the proxy itself gave
#: 70 to 120 KB/s at worst, and a new address costs a new ask. A dead line ends after 8 s.
CUT_SECONDS = 8.0
#: The causes that say an address is refused, not that the video is gone.
BLOCKED_CAUSES = frozenset({"bot_check", "http_403", "http_429"})


class ClipError(Exception):
    """The clip could not be downloaded: a media failure of this candidate only. Its message is
    a cause with no URL (spec 10.8)."""


# yt-dlp's messages carry the URL; the cause keeps only what they say (spec 10.8 and 10.12).
CAUSES = (
    ("confirm you", "bot_check"),
    ("http error 403", "http_403"),
    ("http error 429", "http_429"),
)


def cause_of(error: BaseException) -> str:
    text = str(error).lower()
    return next((cause for marker, cause in CAUSES if marker in text), type(error).__name__)


class _Stopped(Exception):
    """Raised from a yt-dlp hook to end a download its caller abandoned."""


def _describe(url: str, options: dict[str, Any]) -> dict[str, Any]:
    from yt_dlp import YoutubeDL

    with YoutubeDL(options) as ydl:
        return ydl.extract_info(url, download=False)  # type: ignore[no-any-return]


def _run_yt_dlp(url: str, options: dict[str, Any]) -> None:
    from yt_dlp import YoutubeDL

    with YoutubeDL(options) as ydl:
        ydl.download([url])


def _cut(ffmpeg: str, source: Path, span: tuple[float, float], out: Path, timeout: float) -> None:
    subprocess.run(
        [
            *(ffmpeg, "-nostdin", "-v", "error", "-y", "-ss", str(span[0]), "-to", str(span[1])),
            *("-i", str(source), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20"),
            *("-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", "-f", "mp4"),
            str(out),
        ],
        check=True,
        capture_output=True,
        timeout=timeout,
    )


class YtDlpClipDownloader:
    def __init__(
        self,
        ffmpeg: str,
        timeout: float = TIMEOUT_SECONDS,
        resolve_tiktok: Callable[[str], Awaitable[str]] | None = None,
        resolve_threads: Callable[[str], Awaitable[str]] | None = None,
        route: SignedOutRoute | None = None,
        short_side: int = SHORT_SIDE,
    ) -> None:
        self._size = f"res:{short_side}"
        self._ffmpeg = shutil.which(ffmpeg) or ffmpeg
        self._timeout = timeout
        # TikWm names a TikTok clip's file; yt-dlp has no Threads reader at all.
        self._resolvers = {"tiktok": resolve_tiktok, "threads": resolve_threads}
        self._route = route  # YouTube's other addresses
        # Each ask holds a thread for seconds; the shared pool has only a few on a small host.
        self._asking = ThreadPoolExecutor(12, "footage-ask")

    async def download(self, url: str, window: tuple[float, float] | None, target: Path) -> Path:
        target.parent.mkdir(parents=True, exist_ok=True)
        # One budget for all tries: the clip's checks still need time after the download.
        deadline = time.monotonic() + self._timeout
        platform = platform_of(url)
        if platform == "youtube" and self._route is not None:
            return await self._youtube(self._route, url, window, target, deadline)
        paged = platform == "tiktok"
        first = min(deadline, time.monotonic() + FIRST_TRY_SECONDS) if paged else deadline
        try:
            direct = url
            resolve = self._resolvers.get(platform or "")
            if resolve is not None:
                direct = await self._direct(resolve, url, first - time.monotonic())
            with _scratch(target) as scratch:
                return await self._attempt(
                    direct,
                    window,
                    scratch,
                    target,
                    first - time.monotonic(),
                    grace=SHORT_GRACE_SECONDS if paged else None,
                )
        except ClipError as error:
            if not paged or deadline - time.monotonic() < MIN_FALLBACK_SECONDS:
                raise
            logger.warning("footage download fallback platform=%s cause=%s", platform, error)
        return await self._whole(url, window, target, deadline)

    async def _whole(
        self, url: str, window: tuple[float, float] | None, target: Path, deadline: float
    ) -> Path:
        """The page's own file, then the window cut here: reading a window from the site can
        stall where the whole file takes seconds (measured 2026-12-28)."""
        with _scratch(target) as scratch:
            # Browsers do not play the H.265 files TikTok also offers.
            extra = {"format_sort": ["vcodec:h264", self._size]}
            path = await self._attempt(
                url, None, scratch, scratch / "whole.mp4", deadline - time.monotonic(), extra
            )
            if window is not None:
                path = await self._cut_to(window, path, scratch, deadline)
            os.replace(path, target)
        return target

    async def _youtube(
        self,
        route: SignedOutRoute,
        url: str,
        window: tuple[float, float] | None,
        target: Path,
        deadline: float,
    ) -> Path:
        """Ask through a few addresses at once and read the clip from the first answer that
        serves it. The same address may refuse a second ask, so an answer is used, not repeated."""
        failed = ClipError("TimeoutError")
        for _ in range(2):
            ways = ["", *await route.fresh(FRESH_ADDRESSES)]
            asked = [asyncio.create_task(self._ask(url, way, deadline)) for way in ways]
            again = False
            try:
                for answer in asyncio.as_completed(asked):
                    try:
                        way, info = await answer
                    except ClipError as error:
                        if str(error) in BLOCKED_CAUSES:
                            failed, again = error, True
                        elif not again:
                            failed = error
                        continue
                    try:
                        await self._read(info, way, window, target, deadline)
                    except ClipError as error:
                        logger.warning("footage download fallback platform=youtube cause=%s", error)
                        failed, again = error, True
                        if deadline - time.monotonic() < MIN_FALLBACK_SECONDS:
                            raise
                        continue
                    route.worked(way)
                    return target
            finally:
                for task in asked:
                    task.cancel()
            if not again or deadline - time.monotonic() < MIN_FALLBACK_SECONDS:
                break
        raise failed

    async def _ask(self, url: str, way: str, deadline: float) -> tuple[str, dict[str, Any]]:
        options = {
            "format": YOUTUBE_FORMAT,
            "format_sort": [self._size],
            "quiet": True,
            "no_warnings": True,
            "logger": _Silent(),
            "noplaylist": True,
            "socket_timeout": 10,
            "proxy": way,
            # Another address is the retry, not the same one again.
            "retries": 0,
            "extractor_retries": 0,
            "js_runtimes": {"bun": {}},
        }
        asking = asyncio.get_running_loop().run_in_executor(self._asking, _describe, url, options)
        try:
            timeout = min(ANSWER_SECONDS, deadline - time.monotonic())
            return way, await asyncio.wait_for(asking, timeout)
        except Exception as error:
            raise ClipError(cause_of(error)) from None

    async def _read(
        self,
        info: dict[str, Any],
        way: str,
        window: tuple[float, float] | None,
        target: Path,
        deadline: float,
    ) -> None:
        stop = threading.Event()
        with _scratch(target) as scratch:
            path = scratch / "span.mp4"
            work = asyncio.ensure_future(
                asyncio.to_thread(read_span, info, way, window, path, stop=stop)
            )
            work.add_done_callback(lambda done: done.cancelled() or done.exception())
            try:
                timeout = deadline - time.monotonic() - (CUT_SECONDS if window else 0.0)
                begin = await asyncio.wait_for(asyncio.shield(work), timeout)
            except BaseException as error:
                stop.set()  # heard before the next part
                await asyncio.wait({work}, timeout=SHORT_GRACE_SECONDS)
                if isinstance(error, RangeError):
                    raise ClipError(str(error)) from None
                if isinstance(error, Exception):
                    raise ClipError(type(error).__name__) from None
                raise
            if window is not None:
                span = (max(window[0] - begin, 0.0), window[1] - begin)
                path = await self._cut_to(span, path, scratch, deadline)
            os.replace(path, target)

    async def _cut_to(
        self, span: tuple[float, float], source: Path, scratch: Path, deadline: float
    ) -> Path:
        out = scratch / "window.mp4"
        left = max(deadline - time.monotonic(), MIN_FALLBACK_SECONDS)
        try:
            await asyncio.to_thread(_cut, self._ffmpeg, source, span, out, left)
        except (OSError, subprocess.SubprocessError) as error:
            raise ClipError(type(error).__name__) from None
        return out

    async def _direct(
        self, resolve: Callable[[str], Awaitable[str]], url: str, timeout: float
    ) -> str:
        """The post's media file; the direct URL is never logged."""
        try:
            return await asyncio.wait_for(resolve(url), timeout)
        except TikWmError as error:
            raise ClipError(f"tikwm_{error.code}") from None
        except Exception as error:
            raise ClipError(type(error).__name__) from None

    async def _attempt(
        self,
        url: str,
        window: tuple[float, float] | None,
        scratch: Path,
        target: Path,
        timeout: float,
        extra: dict[str, Any] | None = None,
        *,
        grace: float | None = None,
    ) -> Path:
        stop = threading.Event()

        def check(_status: object) -> None:
            if stop.is_set():
                raise _Stopped

        options: dict[str, Any] = {
            "format": FORMAT,
            "format_sort": [self._size],
            "merge_output_format": "mp4",
            "outtmpl": str(scratch / "clip.%(ext)s"),
            "noplaylist": True,
            "quiet": True,
            "noprogress": True,
            "logger": _Silent(),
            "no_warnings": True,
            "socket_timeout": 20,
            "proxy": "",  # direct, even when the environment sets HTTP(S)_PROXY
            "js_runtimes": {"bun": {}},  # YouTube JS challenges, as acquisition solves them
            "progress_hooks": [check],
            "postprocessor_hooks": [check],
            "ffmpeg_location": self._ffmpeg,
            **(extra or {}),
        }
        if window is not None:
            from yt_dlp.utils import download_range_func

            options["download_ranges"] = download_range_func(None, [window])
            options["force_keyframes_at_cuts"] = True
        work = asyncio.ensure_future(asyncio.to_thread(_run_yt_dlp, url, options))
        # A stopped download ends in `_Stopped`; that end is expected, so it is not logged.
        work.add_done_callback(lambda done: done.cancelled() or done.exception())
        try:
            await asyncio.wait_for(asyncio.shield(work), timeout)
        except BaseException as error:
            # yt-dlp cannot be cancelled: stop it at its next progress or postprocessor
            # hook and wait for the thread, so nothing writes while the scratch is removed.
            # ponytail: the stop lands at the next hook, bounded by the grace; a thread that
            # outlives it is abandoned, its scratch directory removed best-effort.
            stop.set()
            await asyncio.wait({work}, timeout=STOP_GRACE_SECONDS if grace is None else grace)
            if isinstance(error, Exception):
                raise ClipError(cause_of(error)) from None
            raise
        produced = scratch / "clip.mp4"
        if not produced.is_file() or produced.stat().st_size == 0:
            raise ClipError("no file")
        part = target.with_name(target.name + ".part")
        shutil.move(produced, part)
        os.replace(part, target)
        return target


@contextmanager
def _scratch(target: Path) -> Iterator[Path]:
    with tempfile.TemporaryDirectory(
        prefix="adrie-footage-", dir=target.parent, ignore_cleanup_errors=True
    ) as scratch:
        yield Path(scratch)
