"""Footage step emissions over the service fakes (phase 3, D3).

One representative build with a search hit on one platform and a creator listing runs the
real `FootageBuilder.build` inside `progress.scoped` with a fake sink.
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any, ClassVar

import pytest
from sqlalchemy import create_engine

from adrie_control_plane import progress
from adrie_control_plane.footage.models import SearchBatch
from adrie_control_plane.infrastructure.footage_store import FootageStore
from adrie_control_plane.infrastructure.source_account_models import Base
from adrie_control_plane.progress import StepRecord, StepScope
from tests.footage.test_service import (
    NOW,
    Cards,
    CreatorListing,
    Search,
    _builder,
    _creator,
    _hits,
    _inputs,
    _own,
    _report,
    _slides,
    _video,
)

FOOTAGE_SCOPE = StepScope(workflow_id="wf_a", stage="footage", attempt=1)


class StepSink:
    def __init__(self) -> None:
        self.records: list[StepRecord] = []

    def append(self, scope: StepScope, record: StepRecord) -> None:
        self.records.append(record)


@pytest.fixture
def sink() -> StepSink:
    installed = StepSink()
    progress.install(installed)
    return installed


@pytest.fixture
def store(tmp_path: Path) -> FootageStore:
    """The service-test store: a file database, because the builder calls it from threads."""
    engine = create_engine(f"sqlite:///{tmp_path / 'footage.db'}")
    Base.metadata.create_all(engine)
    return FootageStore(engine, clock=lambda: NOW)


def sequence(sink: StepSink) -> list[tuple[str, int | None, int | None, dict | None]]:
    return [(r.code, r.n, r.total, r.params) for r in sink.records]


@pytest.mark.asyncio
async def test_a_build_plans_searches_screens_and_keeps(
    sink: StepSink, store, tmp_path: Path
) -> None:
    ports = _creator(CreatorListing(videos=[_own(1, "banjir kemang dari sisi lain")], photos=[]))
    builder = _builder(store, search=Search(_hits(_video(1))), **ports)

    with progress.scoped(FOOTAGE_SCOPE):
        result = await builder.build(_inputs(tmp_path))

    assert result.status == "ok"
    steps = sequence(sink)
    assert steps[0] == ("footage.plan_queries", None, None, {"count": 2})
    # The platforms search concurrently and each reports a completion count (1..4),
    # never its index in SEARCH_PLATFORMS; which intermediate counts survive the
    # one-second coalescing window is timing.
    searches = [step for step in steps if step[0] == "footage.search_platforms"]
    assert 2 <= len(searches) <= 4
    for _, n, total, params in searches:
        assert total == 4
        assert params is not None and params["platform"] in ("tiktok", "youtube", "x", "threads")
        assert 1 <= n <= 4
    assert searches[-1][1] == 4
    ordered = [code for code, *_ in steps]
    last_search = max(i for i, code in enumerate(ordered) if code == "footage.search_platforms")
    assert ordered.index("footage.creator_listing") > last_search
    assert steps[-2:] == [
        ("footage.screen_clips", 2, 2, None),
        ("footage.keep_clips", None, None, {"count": 2}),
    ]


class StaggeredSearch(Search):
    """X answers at once, the other platforms later, so X settles first."""

    delays: ClassVar[dict[str, float]] = {
        "tiktok": 0.30,
        "youtube": 0.15,
        "threads": 0.45,
        "x": 0.0,
    }

    async def search(self, platform: str, queries: Any, limit: int) -> Any:
        await asyncio.sleep(self.delays[platform])
        return await super().search(platform, queries, limit)


@pytest.mark.asyncio
async def test_a_platform_that_finishes_first_reports_the_first_completion(
    sink: StepSink, store, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # No coalescing holds: each platform's completion count is recorded as it lands.
    monkeypatch.setattr(progress, "COALESCE_SECONDS", 0.0)
    ports = _creator(CreatorListing(videos=[_own(1, "banjir kemang dari sisi lain")], photos=[]))
    builder = _builder(store, search=StaggeredSearch(_hits(_video(1))), **ports)

    with progress.scoped(FOOTAGE_SCOPE):
        result = await builder.build(_inputs(tmp_path))

    assert result.status == "ok"
    searches = [step for step in sequence(sink) if step[0] == "footage.search_platforms"]
    counts = {params["platform"]: n for _, n, _, params in searches}
    # X is third in SEARCH_PLATFORMS but finishes first, so its n is a completion
    # count, not the platform index.
    assert counts == {"x": 1, "youtube": 2, "tiktok": 3, "threads": 4}
    assert searches[-1][1:3] == (4, 4)


class TroubledSearch(StaggeredSearch):
    """X refuses, TikTok leaves its queries unanswered, YouTube finds nothing."""

    async def search(self, platform: str, queries: Any, limit: int) -> SearchBatch:
        await asyncio.sleep(self.delays[platform])
        if platform == "youtube":
            return SearchBatch(found={query: [] for query in queries}, failed=False)
        return SearchBatch(found={}, failed=platform == "x")


@pytest.mark.asyncio
async def test_a_platform_that_did_not_answer_is_a_warning_not_a_finished_search(
    sink: StepSink, store, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # wf_52108d7e4944287a077f1726: X never loaded and the run page still said "Searched X".
    monkeypatch.setattr(progress, "COALESCE_SECONDS", 0.0)
    ports = _creator(CreatorListing(videos=[_own(1, "banjir kemang dari sisi lain")], photos=[]))
    with progress.scoped(FOOTAGE_SCOPE):
        await _builder(store, search=TroubledSearch(), **ports).build(_inputs(tmp_path))

    searched = [
        (r.code, r.kind, (r.params or {})["platform"], r.n)
        for r in sink.records
        if "search" in r.code
    ]
    assert searched == [
        ("footage.search_failed", "warning", "x", 1),
        ("footage.search_platforms", "progress", "youtube", 2),
        ("footage.search_failed", "warning", "tiktok", 3),
        ("footage.search_failed", "warning", "threads", 4),
    ]


@pytest.mark.asyncio
async def test_a_creator_whose_videos_cannot_be_listed_is_a_warning(
    sink: StepSink, store, tmp_path: Path
) -> None:
    with progress.scoped(FOOTAGE_SCOPE):
        await _builder(store, search=Search(_hits(_video(1))), **_creator(None)).build(
            _inputs(tmp_path)
        )
    failed = [(r.kind, r.params) for r in sink.records if r.code == "footage.listing_failed"]
    assert failed == [("warning", {"platform": "tiktok"})]


@pytest.mark.asyncio
async def test_the_posts_own_videos_left_out_are_a_warning_with_the_reason(
    sink: StepSink, store, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # wf_9c80e5634d597494d36c85b8: two of three videos went missing and the run page was silent.
    from adrie_control_plane.assembly.models import MainOcr
    from adrie_control_plane.footage import service

    async def ocr(video: Any, *args: Any, **kwargs: Any) -> Any:
        subtitled = Path(video).name in ("slide-2.mp4", "slide-3.mp4")
        return MainOcr(
            analyzed_at=NOW,
            requested_frames=4,
            valid_frames=4,
            outcome="subtitle" if subtitled else "clean",
            trim_start=0.0,
            mute_audio=subtitled,
            subtitle_blur=[{"x": 0.1, "y": 0.8, "w": 0.8, "h": 0.1}] if subtitled else [],
        )

    monkeypatch.setattr(service, "analyze_main_ocr", ocr)
    _slides(tmp_path, 12)
    with progress.scoped(FOOTAGE_SCOPE):
        result = await _builder(store).build(
            _inputs(tmp_path, _report(slides=12, platform="threads"))
        )

    # Eleven later videos: two carry subtitles, eight fill the run, one is over its limit.
    assert result.admitted == 8
    unused = [(r.kind, r.params) for r in sink.records if r.code == "footage.own_video_unused"]
    assert unused == [
        ("warning", {"reason": "subtitle", "count": 2}),
        ("warning", {"reason": "unchecked", "count": 1}),
    ]
    assert sink.records[-1].code == "footage.keep_clips"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("event", "caption", "warned"),
    [
        ("Kasus penipuan tiket", "Heboh di loket Istora", True),
        ("Kasus penipuan tiket", "Wanita Loket akhirnya bicara", False),  # a clip got through
        ("Kericuhan loket Istora", "Resep nasi goreng", False),  # the story was clear enough
    ],
)
async def test_a_story_too_vague_to_match_a_clip_is_a_warning(
    sink: StepSink, store, tmp_path: Path, event: str, caption: str, warned: bool
) -> None:
    # wf_9c80e5634d597494d36c85b8: 37 clips turned away, and nothing said the story was the cause.
    from adrie_control_plane.footage.context import CardPerson, ContextCard

    card = ContextCard(
        people=[CardPerson(name="Wanita Loket")], event=event, queries=["ricuh loket"]
    )
    with progress.scoped(FOOTAGE_SCOPE):
        await _builder(
            store,
            search=Search(_hits(_video(1, caption=caption), query="ricuh loket")),
            card=Cards(card),
            context_enabled=True,
        ).build(_inputs(tmp_path))
    vague = [(r.kind, r.params) for r in sink.records if r.code == "footage.story_vague"]
    assert vague == ([("warning", {"count": 1})] if warned else [])


@pytest.mark.asyncio
async def test_a_post_whose_videos_are_all_used_has_no_warning(
    sink: StepSink, store, tmp_path: Path
) -> None:
    _slides(tmp_path, 3)
    with progress.scoped(FOOTAGE_SCOPE):
        await _builder(store).build(_inputs(tmp_path, _report(slides=3, platform="threads")))
    assert [r.code for r in sink.records if r.kind == "warning"] == []
