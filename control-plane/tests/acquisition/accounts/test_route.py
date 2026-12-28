"""The signed-out way to a platform that refuses this host's own address."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from adrie_control_plane.acquisition.accounts.route import SignedOutRoute, pinned, unpinned
from adrie_control_plane.acquisition.accounts.runner import proxy_verdict

ROTATING = "http://user__cr.id:secret@gw.dataimpulse.com:823"


def test_a_session_id_holds_one_address_of_a_rotating_proxy() -> None:
    assert pinned(ROTATING, "abc") == (
        "http://user__cr.id;sessid.abc:secret@gw.dataimpulse.com:823"
    )
    plain = "http://user:secret@gw.dataimpulse.com:823"
    assert pinned(plain, "abc") == "http://user__sessid.abc:secret@gw.dataimpulse.com:823"


@pytest.mark.parametrize(
    "proxy",
    [
        "http://user:secret@proxy.example:823",  # another provider's syntax is not known
        "http://user:secret@gw.dataimpulse.com:10000",  # a sticky port holds its own address
        "http://gw.dataimpulse.com:823",
    ],
)
def test_any_other_proxy_stays_as_it_is(proxy: str) -> None:
    assert pinned(proxy, "abc") == proxy


async def test_a_route_offers_the_direct_way_then_fresh_addresses() -> None:
    async def lookup() -> str | None:
        return ROTATING

    route = SignedOutRoute(lookup)
    ways = [way async for way in route.ways()]
    assert ways[0] == "" and len(ways) == 4 and len(set(ways)) == 4


async def test_the_address_that_worked_is_offered_first() -> None:
    async def lookup() -> str | None:
        return ROTATING

    route = SignedOutRoute(lookup)
    route.worked("http://good")
    assert await anext(route.ways()) == "http://good"
    route.worked("")  # a direct answer says nothing against the address
    assert [way async for way in route.ways()][:2] == ["http://good", ""]
    assert await anext(route.ways()) == ""  # it failed just now: not tried first again


async def test_without_a_proxy_only_the_direct_way_is_left() -> None:
    async def none() -> str | None:
        return None

    async def broken() -> str | None:
        raise RuntimeError("database down")

    for lookup in (none, broken):
        assert [way async for way in SignedOutRoute(lookup).ways()] == [""]


async def test_a_proxy_that_does_not_rotate_is_tried_once() -> None:
    async def lookup() -> str | None:
        return "http://user:secret@proxy.example:8080"

    assert len([way async for way in SignedOutRoute(lookup).ways()]) == 2


@pytest.mark.parametrize(
    "proxy",
    [
        ROTATING,
        "http://user:secret@gw.dataimpulse.com:823",
        "http://1.2.3.4:8080",
        "http://user__sessid.own:secret@proxy.example:823",  # another provider's own words
    ],
)
def test_a_held_address_can_be_let_go(proxy: str) -> None:
    assert unpinned(pinned(proxy, "abc")) == proxy


async def test_a_dead_address_never_marks_the_whole_proxy_as_failing() -> None:
    """Five accounts share the proxy: one dead address must not stop them all."""
    checked: list[str] = []

    async def check(proxy: str) -> str:
        checked.append(proxy)
        return "ok"

    access = SimpleNamespace(proxy=pinned(ROTATING, "abc"))
    assert await proxy_verdict(check, SimpleNamespace(access=access)) is None  # type: ignore[arg-type]
    assert checked == [ROTATING]
