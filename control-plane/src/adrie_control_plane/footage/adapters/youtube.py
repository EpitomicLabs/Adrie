"""YouTube keyword search for footage: yt-dlp's `ytsearch`, flat, then a detail extract of the
five most viewed results (likes, upload time, duration). Never raises."""

from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable

from adrie_control_plane.acquisition.adapters.youtube import channel_candidates, video_url
from adrie_control_plane.acquisition.discovery import _empty
from adrie_control_plane.acquisition.models import (
    AcquisitionReason,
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
from adrie_control_plane.acquisition.youtube_service import YtDlpClient, YtDlpError

SEARCH_RESULTS = 8
DETAILS = 5
#: Refusals before the search gives up: they are about this host, not about the videos.
MAX_REFUSED = 2
#: No new detail starts after this long: looking for an address that passes can be slow.
DETAIL_SECONDS = 60.0


def _blocked(error: YtDlpError) -> bool:
    return error.reason in (AcquisitionReason.REQUEST_BLOCKED, AcquisitionReason.LOGIN_WALL)


class YouTubeSearchDiscovery:
    def __init__(
        self,
        client: YtDlpClient | None = None,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        self._client = client or YtDlpClient()
        self._sleep = sleep

    async def discover(self, request: KeywordDiscovery) -> DiscoveryResult:
        try:
            listing = await self._client.listing(
                f"ytsearch{SEARCH_RESULTS}:{request.query}", SEARCH_RESULTS
            )
        except YtDlpError as error:
            return _empty("keyword", _reason(error))
        candidates = channel_candidates([listing], DETAILS)
        if not candidates:
            empty = _empty("keyword", DiscoveryReason.NO_DATA)
            # An empty list is YouTube's answer that nothing matches, not a missing answer.
            answered = isinstance(listing.get("entries"), list)
            return empty.model_copy(update={"reason": None}) if answered else empty
        videos: list[DiscoveredVideo] = []
        invalid = 0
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
                if invalid == MAX_REFUSED and not videos and _blocked(error):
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
