"""The source a repost's own text links to (operator, 2026-12-31): the clip of a stream names the
stream in its description, and its credit goes there, never to the account that cut it."""

from __future__ import annotations

import pytest

from adrie_control_plane.attribution.links import linked_source

STREAM = "https://www.youtube.com/watch?v=A1b2C3d4E5f"


async def _owner(url: str) -> str | None:
    return {STREAM: "streamer", "https://www.youtube.com/watch?v=Other000000": "lain"}.get(url)


async def _named(text: str, owner: str = "klipku") -> tuple[str, str, str] | None:
    found = await linked_source(text, owner, _owner)
    return found and (found.platform, found.owner_handle, str(found.canonical_url))


@pytest.mark.parametrize(
    "text",
    [
        "Seru banget\nSumber: https://www.youtube.com/live/A1b2C3d4E5f?si=abc\nDonasi: https://tako.id/k",
        "full: youtu.be/A1b2C3d4E5f.",
    ],
)
async def test_a_linked_video_names_its_account(text: str) -> None:
    assert await _named(text) == ("youtube", "streamer", STREAM)


@pytest.mark.parametrize(
    ("text", "account"),
    [
        (
            "https://www.tiktok.com/@sumber.asli/video/7400000000000000001",
            ("tiktok", "sumber.asli"),
        ),
        ("dari https://x.com/sumber/status/1800000000000000001?s=20", ("x", "sumber")),
    ],
)
async def test_other_platforms_name_the_account_in_the_link(
    text: str, account: tuple[str, str]
) -> None:
    found = await _named(text)
    assert found is not None and found[:2] == account


@pytest.mark.parametrize(
    "text",
    [
        "",
        "Ikuti: https://www.instagram.com/klipku/ https://www.tiktok.com/@klipku",
        "https://www.youtube.com/@streamer https://www.youtube.com/playlist?list=PL123",
        "https://www.tiktok.com/@klipku/video/7400000000000000001",  # the account's own
        f"Musik: {STREAM}",
        f"{STREAM} dan https://youtu.be/Other000000",  # two accounts: which one is not said
        "https://youtu.be/Gone0000000",  # no public name
        "https://www.instagram.com/reel/DabcdEFGhij/",  # the link names no account
    ],
)
async def test_any_other_link_names_no_source(text: str) -> None:
    assert await _named(text) is None
