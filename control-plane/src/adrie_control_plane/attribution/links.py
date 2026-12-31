"""The account a text gives as its source by linking to that account's post (operator,
2026-12-31): a stream's clips name the stream in their description. Only links to a post count,
never a profile, a shop or another site. Reading is pure; `youtube_owner` asks YouTube."""

from __future__ import annotations

import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from urllib.parse import unquote, urlsplit

import httpx

from adrie_control_plane.acquisition.adapters.youtube import (
    HANDLE,
    YouTubeUrlError,
    canonicalize_youtube_url,
)
from adrie_control_plane.acquisition.platforms import platform_of
from adrie_control_plane.attribution.credit import normalize
from adrie_control_plane.attribution.models import Platform

LINK = re.compile(r"(?:https?://)?(?:[a-z0-9-]+\.)+(?:com|net|be)/[^\s<>\"')\]]+", re.IGNORECASE)
#: A line that names the song under a video names no source of its pictures.
MUSIC = re.compile(r"\b(?:musi[ck]|lagu|songs?|audio|backsound|bgm|ost)\b", re.IGNORECASE)
#: Instagram's links name no account, so they tell nothing.
POST_PATHS: dict[Platform, re.Pattern[str]] = {
    "tiktok": re.compile(r"/@([A-Za-z0-9._-]{1,64})/(?:video|photo)/\d+.*"),
    "x": re.compile(r"/(?!i/)([A-Za-z0-9_]{1,64})/status/\d+.*"),
    "threads": re.compile(r"/@([A-Za-z0-9._-]{1,64})/post/.+"),
}
OEMBED = "https://www.youtube.com/oembed"
#: YouTube's answers for a video that is private, gone, or never was.
NOT_PUBLIC = frozenset({400, 401, 403, 404})

LinkOwner = Callable[[str], Awaitable[str | None]]


@dataclass(frozen=True)
class LinkedSource:
    platform: Platform
    owner_handle: str
    canonical_url: str


async def linked_source(text: str, owner: str, owner_of: LinkOwner) -> LinkedSource | None:
    """The one other account whose post `text` links to; None without one, or with several.
    `owner_of` names a YouTube video's channel; what it raises is the caller's to judge."""
    found: dict[tuple[str, str], LinkedSource] = {}
    for line in text.splitlines():
        for match in LINK.finditer(line):
            if MUSIC.search(line[: match.start()]):
                continue
            url = match.group().rstrip(".,;:!?")
            url = url if url.lower().startswith("http") else f"https://{url}"
            platform = platform_of(url)
            handle: str | None = None
            if platform == "youtube":
                try:
                    url = str(canonicalize_youtube_url(url).canonical_url)
                except YouTubeUrlError:
                    continue
                handle = await owner_of(url)
            elif platform in POST_PATHS:
                post = POST_PATHS[platform].fullmatch(urlsplit(url).path)
                handle = post.group(1) if post else None
            if handle and normalize(handle) != normalize(owner):
                found.setdefault((platform, normalize(handle)), LinkedSource(platform, handle, url))
    return next(iter(found.values())) if len(found) == 1 else None


async def youtube_owner(url: str) -> str | None:
    """The handle of a public video's channel, from YouTube's own oEmbed answer (no key)."""
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.get(OEMBED, params={"url": url, "format": "json"})
    if response.status_code in NOT_PUBLIC:
        return None
    response.raise_for_status()
    path = unquote(urlsplit(str(response.json().get("author_url", ""))).path)
    handle = path.removeprefix("/@")
    return handle if path.startswith("/@") and HANDLE.fullmatch(handle) else None
