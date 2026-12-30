"""X keyword search for footage: a plain signed-in request for the search page of each query.
Since 2026-12 the page holds its answer as text and asks for no `SearchTimeline` afterwards, so a
browser waits for nothing (wf_9e29226f). On 2026-12-30 the answer moved from a JavaScript string to
a JSON block of its own (wf_9c019dd5); both places are read. Only video tweets are kept.

Operator decision 2026-10-15 (option A): one lease, one unit of the X budget, serves every query
of a footage run, 5-10 s apart. A refusal (HTTP 400 or above, or a GraphQL error body) stops the
remaining queries, and so does a page without a readable answer; an empty timeline is an answer
(ruling P3). Never raises.
"""

from __future__ import annotations

import asyncio
import html
import json
import logging
import random
import re
from collections.abc import Awaitable, Callable, Iterable, Sequence
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import quote, urlsplit

from adrie_control_plane.acquisition.accounts.proxy_errors import is_proxy_failure
from adrie_control_plane.acquisition.accounts.session_check import CHECKS
from adrie_control_plane.acquisition.adapters.x import (
    CANONICAL_BASE,
    _get,
    display_text,
    page_tweets,
    post_url,
)
from adrie_control_plane.acquisition.card_browser import is_login_path
from adrie_control_plane.acquisition.discovery import MAX_CAPTION
from adrie_control_plane.acquisition.models import (
    DiscoveredVideo,
    DiscoveryDrops,
    DiscoveryResult,
)
from adrie_control_plane.acquisition.normalize import numeric_id, published_at_from_epoch
from adrie_control_plane.acquisition.threads_service import REQUEST_OPTIONS, _scrapling_get

logger = logging.getLogger(__name__)

VIDEO_TYPES = frozenset({"video", "animated_gif"})
# An answer in the page's own script: a JSON text inside a JavaScript string.
ANSWER = re.compile(r'"\{\\"(?:data|errors)\\":')
# The same answer since 2026-12-30, as JSON in a script of its own.
STREAM = re.compile(r"<script[^>]*\bdata-graphql-request-stream\b[^>]*>(.*?)</script>", re.DOTALL)
# JavaScript's `\x3C`, which JSON does not know; a doubled backslash before it is no escape.
HEX_ESCAPE = re.compile(r"(?<!\\)((?:\\\\)*)\\x([0-9A-Fa-f]{2})")
X_PAUSE_SECONDS = (5.0, 10.0)
REFUSAL_WORDS = re.compile(r"suspend|lock|rate limit|disabled|den(?:y|ied)|authori[sz]|csrf|verif")


def _count(value: object) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if value >= 0 else None
    if isinstance(value, str) and value.isdigit():
        return int(value)
    return None


def _video_media(tweet: dict[str, Any]) -> dict[str, Any] | None:
    media = tweet.get("media_entities2")
    for item in media if isinstance(media, list) else []:
        if isinstance(item, dict) and item.get("type") in VIDEO_TYPES:
            return item
    return None


