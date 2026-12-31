"""Planner stage 1: the service that builds and keeps a draft's plan (spec 2026-11-13, 5)."""

from __future__ import annotations

import asyncio
import threading
from pathlib import Path
from typing import Any

import pytest

from adrie_control_plane.assembly.adapters.planner_model import (
    PhraseAnswer,
    PlannerUnavailable,
)
from adrie_control_plane.assembly.narration_timeline import VoicedBeat
from adrie_control_plane.assembly.planner_service import Planner
from adrie_control_plane.domain.edit_document_v2 import AssetRef
from adrie_control_plane.domain.narration import TranscriptSegment
from adrie_control_plane.domain.planner import BeatPlan, DraftPlan, PlanPhrase, words_key
from adrie_control_plane.domain.studio_imports import (
    COVER_TITLE,
    StudioMaterial,
    StudioMaterials,
)
from adrie_control_plane.voice.ports import WordTiming
from tests.assembly.test_narration_timeline import draft

DOC = "edoc_planner"


def words(text: str, step: float = 0.5, start: float = 0.0) -> list[WordTiming]:
    return [
        WordTiming(text=token, start_seconds=start + i * step, end_seconds=start + i * step + 0.4)
        for i, token in enumerate(text.split())
    ]


def voice(beat: str, text: str, step: float = 0.5) -> VoicedBeat:
    spoken = words(text, step)
    return VoicedBeat(
        beat=beat,  # type: ignore[arg-type]
        asset=AssetRef(
            asset_id=f"asset_voice_{beat}",
            project_id="project_001",
            kind="audio",
            duration_in_frames=300,
            has_audio=True,
            validation_state="ready",
        ),
        duration_seconds=spoken[-1].end_seconds,
        words=spoken,
    )


class Store:
    def __init__(self, plan: DraftPlan | None = None, shots: dict[str, Any] | None = None) -> None:
        self.plan = plan
        self.shots = shots or {}
        self.saved: list[DraftPlan] = []
        self.transcript = [
            TranscriptSegment(text="Penjilat nasional.", start_seconds=0.0, end_seconds=3.0)
        ]

    async def get_plan(self, _doc: str) -> DraftPlan | None:
        return self.plan

    async def set_plan(self, _doc: str, plan: DraftPlan) -> None:
        self.saved.append(plan)
        self.plan = plan

    async def get_shots(self, checksum: str) -> list[tuple[float, float]] | None:
        return self.shots.get(checksum)

    async def put_shots(self, checksum: str, spans: list[tuple[float, float]]) -> None:
        self.shots.setdefault(checksum, spans)

    async def get_transcript(self, _doc: str) -> list[TranscriptSegment]:
        return self.transcript


def ref(asset_id: str, kind: str = "video", frames: int | None = 900) -> AssetRef:
    return AssetRef(
        asset_id=asset_id,
        project_id="project_001",
        kind=kind,  # type: ignore[arg-type]
        duration_in_frames=frames if kind == "video" else None,
        has_audio=kind == "video",
        validation_state="ready",
        checksum="sha256:" + (asset_id.encode().hex() + "0" * 64)[:64],
    )


class Fetcher:
    def __init__(self) -> None:
        self.fetched: list[str] = []

    async def __call__(
        self, _project: str, asset_id: str, directory: Path
    ) -> tuple[Path, AssetRef]:
        from PIL import Image

        self.fetched.append(asset_id)
        kind = "image" if asset_id.startswith(("asset_card", "asset_post")) else "video"
        path = directory / f"{asset_id}.{'png' if kind == 'image' else 'mp4'}"
        if kind == "image":
            Image.new("RGB", (60, 40), (200, 200, 200)).save(path)
        else:
            path.write_bytes(b"x")
        return path, ref(asset_id, kind)


class Model:
    def __init__(self, answers: list[PhraseAnswer] | None = None, fail: bool = False) -> None:
        self.answers = answers or []
        self.fail = fail
        self.calls: list[dict[str, Any]] = []
        self.model_used: str | None = None

    async def ask(self, sources, sheets, cards, script, phrases, shot_ids, card_ids):  # type: ignore[no-untyped-def]
        self.calls.append(
            {"phrases": phrases, "shot_ids": shot_ids, "card_ids": card_ids, "sources": sources}
        )
        if self.fail:
            raise PlannerUnavailable()
        self.model_used = "cheap/model"
        return self.answers


