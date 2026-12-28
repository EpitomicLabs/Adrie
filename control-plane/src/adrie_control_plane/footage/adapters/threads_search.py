"""Threads keyword search for footage: a plain signed-in request for the search page of each query.
The page holds its answer as embedded JSON; signed out it holds none (checked 2026-12-28). Only
video posts are kept.

As on X, one lease serves every query of a search, 5-10 s apart, and the first page without a
readable answer stops the remaining queries; an empty result is an answer. Never raises.
"""

from __future__ import annotations

import asyncio
import logging
import random
from collections.abc import Awaitable, Callable, Iterable, Sequence
from typing import Any
from urllib.parse import quote, urlsplit

from adrie_control_plane.acquisition.accounts.proxy_errors import is_proxy_failure
from adrie_control_plane.acquisition.accounts.session_check import CHECKS
from adrie_control_plane.acquisition.adapters.threads import (
    CANONICAL_BASE,
    HANDLE,
    ThreadsPostIdentity,
    _walk,
    json_roots,
    parse_documents,
)
from adrie_control_plane.acquisition.card_browser import is_login_path
from adrie_control_plane.acquisition.discovery import MAX_CAPTION
from adrie_control_plane.acquisition.models import DiscoveredVideo
from adrie_control_plane.acquisition.platforms import PYTHON_PLATFORM_HOSTS, bare_host
from adrie_control_plane.acquisition.threads_service import (
    REQUEST_OPTIONS,
    SCRIPT_SELECTOR,
    _scrapling_get,
)
from adrie_control_plane.footage.adapters.x_search import X_PAUSE_SECONDS, XSearchBatch

logger = logging.getLogger(__name__)


def search_url(query: str) -> str:
    return f"{CANONICAL_BASE}/search?q={quote(query, safe='')}&serp_type=default"


def _posts(roots: Iterable[object]) -> list[dict[str, Any]] | None:
    """The posts of the page's search results; None when it holds no results at all."""
    for root in roots:
        for node in _walk(root):
            results = node.get("searchResults")
            if not isinstance(results, dict) or not isinstance(results.get("edges"), list):
                continue
            items = (
                item
                for found in _walk(results["edges"])
                if isinstance(found.get("thread_items"), list)
                for item in found["thread_items"]
            )
            posts = [item.get("post") for item in items if isinstance(item, dict)]
            return [post for post in posts if isinstance(post, dict)]
    return None


def _video(post: dict[str, Any]) -> DiscoveredVideo | None:
    user, code = post.get("user"), post.get("code")
    owner = user.get("username") if isinstance(user, dict) else None
    if not isinstance(owner, str) or not HANDLE.fullmatch(owner) or not isinstance(code, str):
        return None
    try:
        url = f"{CANONICAL_BASE}/@{owner}/post/{code}"
        identity = ThreadsPostIdentity.model_validate(
            {"canonical_url": url, "post_id": code, "owner_handle": owner}
        )
        parsed = parse_documents([post], identity)
        if parsed is None or not any(media.kind == "video" for media in parsed.media):
            return None
        counts = parsed.post.engagement
        return DiscoveredVideo.model_validate(
            {
                "post_id": code,
                "owner_handle": owner,
                "canonical_url": url,
                "caption": parsed.post.text[:MAX_CAPTION],
                "published_at": parsed.post.published_at,
                "engagement": {
                    key: counts[key] for key in ("like", "comment", "share") if key in counts
                },
            }
        )
    except ValueError:
        return None


class ThreadsSearchDiscovery:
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
            final = str(response.url)
            if is_login_path(final, CHECKS["threads"].signed_out_paths):
                return XSearchBatch(found=found, login_wall=True)  # expired cookies
            host = bare_host((urlsplit(final).hostname or "").lower())
            # A challenge leaves the search page, for Instagram or for another path.
            moved = host not in PYTHON_PLATFORM_HOSTS["threads"] or (
                not urlsplit(final).path.startswith("/search")
            )
            if not moved and response.status >= 500:  # the site is down, not the account
                return XSearchBatch(found=found, unavailable=True)
            if moved or response.status >= 400:
                return XSearchBatch(found=found, refused=True)
            posts = _posts(json_roots(t for t in response.css(SCRIPT_SELECTOR).getall() if t))
            if posts is None:
                logger.warning("threads search page holds no results")
                return XSearchBatch(found=found, unavailable=True)
            videos = [video for post in posts if (video := _video(post)) is not None]
            found[query] = videos[:limit]
        return XSearchBatch(found=found)
