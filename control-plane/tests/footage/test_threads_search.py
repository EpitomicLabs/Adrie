"""Threads keyword search for footage: one signed-in page per query, video posts only."""

from __future__ import annotations

import json
from typing import Any

import pytest

from adrie_control_plane.footage.adapters.threads_search import ThreadsSearchDiscovery


def _post(code: str, *, video: bool = True, **extra: Any) -> dict[str, Any]:
    """One result as the search page holds it on 2026-12-28 (names and words are made up)."""
    return {
        "code": code,
        "user": {"username": "warga.kemang"},
        "caption": {"text": f"banjir kemang {code}"},
        "taken_at": 1_791_972_000,
        "like_count": 12,
        "text_post_app_info": {"direct_reply_count": 3, "repost_count": 4, "reshare_count": 5},
        "video_versions": [{"url": "https://cdn.example/v.mp4"}] if video else None,
        **extra,
    }


def _results(*posts: dict[str, Any]) -> dict[str, Any]:
    edges = [{"node": {"thread": {"thread_items": [{"post": post}]}}} for post in posts]
    return {"require": [[{"__bbox": {"result": {"data": {"searchResults": {"edges": edges}}}}}]]}


class _Page:
    def __init__(self, *documents: Any, url: str = "", status: int = 200) -> None:
        self.url = url or "https://www.threads.com/search?q=a"
        self.status = status
        self._texts = [json.dumps(document) for document in documents]

    def css(self, _selector: str) -> Any:
        texts = self._texts

        class Found:
            def getall(self) -> list[str]:
                return texts

        return Found()


def _threads(answers: list[Any], seen: list[str]) -> ThreadsSearchDiscovery:
    async def get(url: str, **_kwargs: Any) -> Any:
        seen.append(url)
        answer = answers[len(seen) - 1]
        if isinstance(answer, Exception):
            raise answer
        return answer

    async def sleep(_seconds: float) -> None: ...

    return ThreadsSearchDiscovery(get, sleep=sleep, pause=lambda: 0.0)


FOUND = _Page({"other": 1}, _results(_post("AAA1")))


async def test_the_search_page_answers_with_its_video_posts() -> None:
    quoted = {
        "code": "QUOTED",
        "user": {"username": "lain"},
        "video_versions": [{"url": "https://c"}],
    }
    page = _Page(
        _results(
            _post("AAA1"),
            _post("AAA2", video=False),
            _post("AAA3", video=False, carousel_media=[_post("x", video=True)]),
            _post("AAA4", video=False, text_post_app_info={"share_info": {"quoted_post": quoted}}),
        )
    )
    seen: list[str] = []
    threads = _threads([page, _Page(_results())], seen)
    batch = await threads.search_many(["banjir kemang", "sepi"], 8)
    assert seen[0] == "https://www.threads.com/search?q=banjir%20kemang&serp_type=default"
    videos = batch.found["banjir kemang"]
    assert [video.post_id for video in videos] == ["AAA1", "AAA3"]  # a quoted post is another's
    first = videos[0]
    assert str(first.canonical_url) == "https://www.threads.com/@warga.kemang/post/AAA1"
    assert (first.owner_handle, first.caption) == ("warga.kemang", "banjir kemang AAA1")
    assert first.published_at == "2026-10-14T10:00:00Z"
    assert first.engagement == {"like": 12, "comment": 3, "share": 5}
    assert batch.found["sepi"] == []  # an empty search is an answer
    assert not (batch.refused or batch.unavailable or batch.login_wall)


@pytest.mark.parametrize(
    ("answer", "flag"),
    [
        (_Page(url="https://www.threads.com/login?next=x"), "login_wall"),
        (_Page(url="https://www.instagram.com/challenge/?next=x"), "refused"),
        (_Page(status=429), "refused"),
        (_Page(status=503), "unavailable"),  # the site is down: nothing against the account
        (_Page({"other": 1}), "unavailable"),  # signed out, the page holds no results at all
        (TimeoutError(), "unavailable"),
    ],
)
async def test_a_page_without_an_answer_stops_the_searches(answer: Any, flag: str) -> None:
    seen: list[str] = []
    batch = await _threads([FOUND, answer, FOUND], seen).search_many(["a", "b", "c"], 8)
    assert len(seen) == 2 and list(batch.found) == ["a"]
    flags = ("login_wall", "refused", "unavailable")
    assert [name for name in flags if getattr(batch, name)] == [flag]
