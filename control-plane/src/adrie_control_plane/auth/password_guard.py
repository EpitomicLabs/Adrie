"""Queue, count and lock the env username and password sign-in (spec 2026-12-22).

ponytail: counts live in this process and reset on restart; the api runs one uvicorn process.
Move them to Postgres if it ever runs several.
"""

from __future__ import annotations

import asyncio
import ipaddress
import logging
import time
from collections.abc import Callable
from typing import Literal

from starlette.requests import Request

logger = logging.getLogger(__name__)

#: Every attempt without a usable Cloudflare address (the local stack) shares this key.
SHARED_ADDRESS = "shared"

Verdict = Literal["ok", "bad_credentials", "password_locked", "sign_in_paused"]


def client_address(request: Request) -> str:
    """The visitor's address as Cloudflare saw it; only Cloudflare can reach the public stack.

    An IPv6 visitor counts as its /64 block: one connection holds the whole block and could rotate.
    """
    value = request.headers.get("cf-connecting-ip", "").strip()
    try:
        address = ipaddress.ip_address(value)
    except ValueError:
        return SHARED_ADDRESS
    if address.version == 6:
        return str(ipaddress.ip_network(f"{address}/64", strict=False))
    return str(address)


class PasswordGuard:
    def __init__(
        self,
        *,
        clock: Callable[[], float] = time.monotonic,
        delay: float = 1.0,
        address_limit: int = 5,
        address_window: float = 900.0,
        global_limit: int = 50,
        global_window: float = 3600.0,
        max_addresses: int = 10_000,
    ) -> None:
        self._clock = clock
        self._delay = delay
        self._address_limit = address_limit
        self._address_window = address_window
        self._global_limit = global_limit
        self._global_window = global_window
        self._max_addresses = max_addresses
        self._lock = asyncio.Lock()
        self._failures: dict[str, list[float]] = {}
        self._locked: dict[str, float] = {}
        self._global: list[float] = []
        self._closed_until = 0.0

    async def attempt(self, address: str, check: Callable[[], bool]) -> Verdict:
        """Refuse a closed sign-in or a locked address before `check` runs; queue every guess."""
        if (refused := self._refusal(address)) is not None:
            return refused
        async with self._lock:
            # The state may have changed while this guess waited in line.
            if (refused := self._refusal(address)) is not None:
                return refused
            if check():
                self._failures.pop(address, None)
                return "ok"
            self._record(address)
            await asyncio.sleep(self._delay)
            return "bad_credentials"

    def _refusal(self, address: str) -> Verdict | None:
        now = self._clock()
        if now < self._closed_until:
            return "sign_in_paused"
        until = self._locked.get(address)
        if until is not None:
            if now < until:
                return "password_locked"
            del self._locked[address]
        return None

    def _record(self, address: str) -> None:
        now = self._clock()
        times = [t for t in self._failures.pop(address, []) if now - t < self._address_window]
        times.append(now)
        if len(times) >= self._address_limit:
            self._locked[address] = now + self._address_window
            logger.warning("password sign-in locked for %s", address)
        else:
            self._failures[address] = times  # re-inserted last: the map drops its oldest key first
            while len(self._failures) > self._max_addresses:
                del self._failures[next(iter(self._failures))]
        self._global = [t for t in self._global if now - t < self._global_window]
        self._global.append(now)
        if len(self._global) >= self._global_limit:
            self._closed_until = now + self._global_window
            self._global = []
            logger.warning("password sign-in paused for an hour")
