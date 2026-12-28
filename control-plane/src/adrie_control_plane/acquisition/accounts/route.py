"""The signed-out ways to a platform that refuses this host's own address.

YouTube answers a bot check to the server for every video, and to many proxy addresses too, so
one try proves nothing: an address that passes keeps passing (measured 2026-12-28: 10 of 12
passed, then 27 of 30 more videos through them). The route offers the address that worked last,
the direct way, then a few fresh ones. No account is spent.
"""

from __future__ import annotations

import logging
import re
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from urllib.parse import urlsplit

logger = logging.getLogger(__name__)

FRESH_TRIES = 3
# DataImpulse changes the address on every connection of its rotating port; a session id in the
# username holds one for 30 minutes (docs.dataimpulse.com/proxies/parameters/session-id).
ROTATING_HOST, ROTATING_PORT = "gw.dataimpulse.com", 823


def _rotates(proxy: str) -> bool:
    parts = urlsplit(proxy)
    return (parts.hostname, parts.port) == (ROTATING_HOST, ROTATING_PORT) and bool(parts.username)


def pinned(proxy: str, session: str) -> str:
    """The proxy held to one address, or the proxy as it is when it does not rotate."""
    if not _rotates(proxy):
        return proxy
    parts = urlsplit(proxy)
    joint = ";" if "__" in (parts.username or "") else "__"
    user = f"{parts.username}{joint}sessid.{session}"
    netloc = f"{user}:{parts.password}@{parts.hostname}:{parts.port}"
    return parts._replace(netloc=netloc).geturl()


def unpinned(proxy: str) -> str:
    """The proxy without the address `pinned` holds."""
    return re.sub(r"(?:;|__)sessid\.[^:@;]*", "", proxy) if _rotates(proxy) else proxy


class SignedOutRoute:
    """One per platform and worker: what works for one video is tried first for the next."""

    def __init__(
        self, lookup: Callable[[], Awaitable[str | None]], *, tries: int = FRESH_TRIES
    ) -> None:
        self._lookup = lookup
        self._tries = tries
        self._good = ""

    @property
    def good(self) -> str:
        """The proxy that worked last; "" when none did."""
        return self._good

    async def ways(self) -> AsyncIterator[str]:
        """Proxy URLs to try in order; "" is the direct way."""
        if good := self._good:
            yield good
            if self._good == good:  # asked for another, so it failed: its 30 minutes are over
                self._good = ""
        yield ""
        for way in await self.fresh(self._tries):
            yield way

    async def fresh(self, count: int) -> list[str]:
        """`count` new addresses; fewer when the proxy does not rotate, none without a proxy."""
        try:
            proxy = await self._lookup()
        except Exception:
            logger.warning("signed-out proxy unavailable; only the direct way is left")
            return []
        if proxy is None:
            return []
        # Without rotation another try is the same address.
        return list(dict.fromkeys(pinned(proxy, uuid.uuid4().hex[:12]) for _ in range(count)))

    def worked(self, way: str) -> None:
        self._good = way or self._good
