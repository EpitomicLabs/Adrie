"""A Threads profile's posts from its embedded JSON (names, words and links are made up)."""

from __future__ import annotations

import json
from typing import Any

import pytest

from adrie_control_plane.acquisition.models import (
    AcquisitionReason,
    DiscoveryReason,
    ProfileDiscovery,
)
from adrie_control_plane.acquisition.threads_discovery import ThreadsProfileDiscovery
from adrie_control_plane.acquisition.threads_service import RequestFetchError


def _image(name: str) -> dict[str, Any]:
    url = f"https://cdn.example/{name}.jpg"
    return {"image_versions2": {"candidates": [{"url": url, "width": 10, "height": 10}]}}


def _post(code: str, owner: str = "Akun.Warga", **extra: Any) -> dict[str, Any]:
    return {
        "code": code,
        "user": {"username": owner},
        "caption": {"text": f"kata {code}"},
        "taken_at": 1_791_972_000,
        **extra,
    }


class Fetcher:
    def __init__(self, answer: Any) -> None:
        self.answer = answer
        self.urls: list[str] = []

    async def fetch(self, url: str) -> list[str]:
        self.urls.append(url)
        if isinstance(self.answer, Exception):
            raise self.answer
        items = [{"thread_items": [{"post": post}]} for post in self.answer]
        return [json.dumps({"data": {"edges": items}})]


async def _listed(answer: Any) -> tuple[Any, Fetcher]:
    fetcher = Fetcher(answer)
    discovery = ThreadsProfileDiscovery(fetcher)  # type: ignore[arg-type]
    return await discovery.discover(ProfileDiscovery(handle="akun.warga", limit=24)), fetcher


async def test_a_profile_gives_its_owners_videos_and_photos() -> None:
    video = {"video_versions": [{"url": "https://cdn.example/v.mp4"}]}
    result, fetcher = await _listed(
        [
            _post("FOTO", carousel_media=[_image("a"), _image("b")]),
            _post("VIDEO", **video),
            _post("CAMPUR", carousel_media=[_image("c"), video]),
            _post("TEKS"),
            _post("LAIN", owner="orang.lain", **_image("d")),
            _post("FOTO", carousel_media=[_image("a"), _image("b")]),
        ]
    )
    assert fetcher.urls == ["https://www.threads.com/@akun.warga"]
    assert [v.post_id for v in result.videos] == ["VIDEO", "CAMPUR"]
    assert [p.post_id for p in result.photos] == ["FOTO", "CAMPUR"]
    photo = result.photos[0]
    assert [str(u) for u in photo.image_urls] == [
        "https://cdn.example/a.jpg",
        "https://cdn.example/b.jpg",
    ]
    assert str(photo.canonical_url) == "https://www.threads.com/@Akun.Warga/post/FOTO"
    assert photo.caption == "kata FOTO" and photo.published_at is not None
    assert result.reason is None


@pytest.mark.parametrize(
    ("answer", "reason"),
    [
        (RequestFetchError(AcquisitionReason.LOGIN_WALL), DiscoveryReason.BLOCKED),
        (RequestFetchError(AcquisitionReason.REQUEST_TIMEOUT), DiscoveryReason.TIMEOUT),
        (RequestFetchError(AcquisitionReason.PROXY_FAILED), DiscoveryReason.PROXY_FAILED),
        ([], DiscoveryReason.NO_DATA),
    ],
)
async def test_a_page_without_posts_says_why(answer: Any, reason: DiscoveryReason) -> None:
    result, _ = await _listed(answer)
    assert (result.videos, result.photos, result.reason) == ([], [], reason)