class Detect:
    def __init__(self) -> None:
        self.calls = 0

    async def __call__(
        self, _video: Path, _ffmpeg: str, _ffprobe: str
    ) -> list[tuple[float, float]]:
        self.calls += 1
        return [(0.0, 3.0), (3.0, 6.0)]


async def frames(_video: Path, spans, _ffmpeg: str, directory: Path) -> list[Path]:  # type: ignore[no-untyped-def]
    out = []
    for index, _ in enumerate(spans):
        path = directory / f"f{index}.jpg"
        from PIL import Image

        Image.new("RGB", (40, 60), (10, 20, 30)).save(path)
        out.append(path)
    return out


MATERIALS = StudioMaterials(
    document_id=DOC,
    provenance_available=True,
    items=[
        StudioMaterial(
            item_id="footage_000",
            role="footage",
            label="@kompas",
            media_kind="video",
            disposition="attached",
            asset_id="asset_vid_long",
            owner_handle="@kompascomreport",
        ),
        StudioMaterial(
            item_id="post_card_000",
            role="post_card",
            label="post",
            media_kind="image",
            disposition="attached",
            asset_id="asset_post",
        ),
    ],
)


def planner(store: Store, model: Model | None, detect: Detect | None = None) -> Planner:
    return Planner(
        store, Fetcher(), model, "ffmpeg", "ffprobe", detect=detect or Detect(), frames=frames
    )


async def make(store: Store, model: Model | None, voices: list[VoicedBeat], detect=None):  # type: ignore[no-untyped-def]
    return await planner(store, model, detect).plan("project_001", DOC, draft(), MATERIALS, voices)


async def test_model_answers_fill_the_plan() -> None:
    store = Store()
    model = Model([PhraseAnswer("P1", ["S3"], "C1", "terlihat")])
    plan = await make(store, model, [voice("main", "Rocky kena semprot warga hari ini")])
    assert plan is not None and store.saved == [plan] and plan.model == "cheap/model"
    first = plan.beats[0].phrases[0]
    assert (first.base, first.overlay, first.soundbite) == (["S3"], "C1", False)
    assert {s.source for s in plan.shots} == {"main", "footage"}
    footage = next(s for s in plan.shots if s.source == "footage")
    assert footage.handle == "@kompascomreport"


async def test_no_shot_comes_from_what_the_main_video_skips() -> None:
    """A source's own title stays off the screen in the later beats too (2026-12-30)."""
    voices = [voice("main", "Rocky kena semprot warga hari ini")]
    for skip, spans in ((4.0, [(4.0, 6.0)]), (2.5, [(3.0, 6.0)]), (0.0, [(0.0, 3.0), (3.0, 6.0)])):
        plan = await planner(Store(), Model()).plan(
            "project_001", DOC, draft(), MATERIALS, voices, main_from=skip
        )
        assert plan is not None
        assert [(s.start_seconds, s.end_seconds) for s in plan.shots if s.source == "main"] == spans
        # The footage is another video: it keeps all of its shots.
        assert sum(s.source == "footage" for s in plan.shots) == 2


async def test_unchanged_words_reuse_the_plan_without_a_call() -> None:  # Review Focus 2
    text = "Rocky kena semprot warga hari ini"
    stored = DraftPlan(
        model="cheap/model",
        beats=[
            BeatPlan(
                beat="main",
                words_key=words_key(words(text)),
                phrases=[
                    PlanPhrase(phrase_id="P1", first_word=0, last_word=5, text=text, base=["S3"])
                ],
            )
        ],
    )
    store, model = Store(plan=stored), Model()
    plan = await make(store, model, [voice("main", text, step=0.3)])  # new timing, same words
    assert model.calls == []
    assert plan is not None and plan.beats[0].phrases[0].base == ["S3"]


