"""Keyword search for footage: TikTok and YouTube per query, X under one lease."""

from __future__ import annotations

import json
from typing import Any

import pytest

from adrie_control_plane.acquisition.models import (
    AcquisitionReason,
    DiscoveredVideo,
    DiscoveryDrops,
    DiscoveryReason,
    DiscoveryResult,
    KeywordDiscovery,
)
from adrie_control_plane.acquisition.youtube_service import YtDlpError
from adrie_control_plane.attribution.adapters.discovery import ProfileDiscoverer
from adrie_control_plane.footage.adapters.search import PlatformSearch
from adrie_control_plane.footage.adapters.x_search import XSearchDiscovery, parse_search
from adrie_control_plane.footage.adapters.youtube import YouTubeSearchDiscovery


def _tweet(rest_id: str, *, kind: str = "video") -> dict[str, Any]:
    """One result as the search page holds it since 2026-12 (names and words are made up)."""
    media: dict[str, Any] = {"__typename": "ApiMediaEntity", "type": kind}
    if kind == "video":
        media["video_info"] = {"duration_millis": 42_000, "variants": []}
    return {
        "__typename": "Tweet",
        "rest_id": rest_id,
        "core": {"user_results": {"result": {"core": {"screen_name": "warga_kemang"}}}},
        "details": {
            "full_text": f'banjir &amp; macet <b>"di kemang" {rest_id} https://t.co/abc',
            "created_at_ms": 1_791_972_000_000,
        },
        "counts": {"favorite_count": 12, "reply_count": 3, "retweet_count": 4, "quote_count": 1},
        "views": {"count": "1500"},
        "media_entities2": [media],
    }


def _timeline(*tweets: dict[str, Any]) -> dict[str, Any]:
    items = [{"item": {"itemContent": {"tweet_results": {"result": t}}}} for t in tweets]
    entries = [{"content": {"items": items}}]
    timeline = {"instructions": [{"type": "TimelineAddEntries", "entries": entries}]}
    return {"data": {"search_by_raw_query": {"search_timeline": {"timeline": timeline}}}}


def _page(*bodies: dict[str, Any]) -> str:
    """The page's own script: each answer is a JSON text inside a JavaScript string."""
    answers = "".join(
        "$R[1]={kind:0,value:" + json.dumps(json.dumps(body)).replace("<", "\\x3C") + "};"
        for body in ({"data": {"viewer": {"id": "1"}}}, *bodies)
    )
    return f"<html><body><script>{answers}</script></body></html>"


def _block(*bodies: dict[str, Any]) -> str:
    """The page since 2026-12-30: each answer is JSON in a data block of its own."""
    asked = [{"kind": 0, "requestId": n, "name": "SearchByRawQuery"} for n in range(len(bodies))]
    said = [
        [{"kind": 1, "requestId": n, "result": {"kind": 0, "value": body}}]
        for n, body in enumerate(bodies)
    ]
    blocks = "".join(
        '<script type="application/json" data-graphql-request-stream>'
        + json.dumps(block).replace("<", "\\u003c")
        + "</script>"
        for block in [asked, *said]
    )
    return f"<html><body>{blocks}</body></html>"


def test_parse_search_keeps_video_tweets_in_order() -> None:
    result = parse_search(
        [
            _timeline(
                _tweet("1000000001"),
                _tweet("1000000002", kind="photo"),
                _tweet("1000000004"),
            )
        ],
        limit=8,
    )
    assert [v.post_id for v in result.videos] == ["1000000001", "1000000004"]
    first = result.videos[0]
    assert str(first.canonical_url) == "https://x.com/warga_kemang/status/1000000001"
    assert first.caption == 'banjir & macet <b>"di kemang" 1000000001'
    assert first.duration_seconds == 42.0
    assert first.published_at == "2026-10-14T10:00:00Z"
    assert first.engagement == {"like": 12, "comment": 3, "share": 4, "play": 1500}
    assert result.drops == DiscoveryDrops(photo_posts=1)


def test_an_empty_timeline_is_an_answer_not_a_failure() -> None:
    result = parse_search([_timeline()], limit=8)
    assert result.videos == [] and result.reason is None and result.exhausted


class _Response:
    def __init__(self, page: str, url: str = "https://x.com/search?q=a", status: int = 200) -> None:
        self.body = page.encode()
        self.url = url
        self.status = status


