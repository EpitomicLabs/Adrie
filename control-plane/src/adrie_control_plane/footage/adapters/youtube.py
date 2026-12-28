"""YouTube keyword search for footage: this month's results and those of any age, flat, then a
detail extract of five of them (likes, upload time, duration). Never raises."""

from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable
from typing import Any
from urllib.parse import quote_plus

from adrie_control_plane.acquisition.adapters.youtube import channel_candidates, video_url
from adrie_control_plane.acquisition.discovery import _empty
from adrie_control_plane.acquisition.models import (
    DiscoveredVideo,
    DiscoveryDrops,
    DiscoveryReason,
    DiscoveryResult,
    KeywordDiscovery,
)
from adrie_control_plane.acquisition.youtube_discovery import (
    DETAIL_SPACING_SECONDS,
    _reason,
    _video,
)
from adrie_control_plane.acquisition.youtube_service import BLOCKS, YtDlpClient, YtDlpError

SEARCH_RESULTS = 8
DETAILS = 5
#: Places for this month's videos: a clip that does not name the subject may be 30 days old, and
#: 43 of 73 found ones were older (2026-12-28). The rest goes to any age, for clips that do.
RECENT_DETAILS = 3
#: YouTube's own filter "Upload date: this month" + "Type: video". ytsearch takes no filter.
MONTH_SEARCH = "https://www.youtube.com/results?search_query={}&sp=EgQIBBAB"
#: Refusals before the search gives up: they are about this host, not about the videos.
MAX_REFUSED = 2
#: No new detail starts after this long: looking for an address that passes can be slow.
DETAIL_SECONDS = 60.0


class YouTubeSearchDiscovery:
    def __init__(
        self,
        client: YtDlpClient | None = None,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        self._client = client or YtDlpClient()
        self._sleep = sleep

    async def discover(self, request: KeywordDiscovery) -> DiscoveryResult:
        listings: list[dict[str, Any]] = []
        failed: YtDlpError | None = None
        for url in (
            MONTH_SEARCH.format(quote_plus(request.query)),
            f"ytsearch{SEARCH_RESULTS}:{request.query}",
        ):
            try:
                listings.append(await self._client.listing(url, SEARCH_RESULTS))
            except YtDlpError as error:
                failed = error
                listings.append({})
        month, any_age = listings
        recent = channel_candidates([month], RECENT_DETAILS)
        others = channel_candidates([any_age], SEARCH_RESULTS) + channel_candidates(
            [month], SEARCH_RESULTS
        )
        candidates = list(dict.fromkeys(recent + others))[:DETAILS]
        if not candidates:
            if failed is not None:
                return _empty("keyword", _reason(failed))
            empty = _empty("keyword", DiscoveryReason.NO_DATA)
            # An empty list is YouTube's answer that nothing matches, not a missing answer.
            answered = any(isinstance(found.get("entries"), list) for found in listings)
            return empty.model_copy(update={"reason": None}) if answered else empty
        videos: list[DiscoveredVideo] = []
        invalid = refused = 0
        last_error: YtDlpError | None = None
        started = time.monotonic()
        for index, video_id in enumerate(candidates):
            if index:
                if time.monotonic() - started >= DETAIL_SECONDS:
                    break
                await self._sleep(DETAIL_SPACING_SECONDS)
            try:
                info = await self._client.extract(video_url(video_id), comments=False)
            except YtDlpError as error:
                # One private or age-gated video says nothing about the search itself.
                last_error = error
                invalid += 1
                refused += error.reason in BLOCKS
                if refused >= MAX_REFUSED and not videos:
                    break
                continue
            video = _video(info, video_id)
            if video is None:
                invalid += 1
                continue
            videos.append(video)
        return DiscoveryResult(
            kind="keyword",
            videos=videos[: request.limit],
            pages=1,
            exhausted=False,
            drops=DiscoveryDrops(invalid=invalid),
            reason=_reason(last_error) if last_error is not None and not videos else None,
        )