async def test_model_unavailable_keeps_soundbites() -> None:
    store, model = Store(), Model(fail=True)
    plan = await make(store, model, [voice("main", "dan disebut penjilat nasional. Lalu apa lagi")])
    assert plan is not None and plan.model is None
    phrases = plan.beats[0].phrases
    assert phrases[0].soundbite and phrases[0].base == ["S1"]
    assert all(not p.base for p in phrases[1:])


async def test_no_model_still_plans_soundbites() -> None:
    plan = await make(
        Store(), None, [voice("main", "dan disebut penjilat nasional. Lalu apa lagi")]
    )
    assert plan is not None and plan.beats[0].phrases[0].base == ["S1"]


async def test_shots_come_from_the_cache_by_checksum() -> None:
    cached = {
        ref("asset_main").checksum: [(0.0, 9.0)],
        ref("asset_vid_long").checksum: [(0.0, 4.0)],
    }
    detect = Detect()
    plan = await make(Store(shots=cached), Model(), [voice("main", "satu dua tiga")], detect)
    assert detect.calls == 0
    assert plan is not None and [(s.start_seconds, s.end_seconds) for s in plan.shots] == [
        (0.0, 9.0),
        (0.0, 4.0),
    ]


async def test_the_post_card_from_materials_is_a_candidate() -> None:
    model = Model()
    plan = await make(Store(), model, [voice("main", "satu dua tiga")])
    assert plan is not None
    assert ("post_card_000", "post_card") in {(c.item_id, c.kind) for c in plan.cards}
    assert "asset_post" in {a.asset_id for a in plan.assets}
    assert {c.card_id for c in plan.cards} == model.calls[0]["card_ids"]


async def test_a_failure_inside_the_planner_gives_no_plan() -> None:
    class Broken(Store):
        async def get_transcript(self, _doc: str) -> list[TranscriptSegment]:
            raise RuntimeError("store down")

    assert await make(Broken(), Model(), [voice("main", "satu dua tiga")]) is None


async def test_a_partial_replan_keeps_the_unchanged_beats_picks() -> None:
    hook_text = "Bung Rocky kena semprot"
    first_store, first_model = Store(), Model([PhraseAnswer("P1", ["S3"], None, "a")])
    first = await make(
        first_store, first_model, [voice("hook", hook_text), voice("main", "satu dua tiga")]
    )
    assert first is not None and first.beats[0].phrases[0].base == ["S3"]
    model = Model([PhraseAnswer("P1", ["S4"], None, "b")])
    plan = await make(
        Store(plan=first), model, [voice("hook", hook_text), voice("main", "empat lima enam")]
    )
    assert plan is not None
    assert [p.text for p in model.calls[0]["phrases"]] == ["empat lima enam"]
    hook, main = plan.beats
    assert hook.phrases[0].base == ["S3"] and main.phrases[0].base == ["S4"]
    assert [(s.shot_id, s.asset_id, s.start_seconds) for s in plan.shots] == [
        (s.shot_id, s.asset_id, s.start_seconds) for s in first.shots
    ]


async def test_a_plan_made_without_a_model_is_planned_again_once_one_answers() -> None:
    text = "Rocky kena semprot warga hari ini"
    stored = DraftPlan(
        model=None,
        beats=[
            BeatPlan(
                beat="main",
                words_key=words_key(words(text)),
                phrases=[PlanPhrase(phrase_id="P1", first_word=0, last_word=5, text=text)],
            )
        ],
    )
    model = Model([PhraseAnswer("P1", ["S3"], None, "a")])
    plan = await make(Store(plan=stored), model, [voice("main", text)])
    assert len(model.calls) == 1
    assert plan is not None and plan.beats[0].phrases[0].base == ["S3"]


async def test_footage_is_f1_when_the_main_video_cannot_be_fetched() -> None:
    class NoMain(Fetcher):
        async def __call__(self, project: str, asset_id: str, directory: Path):  # type: ignore[no-untyped-def]
            if asset_id == "asset_main":
                return None
            return await super().__call__(project, asset_id, directory)

    seen: list[str] = []

    class Sources(Model):
        async def ask(self, sources, *rest):  # type: ignore[no-untyped-def]
            seen.append(sources)
            return await super().ask(sources, *rest)

    store = Store()
    planner = Planner(
        store, NoMain(), Sources(), "ffmpeg", "ffprobe", detect=Detect(), frames=frames
    )
    await planner.plan("project_001", DOC, draft(), MATERIALS, [voice("main", "satu dua tiga")])
    assert "- F1: footage video" in seen[0] and "F0" not in seen[0]