def _x(pages: list[_Response | Exception], seen: list[str]) -> XSearchDiscovery:
    left = list(pages)

    async def get(url: str, **kwargs: Any) -> _Response:
        assert kwargs["impersonate"] == "chrome" and kwargs["timeout"] == 30
        seen.append(url)
        answer = left.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    pauses: list[float] = []

    async def sleep(seconds: float) -> None:
        pauses.append(seconds)

    discovery = XSearchDiscovery(get, sleep=sleep, pause=lambda: 7.0)
    discovery.pauses = pauses  # type: ignore[attr-defined]
    return discovery


FOUND = _Response(_page(_timeline(_tweet("1000000001"))))
EMPTY = _Response(_page(_timeline()))


async def test_every_query_is_one_plain_request_with_a_pause_between() -> None:
    """X answers inside the page since 2026-12: no browser (wf_9e29226f found nothing)."""
    seen: list[str] = []
    discovery = _x([FOUND, EMPTY], seen)
    batch = await discovery.search_many(["banjir kemang", "topik sepi"], 8)
    assert seen == [
        "https://x.com/search?q=banjir%20kemang&f=video&src=typed_query",
        "https://x.com/search?q=topik%20sepi&f=video&src=typed_query",
    ]
    assert discovery.pauses == [7.0]  # type: ignore[attr-defined]
    assert [v.post_id for v in batch.found["banjir kemang"]] == ["1000000001"]
    assert batch.found["topik sepi"] == []  # an empty answer is cached as empty
    assert not batch.refused and not batch.unavailable


@pytest.mark.parametrize(
    "refusal",
    [
        _Response("", status=429),
        _Response(_page({"errors": [{"code": 88, "message": "Rate limit"}]})),
        # A suspended account (2026-12-28): a page, a 200, and an error where the answer belongs.
        _Response(
            _page(
                {
                    "data": {"search_by_raw_query": {"id": "a", "search_timeline": {"id": "b"}}},
                    "errors": [{"message": "ProductDisabled (DenySuspendedUsers)"}],
                }
            )
        ),
    ],
)
async def test_a_refusal_stops_the_remaining_queries(refusal: _Response) -> None:
    seen: list[str] = []
    batch = await _x([refusal, FOUND], seen).search_many(["pertama", "kedua"], 8)
    assert batch.refused and batch.found == {} and len(seen) == 1


@pytest.mark.parametrize(
    ("refusal", "reason"),
    [
        (_Response("", status=429), "status=429 page=search said=[]"),
        (_Response("", "https://x.com/account/access?t=secret"), "page=account"),
        (_Response("", "https://x.com/secret"), "page=other"),
        (
            _Response(_page({"errors": [{"message": "DenySuspendedUsers secret", "code": 63}]})),
            "said=['63', 'deny', 'suspend']",
        ),
        (_Response(_page({"errors": True})), "said=[]"),
    ],
)
async def test_a_refusal_says_why_and_nothing_of_the_account(
    refusal: _Response, reason: str, caplog: pytest.LogCaptureFixture
) -> None:
    """2026-12-28: a replaced account was refused and nothing said whether it was suspended."""
    assert (await _x([refusal], []).search_many(["a"], 8)).refused
    assert reason in caplog.text and "secret" not in caplog.text


@pytest.mark.parametrize("page", ["<html></html>", _page(), _page({"data": {"other": 1}})])
async def test_a_page_without_an_answer_is_never_silent(
    page: str, caplog: pytest.LogCaptureFixture
) -> None:
    """X moved its answer once and every search stayed quietly empty (wf_9e29226f)."""
    seen: list[str] = []
    batch = await _x([FOUND, _Response(page), FOUND], seen).search_many(["a", "b", "c"], 8)
    assert batch.unavailable and not batch.refused and list(batch.found) == ["a"]
    assert len(seen) == 2 and "x search page unreadable" in caplog.text


@pytest.mark.parametrize(
    "wall",
    [
        "https://x.com/i/flow/login?redirect_after_login=%2Fsearch",
        "https://x.com/i/jf/onboarding",
    ],
)
async def test_a_redirect_to_a_signed_out_path_is_a_login_wall(wall: str) -> None:
    seen: list[str] = []
    batch = await _x([FOUND, _Response("", wall), FOUND], seen).search_many(["a", "b", "c"], 8)
    assert batch.login_wall and not batch.refused and len(seen) == 2
    assert [v.post_id for v in batch.found["a"]] == ["1000000001"]


