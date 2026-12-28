"""Footage search per platform (spec 2026-10-14, F4): TikTok and YouTube per query under the
platform's access mode; X (operator, 2026-10-15, option A) and Threads under one lease per call."""

from __future__ import annotations

import logging
from collections.abc import Callable, Mapping, Sequence
from functools import partial
from pathlib import Path
from typing import Any

from adrie_control_plane.acquisition.accounts.access import SessionAccess
from adrie_control_plane.acquisition.accounts.policy import Outcome
from adrie_control_plane.acquisition.accounts.proxy_check import check_proxy
from adrie_control_plane.acquisition.accounts.route import SignedOutRoute
from adrie_control_plane.acquisition.accounts.runner import Check, proxy_verdict
from adrie_control_plane.acquisition.models import DiscoveredVideo, KeywordDiscovery
from adrie_control_plane.attribution.adapters.discovery import (
    AccountLeases,
    DiscoveryFactory,
    ProfileDiscoverer,
    SearchSilent,
    _tiktok,
)
from adrie_control_plane.attribution.adapters.frames import ToolMissing
from adrie_control_plane.footage.models import SearchBatch

logger = logging.getLogger(__name__)


def _youtube(
    access: SessionAccess | None, scratch: Path, route: SignedOutRoute | None = None
) -> Any:
    from adrie_control_plane.acquisition.registry import _yt_dlp_factory
    from adrie_control_plane.acquisition.youtube_service import YtDlpClient
    from adrie_control_plane.footage.adapters.youtube import YouTubeSearchDiscovery

    factory = _yt_dlp_factory(access, scratch)
    # Original Indonesian titles, not YouTube's auto-translation (footage library spec 2026-11-15).
    return YouTubeSearchDiscovery(
        YtDlpClient(
            factory,
            signed_in=access is not None,
            options={"extractor_args": ID_TITLES},
            route=route if access is None else None,
        )
    )


def _x_search(access: SessionAccess | None) -> Any:
    from adrie_control_plane.acquisition.registry import _request_get
    from adrie_control_plane.footage.adapters.x_search import XSearchDiscovery

    return XSearchDiscovery(_request_get(access))


def _threads_search(access: SessionAccess | None) -> Any:
    from adrie_control_plane.acquisition.registry import _request_get
    from adrie_control_plane.footage.adapters.threads_search import ThreadsSearchDiscovery

    return ThreadsSearchDiscovery(_request_get(access))


SEARCH_FACTORIES: Mapping[str, DiscoveryFactory] = {"tiktok": _tiktok, "youtube": _youtube}


def _valid(query: str) -> bool:
    try:
        KeywordDiscovery(query=query, limit=1)
    except ValueError:
        logger.warning("footage query refused by the search contract")
        return False
    return True


class PlatformSearch:
    def __init__(
        self,
        discoverer: ProfileDiscoverer,
        leases: AccountLeases | None,
        *,
        x_search: Callable[[SessionAccess | None], Any] = _x_search,
        threads_search: Callable[[SessionAccess | None], Any] = _threads_search,
        check: Check = check_proxy,
    ) -> None:
        self._discoverer = discoverer
        self._leases = leases
        self._leased_searches = {"x": x_search, "threads": threads_search}
        self._check = check

    async def search(self, platform: str, queries: Sequence[str], limit: int) -> SearchBatch:
        valid = [query for query in queries if _valid(query)]
        if platform in self._leased_searches:
            return await self._leased(platform, valid, limit)
        found: dict[str, list[DiscoveredVideo]] = {}
        for query in valid:
            try:
                found[query] = await self._discoverer.list(
                    platform, KeywordDiscovery(query=query, limit=limit)
                )
            except ToolMissing:
                raise
            except SearchSilent:
                # No entry, so a later run asks again: the run keeps each entry for a day.
                logger.info("footage search unanswered platform=%s", platform)
            except Exception as error:
                logger.warning(
                    "footage search stopped platform=%s reason=%s", platform, type(error).__name__
                )
                return SearchBatch(found=found, failed=True)
        return SearchBatch(found=found, failed=False)

    async def _leased(self, platform: Any, queries: Sequence[str], limit: int) -> SearchBatch:
        if not queries:
            return SearchBatch(found={}, failed=False)
        # `anonymous` never spends the account (operator's setting on the Accounts page).
        allowed = self._leases is not None and await self._leases.mode(platform) != "anonymous"
        lease = await self._leases.lease(platform) if self._leases and allowed else None
        if lease is None:
            # Signed out, neither platform's search returns anything; never spend a request on it.
            logger.warning("footage search stopped platform=%s reason=no_free_account", platform)
            return SearchBatch(found={}, failed=True)
        outcome: Outcome | None = None
        proxy_result: str | None = None
        try:
            batch = await self._leased_searches[platform](lease.access).search_many(queries, limit)
            if batch.login_wall:
                outcome = "login_wall"  # the account's cookies expired
            elif batch.refused:
                outcome = "blocked"
            elif batch.proxy_failed:
                # Spec 2026-11-30: one proxy test; a failing proxy is marked, the account is not.
                proxy_result = await proxy_verdict(self._check, lease)
                outcome = "proxy_failed" if proxy_result else None
            elif any(batch.found.values()):
                outcome = "success"
        finally:
            assert self._leases is not None
            if proxy_result:
                await self._leases.release(lease, outcome, proxy_result)
            else:
                await self._leases.release(lease, outcome)
        logger.info(
            "%s footage search queries=%d answered=%d outcome=%s",
            platform,
            len(queries),
            len(batch.found),
            outcome,
        )
        if batch.login_wall:
            logger.warning("footage search stopped platform=%s reason=login_wall", platform)
        elif batch.unavailable:
            logger.warning(
                "footage search stopped platform=%s reason=unavailable proxy_failed=%s",
                platform,
                batch.proxy_failed,
            )
        failed = batch.login_wall or batch.refused or (batch.unavailable and not batch.found)
        return SearchBatch(found=batch.found, failed=failed)


ID_TITLES = {"youtube": {"lang": ["id"]}}


def build_platform_search(
    leases: AccountLeases | None, route: SignedOutRoute | None = None
) -> PlatformSearch:
    factories = {**SEARCH_FACTORIES, "youtube": partial(_youtube, route=route)}
    return PlatformSearch(ProfileDiscoverer(factories, leases=leases), leases)
