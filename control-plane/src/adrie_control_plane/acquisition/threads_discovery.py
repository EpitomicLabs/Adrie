"""A Threads profile's latest posts: one plain page whose embedded JSON holds them, also signed
out (checked 2026-12-29 on one profile: 5 posts, photos included)."""

from __future__ import annotations

import logging
from collections.abc import Iterable

from adrie_control_plane.acquisition.adapters.threads import (
    CANONICAL_BASE,
    ThreadsPostIdentity,
    _walk,
    json_roots,
    parse_documents,
)
from adrie_control_plane.acquisition.discovery import MAX_CAPTION, _empty
from adrie_control_plane.acquisition.instagram_discovery import _reason
from adrie_control_plane.acquisition.models import (
    DiscoveredPhoto,
    DiscoveredVideo,
    DiscoveryDrops,
    DiscoveryReason,
    DiscoveryResult,
    ProfileDiscovery,
)
from adrie_control_plane.acquisition.threads_service import RequestFetchError, ThreadsRequestFetcher

logger = logging.getLogger(__name__)


def parse_profile(roots: Iterable[object], handle: str, limit: int) -> DiscoveryResult:
    """The owner's posts in the page's order; reposts of others and posts of words are left out."""
    videos: dict[str, DiscoveredVideo] = {}
    photos: dict[str, DiscoveredPhoto] = {}
    invalid = 0
    items = (
        item
        for root in roots
        for node in _walk(root)
        if isinstance(node.get("thread_items"), list)
        for item in node["thread_items"]
    )
    for item in items:
        post = item.get("post") if isinstance(item, dict) else None
        user = post.get("user") if isinstance(post, dict) else None
        owner = user.get("username") if isinstance(user, dict) else None
        if not isinstance(owner, str) or owner.lower() != handle.lower():
            continue
        code = post.get("code")
        try:
            url = f"{CANONICAL_BASE}/@{owner}/post/{code}"
            identity = ThreadsPostIdentity.model_validate(
                {"canonical_url": url, "post_id": code, "owner_handle": owner}
            )
            parsed = parse_documents([post], identity)
            if parsed is None:
                continue
            shared = {
                "post_id": code,
                "owner_handle": owner,
                "canonical_url": url,
                "caption": parsed.post.text[:MAX_CAPTION],
                "published_at": parsed.post.published_at,
            }
            images = [
                media.ephemeral_url.get_secret_value()
                for media in parsed.media
                if media.kind == "image"
            ]
            if any(media.kind == "video" for media in parsed.media):
                counts = parsed.post.engagement
                shown = {key: counts[key] for key in ("like", "comment", "share") if key in counts}
                video = DiscoveredVideo.model_validate({**shared, "engagement": shown})
                videos.setdefault(video.post_id, video)
            if images:
                photo = DiscoveredPhoto.model_validate({**shared, "image_urls": images[:20]})
                photos.setdefault(photo.post_id, photo)
        except ValueError:
            invalid += 1
    if not videos and not photos:
        return _empty("profile", DiscoveryReason.NO_DATA)
    return DiscoveryResult(
        kind="profile",
        videos=list(videos.values())[:limit],
        pages=1,
        exhausted=False,
        drops=DiscoveryDrops(invalid=invalid),
        photos=list(photos.values())[:limit],
    )


class ThreadsProfileDiscovery:
    def __init__(self, fetcher: ThreadsRequestFetcher | None = None) -> None:
        self._fetcher = fetcher or ThreadsRequestFetcher()

    async def discover(self, request: ProfileDiscovery) -> DiscoveryResult:
        try:
            texts = await self._fetcher.fetch(f"{CANONICAL_BASE}/@{request.handle}")
        except RequestFetchError as error:
            result = _empty("profile", _reason(error))
        else:
            result = parse_profile(json_roots(texts), request.handle, request.limit)
        logger.info(
            "threads discovery finished kind=profile videos=%d photos=%d reason=%s",
            len(result.videos),
            len(result.photos),
            result.reason.value if result.reason is not None else "none",
        )
        return result