class _Lease:
    account_id = "account-1"
    access = None
    leased_until = None


class _Leases:
    def __init__(self, free: bool = True) -> None:
        self.free = free
        self.leased: list[str] = []
        self.outcomes: list[object] = []

    async def mode(self, platform: str) -> str:
        return "fallback"

    async def lease(self, platform: str) -> _Lease | None:
        self.leased.append(platform)
        return _Lease() if self.free else None

    async def release(self, lease: object, outcome: object) -> None:
        self.outcomes.append(outcome)


class _XStub:
    def __init__(self, batch: Any) -> None:
        self.batch = batch
        self.calls: list[list[str]] = []

    async def search_many(self, queries: list[str], limit: int) -> Any:
        self.calls.append(list(queries))
        return self.batch


def _video(n: int) -> DiscoveredVideo:
    return DiscoveredVideo(
        post_id=f"100{n}", owner_handle="warga", canonical_url=f"https://x.com/warga/status/100{n}"
    )


def _platform_search(leases: _Leases, stub: _XStub) -> PlatformSearch:
    return PlatformSearch(
        ProfileDiscoverer({}, leases=leases),  # type: ignore[arg-type]
        leases,  # type: ignore[arg-type]
        x_search=lambda access: stub,
    )


async def test_x_takes_one_lease_for_every_query() -> None:
    from adrie_control_plane.footage.adapters.x_search import XSearchBatch

    leases = _Leases()
    stub = _XStub(XSearchBatch(found={"a": [_video(1)], "b": []}, refused=False, unavailable=False))
    batch = await _platform_search(leases, stub).search("x", ["a", "b", "bad\x00query"], 8)
    assert leases.leased == ["x"] and stub.calls == [["a", "b"]]  # the refused query never runs
    assert batch.found == {"a": [_video(1)], "b": []} and not batch.failed


async def test_threads_searches_under_one_lease_too() -> None:
    from adrie_control_plane.footage.adapters.x_search import XSearchBatch

    leases = _Leases()
    stub = _XStub(XSearchBatch(found={"a": [_video(1)]}))
    search = PlatformSearch(
        ProfileDiscoverer({}, leases=leases),  # type: ignore[arg-type]
        leases,  # type: ignore[arg-type]
        threads_search=lambda access: stub,
    )
    batch = await search.search("threads", ["a"], 8)
    assert leases.leased == ["threads"] and leases.outcomes == ["success"]
    assert batch.found == {"a": [_video(1)]} and not batch.failed


@pytest.mark.parametrize(
    ("found", "refused", "outcome", "failed", "wall"),
    [
        ({"a": [_video(1)]}, False, "success", False, False),
        ({"a": []}, False, None, False, False),  # an empty search is an answer (ruling P3)
        ({}, True, "blocked", True, False),  # only a refusal cools the account down
        ({"a": [_video(1)]}, False, "login_wall", True, True),  # an expired session wins
    ],
)
async def test_only_a_refusal_cools_the_x_account_down(
    found: dict[str, list[DiscoveredVideo]],
    refused: bool,
    outcome: str | None,
    failed: bool,
    wall: bool,
) -> None:
    from adrie_control_plane.footage.adapters.x_search import XSearchBatch

    leases = _Leases()
    stub = _XStub(XSearchBatch(found=found, refused=refused, unavailable=False, login_wall=wall))
    batch = await _platform_search(leases, stub).search("x", ["a"], 8)
    assert leases.outcomes == [outcome] and batch.failed is failed


async def test_no_free_x_account_means_no_signed_out_search(
    caplog: pytest.LogCaptureFixture,
) -> None:
    from adrie_control_plane.footage.adapters.x_search import XSearchBatch

    leases = _Leases(free=False)
    stub = _XStub(XSearchBatch(found={}, refused=False, unavailable=False))
    batch = await _platform_search(leases, stub).search("x", ["a"], 8)
    assert stub.calls == [] and batch.failed and batch.found == {}
    record = next(r for r in caplog.records if "no_free_account" in r.getMessage())
    assert record.levelname == "WARNING" and "platform=x" in record.getMessage()