def _published(tweet: dict[str, Any]) -> str | None:
    millis = _count(_get(tweet, "details", "created_at_ms"))
    return published_at_from_epoch(millis // 1000) if millis is not None else None


def _video(tweet: dict[str, Any], owner: str, media: dict[str, Any]) -> DiscoveredVideo | None:
    rest_id = numeric_id(tweet.get("rest_id"))
    if rest_id is None:
        return None
    text = _get(tweet, "note_tweet", "note_tweet_results", "result", "text")
    if not isinstance(text, str):
        text = _get(tweet, "details", "full_text")
    millis = _count(_get(media, "video_info", "duration_millis"))
    engagement = {
        key: count
        for key, count in (
            ("like", _count(_get(tweet, "counts", "favorite_count"))),
            ("comment", _count(_get(tweet, "counts", "reply_count"))),
            ("share", _count(_get(tweet, "counts", "retweet_count"))),
            ("play", _count(_get(tweet, "views", "count"))),
        )
        if count is not None
    }
    try:
        return DiscoveredVideo(
            post_id=rest_id,
            owner_handle=owner,
            canonical_url=post_url(owner, rest_id),
            caption=display_text(html.unescape(text))[:MAX_CAPTION]
            if isinstance(text, str)
            else "",
            published_at=_published(tweet),
            duration_seconds=millis / 1000 if millis is not None else None,
            engagement=engagement,
        )
    except ValueError:
        return None


def parse_search(roots: Iterable[object], limit: int) -> DiscoveryResult:
    """X's answer to one search. Zero tweets is a valid empty answer, never a failure: an empty
    search must not cool the account down (ruling P3)."""
    tweets = page_tweets(roots)
    videos: list[DiscoveredVideo] = []
    photo_posts = invalid = 0
    for tweet in tweets:
        owner = _get(tweet, "core", "user_results", "result", "core", "screen_name")
        if not isinstance(owner, str):
            invalid += 1
            continue
        media = _video_media(tweet)
        if media is None:
            photo_posts += 1
            continue
        video = _video(tweet, owner, media)
        if video is None:
            invalid += 1
            continue
        videos.append(video)
    return DiscoveryResult(
        kind="keyword",
        videos=videos[:limit],
        pages=1,
        exhausted=not tweets,
        drops=DiscoveryDrops(photo_posts=photo_posts, invalid=invalid),
    )


def _bodies(page: str) -> list[dict[str, Any]]:
    """The GraphQL bodies the page's scripts hold, the search's own and others."""
    bodies: list[dict[str, Any]] = []
    for block in STREAM.findall(page):
        try:
            items = json.loads(block)
        except ValueError:
            continue
        items = items if isinstance(items, list) else []
        values = [_get(item, "result", "value") for item in items]
        bodies += [value for value in values if isinstance(value, dict)]
    page = HEX_ESCAPE.sub(r"\1\\u00\2", page)
    decoder = json.JSONDecoder()
    for match in ANSWER.finditer(page):
        try:
            body = json.loads(decoder.raw_decode(page, match.start())[0])
        except ValueError:
            continue
        if isinstance(body, dict):
            bodies.append(body)
    return bodies


def _is_search(body: dict[str, Any]) -> bool:
    timeline = _get(body, "data", "search_by_raw_query", "search_timeline", "timeline")
    return isinstance(_get(timeline, "instructions"), list)


def _log_refusal(response: Any, bodies: Sequence[dict[str, Any]] = ()) -> None:
    """Only known words of X's answer are logged: a path or a message can name the account."""
    said: set[str] = set()
    for body in bodies:
        errors = body.get("errors")
        for error in errors if isinstance(errors, list) else []:
            if isinstance(error, dict):
                said.update(REFUSAL_WORDS.findall(str(error.get("message")).lower()))
                if isinstance(error.get("code"), int):
                    said.add(str(error["code"]))
    page = urlsplit(str(response.url)).path.strip("/").split("/")[0]
    page = page if page in {"search", "account", "home", "i"} else "other"
    logger.warning(
        "x search refused status=%d page=%s said=%s", response.status, page, sorted(said)
    )


def search_url(query: str) -> str:
    return f"{CANONICAL_BASE}/search?q={quote(query, safe='')}&f=video&src=typed_query"


@dataclass(frozen=True)
class XSearchBatch:
    found: dict[str, list[DiscoveredVideo]] = field(default_factory=dict)
    refused: bool = False
    unavailable: bool = False
    login_wall: bool = False  # the search page was redirected to a signed-out path
    proxy_failed: bool = False  # the account's proxy refused; X was never reached


class XSearchDiscovery:
    def __init__(
        self,
        get: Callable[..., Awaitable[Any]] | None = None,
        *,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
        pause: Callable[[], float] = lambda: random.uniform(*X_PAUSE_SECONDS),
    ) -> None:
        self._get = get or _scrapling_get
        self._sleep = sleep
        self._pause = pause

    async def search_many(self, queries: Sequence[str], limit: int) -> XSearchBatch:
        found: dict[str, list[DiscoveredVideo]] = {}
        for index, query in enumerate(queries):
            if index:
                await self._sleep(self._pause())
            try:
                response = await self._get(search_url(query), **REQUEST_OPTIONS)
            except Exception as error:  # a timeout or a dead proxy: stop, keep what we have
                return XSearchBatch(
                    found=found, unavailable=True, proxy_failed=is_proxy_failure(error)
                )
            if is_login_path(str(response.url), CHECKS["x"].signed_out_paths):
                return XSearchBatch(found=found, login_wall=True)  # expired cookies
            # A locked account leaves the search page for another one of X's.
            moved = not urlsplit(str(response.url)).path.startswith("/search")
            if moved or response.status >= 400:
                _log_refusal(response)
                return XSearchBatch(found=found, refused=True)
            bodies = _bodies(response.body.decode("utf-8", "replace"))
            answers = [body for body in bodies if _is_search(body)]
            # GraphQL refusals arrive with HTTP 200: a rate limit without data, a suspended
            # account with an error where the search's answer belongs. Beside results it is noise.
            if not page_tweets(answers) and any(
                body.get("errors")
                and (not body.get("data") or "search_by_raw_query" in body["data"])
                for body in bodies
            ):
                _log_refusal(response, bodies)
                return XSearchBatch(found=found, refused=True)
            if not answers:
                logger.warning(
                    "x search page unreadable bytes=%d answers=%d",
                    len(response.body),
                    len(bodies),
                )
                return XSearchBatch(found=found, unavailable=True)
            found[query] = list(parse_search(answers, limit).videos)
        return XSearchBatch(found=found)
