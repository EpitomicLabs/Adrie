"""The env password sign-in lockout (spec 2026-12-22-password-sign-in-lockout-design)."""

import asyncio
import time

import pytest
from starlette.requests import Request

from adrie_control_plane.auth.password_guard import SHARED_ADDRESS, PasswordGuard, client_address


class Check:
    """A constant answer that counts how often it was asked."""

    def __init__(self, answer: bool) -> None:
        self.answer = answer
        self.calls = 0

    def __call__(self) -> bool:
        self.calls += 1
        return self.answer


def guard(now: list[float], **limits) -> PasswordGuard:
    return PasswordGuard(clock=lambda: now[0], delay=limits.pop("delay", 0), **limits)


async def fail(subject: PasswordGuard, address: str, times: int = 1) -> list[str]:
    return [await subject.attempt(address, Check(False)) for _ in range(times)]


async def test_five_failures_lock_the_address_for_fifteen_minutes() -> None:
    now = [0.0]
    subject = guard(now)
    wrong = Check(False)
    verdicts = [await subject.attempt("203.0.113.7", wrong) for _ in range(6)]
    assert verdicts == ["bad_credentials"] * 5 + ["password_locked"]
    assert wrong.calls == 5
    now[0] = 899
    assert await subject.attempt("203.0.113.7", Check(False)) == "password_locked"
    now[0] = 900
    assert await subject.attempt("203.0.113.7", Check(False)) == "bad_credentials"


async def test_a_correct_password_from_a_locked_address_is_refused() -> None:
    subject = guard([0.0])
    await fail(subject, "203.0.113.7", 5)
    right = Check(True)
    assert await subject.attempt("203.0.113.7", right) == "password_locked"
    assert right.calls == 0


async def test_other_addresses_are_not_locked() -> None:
    subject = guard([0.0])
    await fail(subject, "1.1.1.1", 5)
    assert await subject.attempt("2.2.2.2", Check(True)) == "ok"


async def test_failures_older_than_the_window_do_not_count() -> None:
    now = [0.0]
    subject = guard(now)
    await fail(subject, "203.0.113.7", 4)
    now[0] = 901
    assert await fail(subject, "203.0.113.7", 2) == ["bad_credentials", "bad_credentials"]


async def test_fifty_failures_close_the_sign_in_for_an_hour_then_reopen() -> None:
    now = [0.0]
    subject = guard(now)
    for n in range(50):
        await fail(subject, f"198.51.100.{n}")
    right = Check(True)
    assert await subject.attempt("192.0.2.1", right) == "sign_in_paused"
    assert right.calls == 0
    now[0] = 3599
    assert await subject.attempt("192.0.2.1", Check(True)) == "sign_in_paused"
    now[0] = 3600
    assert await subject.attempt("192.0.2.1", Check(True)) == "ok"
    # The count started over when the sign-in closed: one more failure does not close it again.
    assert await fail(subject, "192.0.2.2") == ["bad_credentials"]
    assert await subject.attempt("192.0.2.3", Check(True)) == "ok"


async def test_a_success_clears_only_that_address() -> None:
    subject = guard([0.0], global_limit=10)
    await fail(subject, "A", 4)
    assert await subject.attempt("A", Check(True)) == "ok"
    assert await fail(subject, "A", 4) == ["bad_credentials"] * 4
    await fail(subject, "B", 2)
    assert await subject.attempt("C", Check(True)) == "sign_in_paused"


async def test_parallel_guesses_queue_behind_the_delay() -> None:
    subject = PasswordGuard(delay=0.05)
    started = time.monotonic()
    await asyncio.gather(subject.attempt("A", Check(False)), subject.attempt("B", Check(False)))
    assert time.monotonic() - started >= 0.1


async def test_a_queued_guess_is_rechecked_after_the_lock() -> None:
    subject = PasswordGuard(delay=0.05, address_limit=1)
    wrong = Check(False)
    verdicts = await asyncio.gather(
        subject.attempt("203.0.113.7", wrong), subject.attempt("203.0.113.7", wrong)
    )
    assert sorted(verdicts) == ["bad_credentials", "password_locked"]
    assert wrong.calls == 1


async def test_the_address_map_is_capped() -> None:
    subject = guard([0.0], max_addresses=3)
    for n in range(5):
        await fail(subject, f"198.51.100.{n}")
    assert len(subject._failures) <= 3


def request_from(value: str | None) -> Request:
    headers = [] if value is None else [(b"cf-connecting-ip", value.encode())]
    return Request({"type": "http", "headers": headers})


@pytest.mark.parametrize(
    ("value", "key"),
    [
        ("203.0.113.7", "203.0.113.7"),
        ("2001:db8:1:2:aaaa::1", "2001:db8:1:2::/64"),
        ("2001:db8:1:2:bbbb::9", "2001:db8:1:2::/64"),
        ("2001:db8:1:3::1", "2001:db8:1:3::/64"),
        ("abc", SHARED_ADDRESS),
        (None, SHARED_ADDRESS),
    ],
)
def test_an_ipv6_host_counts_as_its_64_block(value, key) -> None:
    """One IPv6 connection holds a whole /64 and could rotate through it."""
    assert client_address(request_from(value)) == key