async def test_tiktok_searches_each_query_and_keeps_what_it_found(
    caplog: pytest.LogCaptureFixture,
) -> None:
    calls: list[str] = []

    class Discovery:
        async def discover(self, request: KeywordDiscovery) -> DiscoveryResult:
            calls.append(request.query)
            if request.query == "boom":
                raise RuntimeError("browser died")
            return DiscoveryResult(
                kind="keyword", videos=[], pages=1, exhausted=True, drops=DiscoveryDrops()
            )

    leases = _Leases()
    search = PlatformSearch(
        ProfileDiscoverer({"tiktok": lambda access, scratch: Discovery()}, leases=None),
        leases,  # type: ignore[arg-type]
    )
    batch = await search.search("tiktok", ["a", "bad\x00query", "boom", "never"], 8)
    assert calls == ["a", "boom"]
    assert batch.found == {"a": []} and batch.failed
    text = caplog.text
    assert "platform=tiktok reason=RuntimeError" in text and "browser died" not in text


MONTH_URL = "https://www.youtube.com/results?search_query=banjir+kemang&sp=EgQIBBAB"


class _YtClient:
    def __init__(self, month: list[dict[str, Any]] | Exception | None = None) -> None:
        self.extracted: list[str] = []
        self.month = month or []

    async def listing(self, url: str, limit: int) -> dict[str, Any]:
        assert limit == 8
        if url == MONTH_URL:
            if isinstance(self.month, Exception):
                raise self.month
            return {"entries": self.month}
        assert url == "ytsearch8:banjir kemang"
        return {"entries": [{"id": f"vid{n:08d}", "view_count": n * 100} for n in range(1, 9)]}

    async def extract(self, url: str, *, comments: bool) -> dict[str, Any]:
        self.extracted.append(url)
        return {
            "id": url[-11:],
            "title": "banjir kemang",
            "duration": 50,
            "channel": "c",
            "uploader_id": "@kanal",
            "channel_id": "UC123",
            "view_count": 5,
            "like_count": 1,
        }


async def test_youtube_search_details_the_five_most_viewed() -> None:
    client = _YtClient()

    async def no_sleep(seconds: float) -> None:
        return None

    result = await YouTubeSearchDiscovery(client, sleep=no_sleep).discover(  # type: ignore[arg-type]
        KeywordDiscovery(query="banjir kemang", limit=8)
    )
    assert len(client.extracted) == 5
    assert client.extracted[0].endswith("vid00000008")
    assert result.kind == "keyword"
    assert len(result.videos) == 5


async def test_a_youtube_search_reads_this_months_videos_first() -> None:
    """43 of 73 found videos were older than the 30 days a story keeps (2026-12-28). Two places
    stay for any age: a clip that names the subject may be two years old."""
    month = [{"id": f"new{n:08d}", "view_count": n} for n in range(1, 6)]
    month.append({"id": "vid00000008", "view_count": 9})  # also the best of any age: read once
    client = _YtClient(month)
    await YouTubeSearchDiscovery(client, sleep=_no_sleep).discover(  # type: ignore[arg-type]
        KeywordDiscovery(query="banjir kemang", limit=8)
    )
    assert [url[-11:] for url in client.extracted] == [
        "vid00000008",
        "new00000005",
        "new00000004",
        "vid00000007",
        "vid00000006",
    ]


async def test_a_youtube_search_without_the_month_filter_works_as_before() -> None:
    refused = YtDlpError(AcquisitionReason.REQUEST_BLOCKED)
    client = _YtClient(refused)
    result = await YouTubeSearchDiscovery(client, sleep=_no_sleep).discover(  # type: ignore[arg-type]
        KeywordDiscovery(query="banjir kemang", limit=8)
    )
    assert len(client.extracted) == 5 and len(result.videos) == 5 and result.reason is None


@pytest.mark.parametrize(
    ("videos", "reason", "leased"),
    [
        (3, None, []),  # a short search answer is complete: no lease (ruling P5)
        (0, DiscoveryReason.CAPTCHA, ["tiktok"]),  # a captcha still leases once under fallback
        (0, None, []),  # an answer with no videos is an answer
    ],
)
async def test_a_keyword_search_leases_only_on_a_block(
    videos: int, reason: DiscoveryReason | None, leased: list[str]
) -> None:
    class Discovery:
        async def discover(self, request: KeywordDiscovery) -> DiscoveryResult:
            return DiscoveryResult(
                kind="keyword",
                videos=[_video(n) for n in range(videos)],
                pages=1,
                exhausted=True,
                drops=DiscoveryDrops(),
                reason=reason,
            )

    leases = _Leases(free=False)
    search = PlatformSearch(
        ProfileDiscoverer({"tiktok": lambda access, scratch: Discovery()}, leases=leases),  # type: ignore[arg-type]
        leases,  # type: ignore[arg-type]
    )
    await search.search("tiktok", ["banjir"], 8)
    assert leases.leased == leased