async def test_a_beat_left_out_keeps_its_stored_plan() -> None:
    hook = BeatPlan(
        beat="hook",
        words_key="old",
        phrases=[PlanPhrase(phrase_id="P1", first_word=0, last_word=1, text="a b", base=["S3"])],
    )
    stored = DraftPlan(model="cheap/model", beats=[hook])
    plan = await make(Store(plan=stored), Model(), [voice("main", "satu dua tiga")])
    assert plan is not None and [b.beat for b in plan.beats] == ["hook", "main"]
    assert plan.beats[0].phrases[0].base == ["S3"]


async def test_a_youtube_footage_item_is_credited_with_its_platform() -> None:
    store = Store()
    item = MATERIALS.items[0].model_copy(
        update={"platform": "youtube", "owner_handle": "@curhatbang"}
    )
    materials = MATERIALS.model_copy(update={"items": [item, *MATERIALS.items[1:]]})
    plan = await planner(store, Model([PhraseAnswer("P1", ["S3"], "C1", "terlihat")])).plan(
        "project_001", DOC, draft(), materials, [voice("main", "Rocky kena semprot warga hari ini")]
    )
    assert plan is not None
    footage = next(s for s in plan.shots if s.source == "footage")
    assert footage.handle == "YouTube/curhatbang"


async def test_footage_shots_carry_what_their_source_says() -> None:  # spec 2026-11-15, 9.6
    from adrie_control_plane.domain.studio_imports import SpokenLine

    store = Store()
    said = [SpokenLine(text="dia bawa pedang", start_seconds=290.5, end_seconds=292.5)]
    item = MATERIALS.items[0].model_copy(update={"said": said, "clip_start": 290.0})
    materials = MATERIALS.model_copy(update={"items": [item, *MATERIALS.items[1:]]})
    model = Model([PhraseAnswer("P1", ["S3"], "C1", "terlihat")])
    plan = await planner(store, model).plan(
        "project_001", DOC, draft(), materials, [voice("main", "Saiful bawa pedang ke podcast")]
    )
    assert plan is not None
    footage = sorted(
        (s for s in plan.shots if s.source == "footage"), key=lambda s: s.start_seconds
    )
    assert [s.said for s in footage] == ["dia bawa pedang", ""]
    sources = model.calls[0]["sources"]
    assert "WHAT EACH VIDEO SAYS DURING EACH SHOT:" in sources
    assert f"- {footage[0].shot_id} (F1): dia bawa pedang" in sources.splitlines()


class Faces:
    """FaceReader's contract: the main shows the subject 20 s and Densu 10 s; the footage shows
    Densu in its first shot and someone else in its second."""

    def __init__(self) -> None:
        import numpy as np

        def unit(seed: int):  # type: ignore[no-untyped-def]
            vector = np.random.default_rng(seed).standard_normal(512).astype(np.float32)
            return vector / np.linalg.norm(vector)

        self.saiful, self.densu, self.tretan = unit(1), unit(2), unit(3)

    def faces(self, path: Path, start: float = 0.0, duration: float | None = None):  # type: ignore[no-untyped-def]
        from adrie_control_plane.footage.faces import Face

        if "vid_long" in path.name:
            return [Face(second=1, embedding=self.densu), Face(second=4, embedding=self.tretan)]
        return [Face(second=s, embedding=self.saiful) for s in range(20)] + [
            Face(second=s, embedding=self.densu) for s in range(10)
        ]


