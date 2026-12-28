"""A long video's captions in one language as json3, without downloading the video: yt-dlp's
info dict names the caption URLs; the json3 one is fetched (footage library spec 4.4). The same
info dict carries the chapters and the Most Replayed heatmap (spec 2026-11-27, 5.2)."""

from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import Callable
from typing import Any

import httpx

from adrie_control_plane.acquisition.accounts.route import SignedOutRoute
from adrie_control_plane.acquisition.youtube_service import YtDlpClient, YtDlpError
from adrie_control_plane.footage.moments import LongVideoHints, parse_chapters, parse_heatmap

logger = logging.getLogger(__name__)

TIMEOUT_SECONDS = 20.0
RATE_LIMITED = 429
# After a refusal the run goes on without captions (wf_89ab57be lost 84 s asking).
QUIET_SECONDS = 600.0


def _json3_url(info: dict[str, Any], language: str) -> str | None:
    """The json3 track nearest the language: the language, its variants ("id-orig"), then
    English and its variants; within one, auto captions before uploaded subtitles. A track
    YouTube would translate on request is left out: it answers those with 429 (2026-12-28)."""
    wanted: list[Callable[[str], bool]] = [
        lambda key: key == language,
        lambda key: key.startswith(f"{language}-"),
        lambda key: key == "en",
        lambda key: key.startswith("en-"),
    ]
    for matches in wanted:
        for source in ("automatic_captions", "subtitles"):
            languages = info.get(source)
            for key, tracks in languages.items() if isinstance(languages, dict) else []:
                if not isinstance(key, str) or not matches(key):
                    continue
                for track in tracks if isinstance(tracks, list) else []:
                    if not isinstance(track, dict) or track.get("ext") != "json3":
                        continue
                    url = str(track.get("url") or "")
                    if url and "tlang=" not in url:
                        return url
    return None


def _connect(way: str) -> httpx.AsyncClient:
    return httpx.AsyncClient(timeout=TIMEOUT_SECONDS, proxy=way or None)


class YtDlpCaptionFetcher:
    def __init__(
        self,
        client: YtDlpClient,
        *,
        route: SignedOutRoute | None = None,
        connect: Callable[[str], httpx.AsyncClient] = _connect,
    ) -> None:
        self._client = client
        self._route = route
        self._connect = connect
        self._quiet = ("", 0.0)  # the refused way, and until when it is left alone

    async def captions(self, url: str, language: str) -> bytes | None:
        return (await self.hints(url, language)).captions

    async def hints(self, url: str, language: str) -> LongVideoHints:
        """One metadata call (no video bytes): captions, chapters and heatmap."""
        try:
            info = await self._client.extract(url, comments=False)
        except YtDlpError:
            logger.warning("footage captions unavailable step=extract")
            return LongVideoHints()
        chapters = parse_chapters(info.get("chapters"))
        heatmap = parse_heatmap(info.get("heatmap"))
        track = _json3_url(info, language)
        if track is None:
            logger.warning("footage captions missing language=%s", language)
            return LongVideoHints(None, chapters, heatmap)
        return LongVideoHints(await self._fetch(track), chapters, heatmap)

    async def _fetch(self, track: str) -> bytes | None:
        """One request, the way that read the page. The route is only read: a refused caption
        says nothing about pages, and `ways()` would drop the way that works for them."""
        way = self._route.good if self._route is not None else ""
        refused, until = self._quiet
        if way == refused and time.monotonic() < until:
            return None
        try:
            async with asyncio.timeout(TIMEOUT_SECONDS), self._connect(way) as http:
                response = await http.get(track)
        except (httpx.HTTPError, TimeoutError, ImportError):  # ImportError: a socks5 proxy
            logger.warning("footage captions unavailable step=fetch")
            return None
        if response.status_code == 200:
            return response.content
        logger.warning("footage captions refused status=%d", response.status_code)
        if response.status_code == RATE_LIMITED:
            self._quiet = (way, time.monotonic() + QUIET_SECONDS)
        return None