def test_keyword_discovery_refuses_control_characters() -> None:
    # Task 8 relies on this: a query KeywordDiscovery refuses is skipped, not sent.
    with pytest.raises(ValueError):
        KeywordDiscovery(query="\x00", limit=8)


class _FailingYtClient(_YtClient):
    def __init__(self, failing: set[int] | None = None, reason: AcquisitionReason | None = None):
        super().__init__()
        self._failing = failing
        self._reason = reason or AcquisitionReason.REQUEST_INCOMPLETE

    async def extract(self, url: str, *, comments: bool) -> dict[str, Any]:
        index = len(self.extracted)
        if self._failing is None or index in self._failing:
            self.extracted.append(url)
            raise YtDlpError(self._reason)
        return await super().extract(url, comments=comments)


async def _no_sleep(seconds: float) -> None:
    return None


@pytest.mark.parametrize(
    ("listing", "reason"),
    [
        ({"entries": []}, None),  # YouTube found nothing: an answer, not a failed search
        ({}, DiscoveryReason.NO_DATA),
    ],
)
async def test_a_youtube_search_that_finds_nothing_is_answered(
    listing: dict[str, Any], reason: DiscoveryReason | None
) -> None:
    """wf_2f1de844: an empty answer was shown as a failed search and asked for an account."""

    class Client(_YtClient):
        async def listing(self, url: str, limit: int) -> dict[str, Any]:
            return listing

    leases = _Leases(free=False)
    search = PlatformSearch(
        ProfileDiscoverer(
            {"youtube": lambda access, scratch: YouTubeSearchDiscovery(Client())},  # type: ignore[arg-type,dict-item]
            leases=leases,  # type: ignore[arg-type]
        ),
        leases,  # type: ignore[arg-type]
    )
    batch = await search.search("youtube", ["banjir kemang"], 8)
    assert batch.found == ({"banjir kemang": []} if reason is None else {})
    assert leases.leased == ([] if reason is None else ["youtube"])


async def test_one_bad_video_does_not_stop_or_block_a_youtube_search() -> None:
    client = _FailingYtClient({0})
    result = await YouTubeSearchDiscovery(client, sleep=_no_sleep).discover(  # type: ignore[arg-type]
        KeywordDiscovery(query="banjir kemang", limit=8)
    )
    assert len(client.extracted) == 5 and len(result.videos) == 4
    assert result.reason is None and result.drops.invalid == 1


async def test_a_youtube_search_where_every_detail_fails_reports_the_reason() -> None:
    client = _FailingYtClient(None, AcquisitionReason.REQUEST_BLOCKED)
    result = await YouTubeSearchDiscovery(client, sleep=_no_sleep).discover(  # type: ignore[arg-type]
        KeywordDiscovery(query="banjir kemang", limit=8)
    )
    assert result.videos == [] and result.reason is DiscoveryReason.BLOCKED


async def test_a_youtube_search_stops_once_two_details_are_refused() -> None:
    """Every refusal costs several addresses: five of them held a search for minutes."""
    client = _FailingYtClient(None, AcquisitionReason.REQUEST_BLOCKED)
    await YouTubeSearchDiscovery(client, sleep=_no_sleep).discover(  # type: ignore[arg-type]
        KeywordDiscovery(query="banjir kemang", limit=8)
    )
    assert len(client.extracted) == 2