async def test_the_planner_is_told_who_is_on_screen_in_each_shot() -> None:  # spec §6
    async def people(_project: str, _document: str) -> list[str]:
        return ["Saeful", "Denny Sumargo"]

    store, model = Store(), Model([PhraseAnswer("P1", ["S3"], None, "terlihat")])
    built = Planner(
        store,
        Fetcher(),
        model,
        "ffmpeg",
        "ffprobe",
        detect=Detect(),
        frames=frames,
        faces=Faces(),
        people=people,
    )
    plan = await built.plan(
        "project_001", DOC, draft(), MATERIALS, [voice("main", "Podcast Densu")]
    )
    assert plan is not None
    footage = sorted(
        (s for s in plan.shots if s.source == "footage"), key=lambda s: s.start_seconds
    )
    lines = model.calls[0]["sources"].splitlines()
    assert "WHO IS ON SCREEN IN EACH SHOT:" in lines
    assert f"- {footage[0].shot_id} (F1): Denny Sumargo" in lines
    assert f"- {footage[1].shot_id} (F1): other people" in lines


async def test_faces_are_read_while_the_pictures_are_taken() -> None:
    """One after the other they took 100 of the planner's 180 seconds on a 13-minute video, and
    the draft got no plan (2026-12-31)."""
    both = threading.Barrier(2, timeout=2)
    first = iter([True])

    class Reader(Faces):
        def faces(self, path: Path, *window: float) -> list[Any]:
            if next(first, False):
                both.wait()
            return super().faces(path, *window)

    async def taking(video: Path, spans: Any, ffmpeg: str, directory: Path) -> list[Path]:
        if "MAIN" in directory.name:
            await asyncio.to_thread(both.wait)
        return await frames(video, spans, ffmpeg, directory)

    async def people(_project: str, _document: str) -> list[str]:
        return ["Saeful"]

    model = Model([PhraseAnswer("P1", ["S3"], None, "terlihat")])
    built = Planner(
        Store(), Fetcher(), model, "ffmpeg", "ffprobe", detect=Detect(), frames=taking,
        faces=Reader(), people=people,
    )  # fmt: skip
    await built.plan("project_001", DOC, draft(), MATERIALS, [voice("main", "Podcast Densu")])
    assert "WHO IS ON SCREEN" in model.calls[0]["sources"]


async def test_no_card_names_no_block() -> None:
    async def people(_project: str, _document: str) -> list[str]:
        return []

    store, model = Store(), Model([PhraseAnswer("P1", ["S3"], None, "terlihat")])
    built = Planner(
        store,
        Fetcher(),
        model,
        "ffmpeg",
        "ffprobe",
        detect=Detect(),
        frames=frames,
        faces=Faces(),
        people=people,
    )
    await built.plan("project_001", DOC, draft(), MATERIALS, [voice("main", "Podcast Densu")])
    assert "WHO IS ON SCREEN" not in model.calls[0]["sources"]


def test_the_prompt_keeps_a_named_person_to_their_own_shots() -> None:
    from adrie_control_plane.assembly.adapters.planner_model import SYSTEM_PROMPT

    assert "WHO IS ON SCREEN" in SYSTEM_PROMPT and "other people" in SYSTEM_PROMPT


# Commentary context footage (spec 2026-11-26, 4.1 and 4.2).


async def _sources(**update: Any) -> str:
    item = MATERIALS.items[0].model_copy(update=update)
    materials = MATERIALS.model_copy(update={"items": [item, *MATERIALS.items[1:]]})
    model = Model()
    await planner(Store(), model).plan(
        "project_001", DOC, draft(), materials, [voice("main", "satu dua tiga")]
    )
    return model.calls[0]["sources"]


async def test_a_footage_source_line_says_what_the_clip_is_about() -> None:
    sources = await _sources(
        caption="  Menang Piala\n Citra!  " + "x" * 300,
        description="A filmmaker  speaking on stage " + "y" * 300,
        query="kritik FFI 2026",
    )
    (line,) = [s for s in sources.splitlines() if s.startswith("- F1:")]
    topic = "Menang Piala Citra! " + "x" * 140  # 160 characters
    shows = "A filmmaker speaking on stage " + "y" * 110  # 140 characters
    assert line == f"- F1: footage video, from @kompascomreport — topic: {topic}; shows: {shows}"