async def test_a_slow_youtube_search_answers_with_what_it_has(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from adrie_control_plane.footage.adapters import youtube

    monkeypatch.setattr(youtube, "DETAIL_SECONDS", 0.0)
    client = _YtClient()
    result = await YouTubeSearchDiscovery(client, sleep=_no_sleep).discover(  # type: ignore[arg-type]
        KeywordDiscovery(query="banjir kemang", limit=8)
    )
    assert len(client.extracted) == 1 and len(result.videos) == 1 and result.reason is None


def test_youtube_searches_share_one_signed_out_route() -> None:
    from adrie_control_plane.acquisition.accounts.route import SignedOutRoute
    from adrie_control_plane.footage.adapters.search import build_platform_search

    async def lookup() -> str | None:
        return None

    route = SignedOutRoute(lookup)
    discoverer = build_platform_search(None, route)._discoverer
    first, second = (discoverer._factories["youtube"](None, None) for _ in range(2))  # type: ignore[arg-type]
    assert first._client._route is route and second._client._route is route


async def test_a_request_that_times_out_keeps_the_earlier_answer() -> None:
    batch = await _x([FOUND, TimeoutError()], []).search_many(["a", "b"], 8)
    assert [v.post_id for v in batch.found["a"]] == ["1000000001"]
    assert batch.unavailable and not batch.refused and not batch.proxy_failed


async def test_an_x_search_that_dies_on_the_proxy_says_so() -> None:
    refused = RuntimeError("Failed to perform, curl: (56) CONNECT tunnel failed, response 407")
    batch = await _x([refused], []).search_many(["a"], 8)
    assert batch.proxy_failed and batch.unavailable and not batch.refused


@pytest.mark.parametrize(
    ("verdict", "released"),
    [
        ("auth_failed", ("proxy_failed", "auth_failed")),
        ("ok", (None, None)),  # a blip: the account keeps its health and the proxy its mark
    ],
)
async def test_an_x_proxy_failure_marks_the_proxy_not_the_account(
    verdict: str, released: tuple[str | None, str | None]
) -> None:
    from types import SimpleNamespace

    from adrie_control_plane.footage.adapters.x_search import XSearchBatch

    seen: list[tuple[object, object]] = []
    checked: list[str] = []

    class Leases(_Leases):
        async def lease(self, platform: str) -> Any:
            return SimpleNamespace(access=SimpleNamespace(proxy="http://1.2.3.4:80"))

        async def release(
            self, lease: object, outcome: object, proxy_result: object = None
        ) -> None:
            seen.append((outcome, proxy_result))

    async def check(proxy: str) -> str:
        checked.append(proxy)
        return verdict

    leases = Leases()
    batch = await PlatformSearch(
        ProfileDiscoverer({}, leases=leases),  # type: ignore[arg-type]
        leases,  # type: ignore[arg-type]
        x_search=lambda access: _XStub(XSearchBatch(unavailable=True, proxy_failed=True)),
        check=check,  # type: ignore[arg-type]
    ).search("x", ["a"], 8)
    assert batch.failed and seen == [released] and checked == ["http://1.2.3.4:80"]


@pytest.mark.parametrize("platform", ["x", "threads"])
async def test_an_anonymous_platform_never_spends_its_account(platform: str) -> None:
    from adrie_control_plane.footage.adapters.x_search import XSearchBatch

    class Anonymous(_Leases):
        async def mode(self, platform: str) -> str:
            return "anonymous"

    leases = Anonymous()
    stub = _XStub(XSearchBatch(found={"a": [_video(1)]}))
    batch = await PlatformSearch(
        ProfileDiscoverer({}, leases=leases),  # type: ignore[arg-type]
        leases,  # type: ignore[arg-type]
        x_search=lambda access: stub,
        threads_search=lambda access: stub,
    ).search(platform, ["a"], 8)
    assert leases.leased == [] and stub.calls == [] and batch.failed


def _keyword_result(reason: DiscoveryReason | None, *videos: DiscoveredVideo) -> DiscoveryResult:
    return DiscoveryResult(
        kind="keyword",
        videos=list(videos),
        pages=0,
        exhausted=False,
        drops=DiscoveryDrops(),
        reason=reason,
    )


def _found() -> DiscoveredVideo:
    return DiscoveredVideo(
        post_id="7400000000000000001",
        owner_handle="warga",
        canonical_url="https://www.tiktok.com/@warga/video/7400000000000000001",
    )


class _AccountLeases(_Leases):
    async def lease(self, platform: str) -> Any:
        from types import SimpleNamespace

        return SimpleNamespace(access="signed in") if await super().lease(platform) else None


async def _tiktok_searches(
    signed_in: DiscoveryResult | Exception, leases: _Leases, queries: list[str]
) -> tuple[Any, list[bool]]:
    """Signed out, TikTok captures nothing; with an account it answers `signed_in`."""
    runs: list[bool] = []

    class Discovery:
        def __init__(self, access: object) -> None:
            self.access = access

        async def discover(self, request: KeywordDiscovery) -> DiscoveryResult:
            runs.append(self.access is not None)
            if self.access is None:
                return _keyword_result(DiscoveryReason.NO_DATA)
            if isinstance(signed_in, Exception):
                raise signed_in
            return signed_in

    discoverer = ProfileDiscoverer(
        {"tiktok": lambda access, scratch: Discovery(access)},
        leases=leases,  # type: ignore[arg-type]
    )
    return await PlatformSearch(discoverer, leases).search("tiktok", queries, 8), runs  # type: ignore[arg-type]


async def test_a_tiktok_search_that_captured_nothing_asks_again_with_an_account() -> None:
    leases = _AccountLeases()
    batch, runs = await _tiktok_searches(_keyword_result(None, _found()), leases, ["a"])
    assert runs == [False, True] and leases.outcomes == ["success"]
    assert [video.owner_handle for video in batch.found["a"]] == ["warga"] and not batch.failed


@pytest.mark.parametrize(
    "signed_in",
    [
        _keyword_result(DiscoveryReason.NO_DATA),
        _keyword_result(DiscoveryReason.CAPTCHA),
        RuntimeError("the browser died"),
    ],
)
async def test_a_search_no_one_answered_is_not_kept_and_the_next_query_runs(
    signed_in: DiscoveryResult | Exception,
) -> None:
    batch, runs = await _tiktok_searches(signed_in, _AccountLeases(), ["a", "b"])
    # No entry, since a run caches each for a day; not failed, since that ends a run early.
    assert batch.found == {} and not batch.failed
    assert runs == [False, True, False, True]


async def test_a_silent_search_without_a_free_account_lets_the_next_query_run() -> None:
    batch, runs = await _tiktok_searches(
        _keyword_result(None, _found()), _AccountLeases(free=False), ["a", "b"]
    )
    assert batch.found == {} and not batch.failed and runs == [False, False]


@pytest.mark.parametrize(
    "timeline",
    [
        None,
        {},
        {"search_timeline": {"timeline": {"instructions": []}}},  # an error beside no results
    ],
)
async def test_a_refusal_in_the_place_of_the_answer_is_no_empty_search(timeline: Any) -> None:
    body = {"data": {"search_by_raw_query": timeline}, "errors": [{"code": 88}]}
    batch = await _x([_Response(_page(body))], []).search_many(["a"], 8)
    assert batch.refused and batch.found == {}


async def test_an_error_beside_real_results_keeps_them() -> None:
    body = {**_timeline(_tweet("1000000001")), "errors": [{"code": 1}]}
    batch = await _x([_Response(_page(body))], []).search_many(["a"], 8)
    assert not batch.refused and len(batch.found["a"]) == 1


async def test_an_answer_in_a_data_block_is_read_too() -> None:
    """X moved its answer again on 2026-12-30: a run about a story that began on X got none."""
    viewer = {"data": {"viewer": {"id": "1"}}}
    pages = [
        _Response(_block(viewer, _timeline(_tweet("1000000001")))),
        _Response(_block(viewer, _timeline())),
        _Response(_block({"errors": [{"message": "Rate limit exceeded", "code": 88}]})),
    ]
    batch = await _x(pages, []).search_many(["a", "b", "c"], 8)
    assert [v.caption for v in batch.found["a"]] == ['banjir & macet <b>"di kemang" 1000000001']
    assert batch.found["b"] == [] and list(batch.found) == ["a", "b"]
    assert batch.refused and not batch.unavailable


@pytest.mark.parametrize("block", ["{not json", "1", "{}", '["x", {"result": 1}]'])
async def test_a_data_block_without_an_answer_is_never_silent(block: str) -> None:
    page = f"<script data-graphql-request-stream>{block}</script>"
    batch = await _x([_Response(page)], []).search_many(["a"], 8)
    assert batch.unavailable and batch.found == {}


async def test_a_lock_page_of_x_is_a_refusal() -> None:
    locked = _Response("", "https://x.com/account/access")
    batch = await _x([FOUND, locked], []).search_many(["a", "b"], 8)
    assert batch.refused and list(batch.found) == ["a"]