async def test_a_footage_source_without_caption_falls_back_to_its_query() -> None:
    sources = await _sources(query="  kritik   FFI 2026 ")
    assert "- F1: footage video, from @kompascomreport — topic: kritik FFI 2026" in sources
    plain = await _sources()
    assert "- F1: footage video, from @kompascomreport\n" in f"{plain}\n"


SOUNDBITE = "dan disebut penjilat nasional. Lalu apa lagi"  # P1 is spoken in S1


async def _first(answer: PhraseAnswer | None, fail: bool = False) -> Any:
    model = Model([answer] if answer else [], fail=fail)
    plan = await make(Store(), model, [voice("main", SOUNDBITE)])
    assert plan is not None
    return plan.beats[0].phrases[0]


async def test_a_footage_cutaway_may_cover_a_soundbite() -> None:
    first = await _first(PhraseAnswer("P1", ["S3"], "C1", "Fadli Zon di panggung"))
    assert (first.base, first.soundbite) == (["S3", "S1"], False)  # the soundbite falls back
    assert (first.overlay, first.why) == ("C1", "Fadli Zon di panggung")


async def test_a_soundbite_keeps_its_shot_when_the_model_picks_main_or_none() -> None:
    main = await _first(PhraseAnswer("P1", ["S2"], "C1", "lain"))
    assert (main.base, main.soundbite, main.overlay, main.why) == (["S1"], True, "C1", "lain")
    none = await _first(PhraseAnswer("P1", [], None, "tidak ada"))
    assert (none.base, none.soundbite) == (["S1"], True)
    down = await _first(None, fail=True)
    assert (down.base, down.soundbite) == (["S1"], True)


def test_the_prompt_allows_a_context_cutaway_over_a_talking_head() -> None:
    from adrie_control_plane.assembly.adapters.planner_model import SYSTEM_PROMPT

    assert "13. Context cutaway over a talking head." in SYSTEM_PROMPT
    assert "it may still show an outside person named in SOURCES" in SYSTEM_PROMPT


def _slide(item_id: str, label: str) -> StudioMaterial:
    return StudioMaterial(
        item_id=item_id, role="slide", label=label, media_kind="image", disposition="excluded",
        description="A taxi in traffic.", ocr_text="ZZ55470",
    )  # fmt: skip


async def _with_photos(items: list[StudioMaterial], copy: Any) -> tuple[Any, list[dict[str, Any]]]:
    seen: list[dict[str, Any]] = []

    class Photos(Model):
        async def ask(self, sources, sheets, cards, script, phrases, shot_ids, card_ids, **extra):  # type: ignore[no-untyped-def]
            seen.append({"sources": sources, "sheets": [s.source for s in sheets], **extra})
            return await super().ask(sources, sheets, cards, script, phrases, shot_ids, card_ids)

    materials = MATERIALS.model_copy(update={"items": [*MATERIALS.items, *items]})
    made = Planner(
        Store(), Fetcher(), Photos(), "ffmpeg", "ffprobe", detect=Detect(), frames=frames,
        photo=copy,
    )  # fmt: skip
    plan = await made.plan("project_001", DOC, draft(), materials, [voice("main", "satu dua")])
    return plan, seen


async def test_the_posts_own_photos_are_offered_and_title_cards_are_not() -> None:
    copied: list[str] = []

    async def copy(project: str, _document: str, item_id: str, directory: Path) -> Any:
        copied.append(item_id)
        return await Fetcher()(project, "asset_card_photo", directory)

    plan, seen = await _with_photos(
        [_slide("slide_000", "Slide 1"), _slide("slide_001", COVER_TITLE)], copy
    )
    photos = [s for s in plan.shots if s.source == "photo"]
    assert copied == ["slide_000"] and [s.asset_id for s in photos] == ["asset_card_photo"]
    assert "asset_card_photo" in {a.asset_id for a in plan.assets}
    assert seen[0]["photos"] is True and seen[0]["sheets"][-1] == "PHOTOS"
    assert (
        f"{photos[0].shot_id}: shows A taxi in traffic.; text on it: ZZ55470"
        in (seen[0]["sources"])
    )


async def test_the_posters_photos_from_another_post_are_offered() -> None:
    copied: list[str] = []

    async def copy(project: str, _document: str, item_id: str, directory: Path) -> Any:
        copied.append(item_id)
        return await Fetcher()(project, "asset_card_photo", directory)

    photo = _slide("creator_photo_000", "@poster").model_copy(
        update={"role": "creator_photo", "disposition": "attached", "asset_id": "asset_card_photo"}
    )
    photo.owner_handle, photo.description = "poster", None
    photo.caption = "The taxi after the crash."
    plan, seen = await _with_photos([photo], copy)
    assert copied == ["creator_photo_000"]
    shots = [s for s in plan.shots if s.source == "photo"]
    assert [(s.asset_id, s.handle) for s in shots] == [("asset_card_photo", "@poster")]
    assert "shows The taxi after the crash." in seen[0]["sources"]


async def test_a_photo_that_cannot_be_copied_leaves_the_plan_as_it_was() -> None:
    async def copy(_project: str, _document: str, _item: str, _directory: Path) -> Any:
        raise RuntimeError("store down")

    plan, seen = await _with_photos([_slide("slide_000", "Slide 1")], copy)
    assert plan is not None and {s.source for s in plan.shots} <= {"main", "footage"}
    assert "photos" not in seen[0] and "PHOTOS" not in seen[0]["sources"]


async def test_context_never_covers_another_beat_even_on_reuse() -> None:
    voices = [voice(b, "satu dua tiga empat lima enam") for b in ("main", "footage")]
    answers = [PhraseAnswer(p, ["S3", "S4"], None, "") for p in ("P1", "P2")]
    story = await make(Store(), Model(answers), voices)
    assert story and story.beats[0].phrases[0].base == ["S3", "S4"]
    materials = MATERIALS.model_copy(deep=True)
    materials.items[0].footage_role = "context"
    for stored, spoken in ((None, voices), (story, voices), (story, voices[1:])):
        result = await planner(Store(stored), Model(answers)).plan(
            "project_001", DOC, draft(), materials, spoken
        )
        assert result
        assert [b.phrases[0].base for b in result.beats] == [[], ["S3", "S4"]]


async def test_no_context_offered_when_only_main_is_planned() -> None:
    materials = MATERIALS.model_copy(deep=True)
    materials.items[0].footage_role = "context"
    model = Model([PhraseAnswer("P1", ["S3"], None, "")])
    plan = await planner(Store(), model).plan(
        "project_001", DOC, draft(), materials, [voice("main", "satu dua tiga empat lima enam")]
    )
    assert plan and not plan.beats[0].phrases[0].base
    assert model.calls[0]["shot_ids"] == {"S1", "S2"}
    assert "F1" not in model.calls[0]["sources"]


# Spec 2026-12-30: holding a picture.
class Holder:
    def __init__(self, fail: bool = False) -> None:
        self.fail = fail
        self.calls: list[Any] = []

    async def ask(self, parts: Any) -> list[list[bool]]:
        self.calls.append(parts)
        if self.fail:
            raise PlannerUnavailable()
        return [[index == 1 for index, _ in enumerate(phrases)] for _, phrases in parts]


LONG = "Rocky kena semprot warga hari ini, lalu warga itu terus bicara di depan kamera"
PICKED = [PhraseAnswer("P1", ["S1"], None, "a"), PhraseAnswer("P2", ["S2"], None, "b")]


async def _takes(*_: Any) -> list[tuple[float, float]]:
    return [(0.0, 3.0), (3.0, 6.0), (6.0, 7.5), (7.5, 9.5)]


async def _held(store: Store, model: Model, holder: Any, holds: bool = True) -> DraftPlan:
    made = Planner(
        store, Fetcher(), model, "ffmpeg", "ffprobe", detect=_takes, frames=frames, holder=holder
    )
    voices = [voice("main", LONG)]
    plan = await made.plan("project_001", DOC, draft(), MATERIALS, voices)
    assert plan is not None and store.plan == plan
    return await made.hold(DOC, plan) if holds else plan


async def test_a_style_that_holds_marks_the_phrases_and_knows_each_take() -> None:
    holder = Holder()
    store = Store()
    plan = await _held(store, Model(PICKED), holder)
    assert store.plan == plan
    assert plan.beats[0].holds and [p.hold for p in plan.beats[0].phrases][:2] == [False, True]
    assert holder.calls == [[("main", [p.text for p in plan.beats[0].phrases])]]
    mains = [s.take for s in plan.shots if s.source == "main"]
    assert mains == [(0.0, 6.0), (0.0, 6.0), (6.0, 7.5), (7.5, 9.5)]  # equal pieces: one take


async def test_a_style_that_holds_nothing_plans_and_stores_as_before() -> None:
    store, holder = Store(), Holder()
    raw = (await _held(store, Model(PICKED), holder, holds=False)).model_dump_json()
    assert "hold" not in raw and "take" not in raw and holder.calls == [] and len(store.saved) == 1


async def test_a_plan_made_without_holding_keeps_its_pictures_and_asks_only_for_holds() -> None:
    store, model, holder = Store(), Model(PICKED), Holder()
    before = await _held(store, model, holder, holds=False)
    after = await _held(store, model, holder)
    assert after.beats[0].phrases[1].hold and after.beats[0].phrases[1].base == ["S2"]
    assert [p.base for p in after.beats[0].phrases] == [p.base for p in before.beats[0].phrases]
    await _held(store, model, holder)
    assert len(model.calls) == 1 and len(holder.calls) == 1  # and then both are reused


@pytest.mark.parametrize("holder", [None, Holder(fail=True)])
async def test_without_an_answer_the_plan_holds_nothing_and_is_asked_again(holder: Any) -> None:
    store = Store()
    plan = await _held(store, Model(PICKED), holder)
    assert not plan.beats[0].holds and not any(p.hold for p in plan.beats[0].phrases)
    assert plan.beats[0].phrases[0].base == ["S1"]
    assert (await _held(store, Model(PICKED), Holder())).beats[0].holds


async def test_a_new_part_is_asked_about_and_the_answered_ones_stay() -> None:
    """Their pictures were cut from those answers; the new part only gives the model context."""

    class All(Holder):
        async def ask(self, parts: Any) -> list[list[bool]]:
            self.calls.append(parts)
            return [[index > 0 for index, _ in enumerate(phrases)] for _, phrases in parts]

    def made(holder: Any) -> Planner:
        return Planner(
            store, Fetcher(), Model(PICKED), "ffmpeg", "ffprobe",
            detect=_takes, frames=frames, holder=holder,
        )  # fmt: skip

    store, holder = Store(), All()
    first = await _held(store, Model(PICKED), Holder())
    before = first.beats[0]
    assert [p.hold for p in before.phrases].count(True) == 1
    for voices in ([voice("hook", LONG)], [voice("hook", LONG), voice("main", LONG)]):
        store.plan = first
        plan = await made(Holder(fail=True)).plan("project_001", DOC, draft(), MATERIALS, voices)
        assert plan is not None
        failed = await made(Holder(fail=True)).hold(DOC, plan)
        assert [b.holds for b in failed.beats] == [False, True]
        assert all(s.take for s in failed.shots)  # an answered part still knows its takes
        held = await made(holder).hold(DOC, plan)
        assert held.beats[1].phrases == plan.beats[1].phrases
        assert [p.hold for p in held.beats[1].phrases] == [p.hold for p in before.phrases]
        assert all(p.hold for p in held.beats[0].phrases[1:]) and held.beats[0].holds
        assert [name for name, _ in holder.calls[-1]] == ["hook", "main"]


async def test_a_hanging_answer_does_not_cost_the_plan(monkeypatch: pytest.MonkeyPatch) -> None:
    from adrie_control_plane.assembly import planner_service

    class Hanging(Holder):
        async def ask(self, parts: Any) -> list[list[bool]]:
            await asyncio.Event().wait()
            return []

    monkeypatch.setattr(planner_service, "HOLD_TIMEOUT_SECONDS", 0.05)
    async with asyncio.timeout(20):
        plan = await _held(Store(), Model(PICKED), Hanging())
    assert not plan.beats[0].holds and plan.beats[0].phrases[0].base == ["S1"]
