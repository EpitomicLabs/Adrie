"""The narration activities with fakes: no voice before approval, safe failure codes (Task 7)."""

from __future__ import annotations

import asyncio
import json
import logging
import math
import re
from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any, ClassVar

import pytest

from adrie_control_plane.activities.narration import NarrationActivities, NarrationPorts
from adrie_control_plane.application.prompt_proposal_ports import (
    ProviderInvalidOutput,
    ProviderUnavailable,
)
from adrie_control_plane.application.workflow_studio_imports import WorkflowStudioUnavailable
from adrie_control_plane.domain.edit_document_v2 import AssetRef, EditDocumentV2
from adrie_control_plane.domain.editor_assets import EditorAsset
from adrie_control_plane.domain.narration import (
    NarrationPreset,
    NarrationRevoiceInput,
    NarrationScript,
    NarrationScriptInput,
    NarrationStepInput,
    NarrationWriteInput,
    ScriptBeat,
    TranscriptSegment,
)
from adrie_control_plane.domain.studio_imports import StudioMaterial, StudioMaterials
from adrie_control_plane.domain.workspace_assets import WorkspaceAsset
from adrie_control_plane.voice.ports import SynthesizedVoice, VoiceNotConfigured, WordTiming

CASES = json.loads(
    (Path(__file__).parents[3] / "dashboard/src/features/studio/story_beat_cases.json").read_text(
        "utf-8"
    )
)
STEP = NarrationStepInput(project_id="project_001", document_id="edoc_abc123")
SECRET = "sk-elevenlabs-should-never-appear"


class Store:
    def __init__(self) -> None:
        self.status: list[tuple[str, str | None]] = []
        self.transcript: list[TranscriptSegment] = []
        self.script: Any = None
        self.estimate: Any = None
        self.unsupported: Any = None
        self.voices: list[Any] = []
        self.cleared: list[str] = []

    async def set_status(self, _doc: str, status: str, *, failure_code: str | None = None) -> None:
        self.status.append((status, failure_code))

    async def set_transcript(self, _doc: str, segments: list[TranscriptSegment]) -> None:
        self.transcript = segments

    async def get_transcript(self, _doc: str) -> list[TranscriptSegment]:
        return self.transcript

    async def get_preset_of(self, _doc: str) -> NarrationPreset:
        return NarrationPreset()

    async def set_script(
        self,
        _doc: str,
        script: Any,
        estimate: Any,
        unsupported: Any,
        *,
        intro_frames: int | None = None,
    ) -> None:
        self.status.append(("awaiting_approval", None))
        self.script, self.estimate, self.unsupported = script, estimate, unsupported
        self.intro_frames = intro_frames

    async def get_intro_frames(self, _doc: str) -> int | None:
        return getattr(self, "intro_frames", None)

    async def get_script(self, _doc: str) -> Any:
        return self.script

    async def set_voices(self, _doc: str, voices: list[Any]) -> None:
        self.voices = voices

    async def get_voices(self, _doc: str) -> list[Any]:
        return self.voices

    async def clear_stale(self, _doc: str, beat: str) -> None:
        self.cleared.append(beat)


class Documents:
    def __init__(self) -> None:
        self.document = EditDocumentV2.model_validate(deepcopy(CASES["cases"][0]["document"]))
        self.written: list[EditDocumentV2] = []

    async def get_latest(self, _p: str, _d: str) -> EditDocumentV2:
        return self.written[-1] if self.written else self.document

    async def write_derived_revision(self, _p: str, _d: str, base: int, document: Any) -> None:
        assert base == (await self.get_latest(_p, _d)).revision
        self.written.append(document.model_copy(update={"revision": base + 1}))


class Studio:
    async def materials(self, _p: str, _d: str) -> StudioMaterials:
        return StudioMaterials(
            document_id="edoc_abc123",
            provenance_available=True,
            items=[
                StudioMaterial(
                    item_id="main",
                    role="main",
                    label="Main",
                    media_kind="video",
                    disposition="attached",
                    owner_handle="kucing.id",
                    platform="tiktok",
                ),
                StudioMaterial(
                    item_id="comment_card_001",
                    role="comment_card",
                    label="@andi",
                    media_kind="image",
                    disposition="attached",
                ),
            ],
        )

    async def story_context(self, _p: str, _d: str) -> tuple[str, str]:
        return ("Kucing viral", "Kucing mencuri ikan")

    async def story_comments(self, _p: str, _d: str) -> dict[str, str]:
        return {
            "comment_card_001": "lucu sekali",
            "comment_card_009": "kartunya tidak tampil",
            "comment_000": "tanpa kartu",
        }


class Voice:
    def __init__(self) -> None:
        self.requests: list[Any] = []

    async def synthesize(self, request: Any) -> SynthesizedVoice:
        self.requests.append(request)
        words = [
            WordTiming(text=word, start_seconds=i * 0.4, end_seconds=i * 0.4 + 0.3)
            for i, word in enumerate(request.text.split())
        ]
        return SynthesizedVoice(
            audio=b"MP3",
            media_type="audio/mpeg",
            duration_seconds=max(words[-1].end_seconds, 0.5),
            word_timings=words,
        )


GOOD_ANSWER = {
    "beats": [
        {"beat": "hook", "text": "Kucing ini bikin heboh."},
        {"beat": "main", "text": "Ikan diambil dalam sekejap."},
        {"beat": "reactions", "text": "Warganet tertawa, kata Andi."},
    ],
    "sfx_cues": [{"sfx_id": "lib_whoosh", "beat": "reactions", "moment": "comment_appear"}],
}


def library_item(asset_id: str, description: str) -> WorkspaceAsset:
    return WorkspaceAsset(
        asset_id=asset_id,
        workspace_id="ws",
        kind="sfx",
        name=asset_id.removeprefix("lib_"),
        labels={"description": description},
        media_type="audio/mpeg",
        checksum="sha256:" + "a" * 64,
        duration_seconds=1.0,
        has_audio=True,
        created_at=datetime(2026, 11, 13, tzinfo=UTC),
    )


def ports(**overrides: Any) -> tuple[NarrationPorts, dict[str, Any]]:
    seen: dict[str, Any] = {
        "store": Store(),
        "documents": Documents(),
        "voice": Voice(),
        "provider_calls": 0,
        "provider_requests": [],
        "uploads": 0,
    }

    async def main_video(_p: str, _doc: Any, directory: Path) -> Path:
        path = directory / "main.mp4"
        path.write_bytes(b"x")
        return path

    async def transcribe(_path: Path) -> list[TranscriptSegment]:
        return [TranscriptSegment(text="kucing itu lari", start_seconds=0.0, end_seconds=1.0)]

    async def upload_audio(project: str, audio: bytes, _media: str) -> AssetRef:
        seen["uploads"] += 1
        seen.setdefault("uploaded", []).append(audio)
        return AssetRef(
            asset_id=f"asset_voice_{seen['uploads']}",
            project_id=project,
            kind="audio",
            duration_in_frames=60,
            has_audio=True,
            validation_state="ready",
        )

    class Provider:
        async def complete_json(self, **request: Any) -> dict[str, Any]:
            seen["provider_calls"] += 1
            seen["provider_requests"].append(request)
            if overrides.get("answers"):
                answer = overrides["answers"].pop(0)
                if isinstance(answer, Exception):
                    raise answer
                return answer
            return overrides.get("answer") or GOOD_ANSWER

    class Preferences:
        async def get_preference(self, _p: str, _s: str) -> Any:
            return overrides.get(
                "preference", SimpleNamespace(provider_id="openrouter", model_id="m")
            )

    class Library:
        """ws_one holds a whoosh; ws_two holds an item ws_one must never see."""

        items: ClassVar[dict[str, list[WorkspaceAsset]]] = {
            "ws_one": [library_item("lib_whoosh", "swipe")],
            "ws_two": [library_item("lib_theirs", "airhorn")],
        }

        async def list(self, workspace_id: str) -> list[WorkspaceAsset]:
            seen.setdefault("library_lists", []).append(workspace_id)
            return list(self.items.get(workspace_id, []))

        async def add_to_project(self, workspace_id: str, project: str, asset_id: str) -> Any:
            seen.setdefault("library_adds", []).append((workspace_id, project, asset_id))
            return EditorAsset(
                asset_id="asset_sfx",
                project_id=project,
                kind="audio",
                media_type="audio/mpeg",
                duration_in_frames=30,
                has_audio=True,
                validation_state="ready",
                checksum="sha256:" + "a" * 64,
            )

    async def workspace_of(_project: str) -> str | None:
        return overrides.get("workspace", "ws_one")

    def voice() -> Voice:
        if overrides.get("voice_missing"):
            raise VoiceNotConfigured(f"elevenlabs {SECRET}"[:0] + "elevenlabs")
        return seen["voice"]

    async def prices() -> dict[tuple[str, str, str], float]:
        return {}

    built = NarrationPorts(
        store=seen["store"],
        studio=overrides.get("studio") or Studio(),
        documents=seen["documents"],
        main_video=main_video,
        transcribe=transcribe,
        voice=voice,
        upload_audio=upload_audio,
        library=Library(),
        workspace_of=workspace_of,
        prompts=None,
        preferences=Preferences(),
        provider=Provider(),
        prices=prices,
        intro_card=overrides.get("intro_card"),
    )
    return built, seen


def main_clip(document: EditDocumentV2) -> Any:
    main_tracks = {track.track_id for track in document.tracks if track.kind == "main_video"}
    return next(clip for clip in document.clips if clip.track_id in main_tracks)


def narrate_once(built: NarrationPorts, seen: dict[str, Any]) -> EditDocumentV2:
    activities = NarrationActivities(built)
    run(activities.write_script(NarrationScriptInput(**STEP.model_dump())))
    run(activities.voice(STEP))
    run(activities.write_draft(NarrationWriteInput(**STEP.model_dump())))
    return seen["documents"].written[-1]


def test_the_first_narration_starts_the_main_video_after_its_title_card() -> None:
    looked: list[Path] = []

    async def intro_card(video: Path) -> float | None:
        looked.append(video)
        return 0.4375

    built, seen = ports(intro_card=intro_card)
    written = narrate_once(built, seen)

    fps = written.canvas.fps
    # Up, never down: the card's last frame may lie just before the first read without it.
    assert main_clip(written).source_from_frame == math.ceil(0.4375 * fps)
    assert [path.name for path in looked] == ["main.mp4"]


def test_a_title_that_takes_over_a_quarter_of_the_video_is_not_skipped() -> None:
    async def title_end(video: Path) -> float | None:
        return found[0]

    built, seen = ports(intro_card=title_end)
    document = seen["documents"].document
    asset = next(a for a in document.asset_refs if a.asset_id == main_clip(document).asset_id)
    quarter = asset.duration_in_frames / document.canvas.fps / 4
    for seconds, skipped in ((quarter + 0.1, False), (quarter - 0.1, True)):
        found = [seconds]
        built, seen = ports(intro_card=title_end)
        assert (main_clip(narrate_once(built, seen)).source_from_frame > 0) is skipped


def test_the_planner_is_told_what_the_main_video_skips() -> None:
    from adrie_control_plane.domain.planner import DraftPlan

    async def title_end(video: Path) -> float | None:
        return 0.5

    told: list[Any] = []

    class Recording(SlowPlanner):
        async def plan(self, *args, **more):  # type: ignore[no-untyped-def,override]
            told.append(more)
            return DraftPlan()

    built, seen = styled_ports(intro_card=title_end)
    built.planner = Recording()
    written = narrate_once(built, seen)
    # Written again, the plan still leaves the title out.
    seen["documents"].document = written
    narrate_once(built, seen)
    assert told == [{"main_from": 0.5}] * 2


def test_a_title_card_check_that_fails_leaves_the_main_video_where_it_was() -> None:
    async def intro_card(video: Path) -> float | None:
        raise RuntimeError("rapidocr broke")

    built, seen = ports(intro_card=intro_card)
    written = narrate_once(built, seen)

    before = main_clip(seen["documents"].document)
    assert main_clip(written).source_from_frame == before.source_from_frame


@pytest.fixture(autouse=True)
def no_meter_scope(monkeypatch: pytest.MonkeyPatch) -> None:
    from adrie_control_plane import metering

    monkeypatch.setattr(metering, "project_scope", lambda _project: None)


def run(awaitable: Any) -> Any:
    return asyncio.run(awaitable)


def test_transcribing_and_scripting_never_voice_anything() -> None:
    built, seen = ports()
    activities = NarrationActivities(built)

    run(activities.transcribe(STEP))
    result = run(activities.write_script(NarrationScriptInput(**STEP.model_dump())))

    assert result.code is None
    # GOOD_ANSWER is far below the 45 s target, so it is asked for once more (2026-11-17).
    assert seen["voice"].requests == [] and seen["uploads"] == 0 and seen["provider_calls"] == 2
    store = seen["store"]
    assert [beat.beat for beat in store.script.beats] == ["hook", "main", "reactions"]
    assert store.estimate.characters == sum(len(beat.text) for beat in store.script.beats)
    assert store.unsupported == {"reactions": ["Andi"]}
    assert store.status[-1] == ("awaiting_approval", None)
    assert store.transcript[0].text == "kucing itu lari"


def test_no_script_model_fails_before_any_provider_call() -> None:
    built, seen = ports(preference=None)

    result = run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))

    assert result.code == "prompt_not_configured" and seen["provider_calls"] == 0
    assert seen["store"].status[-1] == ("failed", "prompt_not_configured")


def test_a_refused_script_is_asked_again_with_its_reason() -> None:
    # Draft edoc_8b7e15ac (2026-12-31): a rewrite ran one word over, was asked again with the
    # same request and came back one word over, so the operator lost the script.
    too_long = {**GOOD_ANSWER, "beats": [{"beat": "main", "text": "kata " * 400}]}
    built, seen = ports(answers=[too_long, GOOD_ANSWER])

    result = run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))

    assert result.code is None
    first, second = (r["user"] for r in seen["provider_requests"][:2])
    assert second.startswith(first)
    added = second.removeprefix(first)
    limit = re.search(r"too long: 400 words, at most (\d+)", added)
    assert limit and 0 < int(limit[1]) < 400
    assert json.dumps(too_long, ensure_ascii=False) in added


def test_an_unread_answer_is_asked_again_as_it_was() -> None:
    built, seen = ports(answers=[ProviderInvalidOutput(), GOOD_ANSWER])

    run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))

    first, second = (r["user"] for r in seen["provider_requests"][:2])
    assert second == first


def test_an_unusable_answer_fails_as_invalid_provider_output() -> None:
    built, seen = ports(answer={"beats": [{"beat": "outro", "text": "x"}]})

    result = run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))

    assert result.code == "invalid_provider_output" and seen["provider_calls"] == 2
    assert seen["store"].status[-1] == ("failed", "invalid_provider_output")


@pytest.mark.parametrize(
    "refused",
    [{"beats": [{"beat": "outro", "text": "x"}]}, ProviderInvalidOutput("not JSON: 'x'")],
)
def test_a_refused_answer_is_asked_for_once_more(refused: Any) -> None:
    # One request on 2026-11-03 was refused and the same request, sent again, was usable.
    built, seen = ports(answers=[refused, GOOD_ANSWER])

    result = run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))

    assert result.code is None and seen["provider_calls"] == 2
    assert seen["store"].status[-1] == ("awaiting_approval", None)


def test_a_short_script_is_not_made_longer_when_the_operator_asked_for_a_change() -> None:
    built, seen = ports()
    activities = NarrationActivities(built)
    run(activities.write_script(NarrationScriptInput(**STEP.model_dump())))
    first = seen["provider_calls"]

    run(activities.write_script(NarrationScriptInput(**STEP.model_dump(), note="Ganti satu kata")))

    assert first == 2  # the fake script is short, so a first script is asked again
    assert seen["provider_calls"] == first + 1
    assert "Change only what the note asks" in seen["provider_requests"][-1]["user"]


def test_a_provider_outage_is_not_asked_again() -> None:
    built, seen = ports(answers=[ProviderUnavailable()])

    result = run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))

    assert result.code == "provider_unavailable" and seen["provider_calls"] == 1


def test_a_passing_provider_outage_is_asked_once_more(monkeypatch: pytest.MonkeyPatch) -> None:
    # Live edoc_fbd1139e (2026-11-16): one 5xx ended the narration; a second try is usual.
    from adrie_control_plane.activities import narration

    monkeypatch.setattr(narration, "PROVIDER_RETRY_SECONDS", 0.0)
    built, seen = ports(answers=[ProviderUnavailable(status=503, transient=True), GOOD_ANSWER])

    result = run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))

    assert result.code is None and seen["provider_calls"] == 2


def test_a_refused_answer_logs_why(caplog: pytest.LogCaptureFixture) -> None:
    built, _ = ports(answer={"beats": [{"beat": "outro", "text": "x"}]})

    with caplog.at_level("WARNING"):
        run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))

    assert "unknown beat" in caplog.text and "outro" in caplog.text


def test_the_script_request_carries_what_commenters_wrote() -> None:
    built, seen = ports()

    run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))

    user = seen["provider_requests"][0]["user"]
    assert "- lucu sekali" in user and "@andi" not in user


def test_the_script_only_hears_of_comments_shown_in_the_draft() -> None:
    # On stage1 (2026-11-03) the narration quoted comments 4 and 5 while only 3 had cards up.
    built, seen = ports()

    run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))

    user = seen["provider_requests"][0]["user"]
    assert "kartunya tidak tampil" not in user and "tanpa kartu" not in user


def test_a_hidden_card_is_not_a_comment_on_screen() -> None:
    built, seen = ports()
    document = seen["documents"].document
    seen["documents"].document = document.model_copy(
        update={
            "clips": [
                clip.model_copy(update={"hidden": clip.clip_id == "clip_comment_card_001"})
                for clip in document.clips
            ]
        }
    )

    run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))

    assert "lucu sekali" not in seen["provider_requests"][0]["user"]


@pytest.mark.parametrize("hidden", [False, True])
def test_a_planned_draft_written_again_still_carries_its_comments(hidden: bool) -> None:
    """The planner names the cards it places after their beat: 13 of 13 stored drafts lost every
    comment, and a script said nobody had commented (2026-12-30)."""
    built, seen = ports()
    document = built.documents.document
    card = next(c for c in document.clips if c.clip_id == "clip_comment_card_001")
    name = "clip_style_reactions_plan_1"
    payload = document.model_dump(mode="python")
    own = next(ref for ref in payload["asset_refs"] if ref["asset_id"] == card.asset_id)
    payload["asset_refs"].append({**own, "asset_id": "asset_card_b"})
    for clip in payload["clips"]:
        if clip["clip_id"] == card.clip_id:
            clip.update(clip_id=name, asset_id="asset_card_b", hidden=hidden)
    for group in (*payload["tracks"], *payload["scenes"]):
        group["clip_ids"] = [name if i == card.clip_id else i for i in group["clip_ids"]]
    built.documents.document = EditDocumentV2.model_validate(payload)
    materials = run(built.studio.materials("p", "d"))
    listed = [
        item.model_copy(update={"asset_id": "asset_card_b"})
        if item.item_id == "comment_card_001"
        else item
        for item in materials.items
    ]

    async def known(_p: str, _d: str) -> StudioMaterials:
        return materials.model_copy(update={"items": listed})

    built.studio.materials = known

    run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))

    user = seen["provider_requests"][0]["user"]
    assert ("- lucu sekali" in user) is not hidden and "kartunya tidak tampil" not in user


def test_voicing_stitches_neighbours_and_writing_narrates_the_draft() -> None:
    built, seen = ports()
    activities = NarrationActivities(built)
    run(activities.write_script(NarrationScriptInput(**STEP.model_dump())))

    run(activities.voice(STEP))
    run(activities.write_draft(NarrationWriteInput(**STEP.model_dump())))

    requests = seen["voice"].requests
    assert [request.previous_text for request in requests] == [
        None,
        "Kucing ini bikin heboh.",
        "Ikan diambil dalam sekejap.",
    ]
    assert requests[0].next_text == "Ikan diambil dalam sekejap."
    written = seen["documents"].written[-1]
    assert {
        "clip_narration_hook",
        "clip_narration_main",
        "clip_narration_reactions",
        "clip_sfx_0",
    } <= {clip.clip_id for clip in written.clips}
    assert seen["store"].status[-1] == ("completed", None)


def test_a_missing_voice_key_fails_safely_and_leaves_the_draft(
    caplog: pytest.LogCaptureFixture,
) -> None:
    built, seen = ports(voice_missing=True)
    activities = NarrationActivities(built)
    run(activities.write_script(NarrationScriptInput(**STEP.model_dump())))

    with caplog.at_level(logging.DEBUG):
        result = run(activities.voice(STEP))

    assert result.code == "voice_not_configured"
    assert seen["documents"].written == [] and seen["uploads"] == 0
    assert SECRET not in caplog.text


def test_re_voicing_one_beat_voices_only_that_beat_and_clears_it() -> None:
    built, seen = ports()
    activities = NarrationActivities(built)
    run(activities.write_script(NarrationScriptInput(**STEP.model_dump())))
    run(activities.voice(STEP))
    run(activities.write_draft(NarrationWriteInput(**STEP.model_dump())))
    before = len(seen["voice"].requests)

    run(activities.revoice(NarrationRevoiceInput(**STEP.model_dump(), beat="main")))

    assert len(seen["voice"].requests) == before + 1
    assert seen["voice"].requests[-1].text == "Ikan diambil dalam sekejap."
    assert seen["store"].cleared == ["main"]
    assert len(seen["documents"].written) == 1  # the workflow's write step writes the draft


def test_a_missing_voice_key_stops_the_narration_before_any_spend() -> None:
    """The API holds no provider key, so the worker checks it first (Task 9 ruling)."""
    built, seen = ports(voice_missing=True)

    result = run(NarrationActivities(built).transcribe(STEP))

    assert result.code == "voice_not_configured"
    assert seen["store"].status == [("failed", "voice_not_configured")]
    assert seen["store"].transcript == [] and seen["provider_calls"] == 0


def test_a_retried_voice_step_never_voices_a_beat_twice() -> None:
    """ElevenLabs bills per call: a retry after beat 2 failed resumes at beat 2 (review I3)."""
    from adrie_control_plane.voice.ports import VoiceUnavailable

    built, seen = ports()
    activities = NarrationActivities(built)
    run(activities.write_script(NarrationScriptInput(**STEP.model_dump())))
    voice = seen["voice"]
    real = voice.synthesize
    failed = {"once": False}

    async def flaky(request):  # type: ignore[no-untyped-def]
        if len(voice.requests) == 1 and not failed["once"]:
            failed["once"] = True
            raise VoiceUnavailable("elevenlabs_unreachable")
        return await real(request)

    voice.synthesize = flaky
    with pytest.raises(VoiceUnavailable):
        run(activities.voice(STEP))
    run(activities.voice(STEP))

    texts = [request.text for request in voice.requests]
    assert texts == [
        "Kucing ini bikin heboh.",
        "Ikan diambil dalam sekejap.",
        "Warganet tertawa, kata Andi.",
    ]
    assert [ref.beat for ref in seen["store"].voices] == ["hook", "main", "reactions"]


def test_a_re_voice_replaces_one_stored_voice_without_writing_the_draft() -> None:
    built, seen = ports()
    activities = NarrationActivities(built)
    run(activities.write_script(NarrationScriptInput(**STEP.model_dump())))
    run(activities.voice(STEP))
    before = {ref.beat: ref.asset.asset_id for ref in seen["store"].voices}

    run(activities.revoice(NarrationRevoiceInput(**STEP.model_dump(), beat="main")))

    after = {ref.beat: ref.asset.asset_id for ref in seen["store"].voices}
    assert after["hook"] == before["hook"] and after["main"] != before["main"]
    assert seen["documents"].written == [] and seen["store"].cleared == ["main"]


def test_transcription_is_metered_in_seconds(monkeypatch: pytest.MonkeyPatch) -> None:
    from adrie_control_plane import metering

    recorded: list[tuple[str, str, float, str]] = []

    async def record(kind: str, key: str, quantity: float, unit: str) -> None:
        recorded.append((kind, key, quantity, unit))

    monkeypatch.setattr(metering, "record", record)
    built, _ = ports()

    run(NarrationActivities(built).transcribe(STEP))

    assert recorded == [("transcription", "faster_whisper", 1.0, "second")]


def test_beats_voiced_together_are_stitched_by_request_id() -> None:
    built, seen = ports()
    activities = NarrationActivities(built)
    run(activities.write_script(NarrationScriptInput(**STEP.model_dump())))
    counter = {"n": 0}
    real = seen["voice"].synthesize

    async def with_id(request):  # type: ignore[no-untyped-def]
        result = await real(request)
        counter["n"] += 1
        return result.model_copy(update={"request_id": f"req_{counter['n']}"})

    seen["voice"].synthesize = with_id
    run(activities.voice(STEP))

    requests = seen["voice"].requests
    assert [request.previous_request_ids for request in requests] == [
        None,
        ["req_1"],
        ["req_1", "req_2"],
    ]


# Style templates (spec 2026-11-10): a styled draft's script speaks in its style.
def styled_ports(template_id: str = "style_b", **overrides: Any):  # type: ignore[no-untyped-def]
    from adrie_control_plane.domain.edit_document_v2 import AppliedStyle

    built, seen = ports(**overrides)
    documents = seen["documents"]
    documents.document = documents.document.model_copy(
        update={"style": AppliedStyle(template_id=template_id, revision=1)}
    )
    return built, seen


def test_write_script_uses_the_style_prompt() -> None:
    from adrie_control_plane.domain.style_templates import BUILT_IN_STYLES

    built, seen = styled_ports()
    run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))
    system = seen["provider_requests"][0]["system"]
    assert BUILT_IN_STYLES["style_b"].narration.starter in system
    assert "card_line" in system


def test_the_style_overrides_target_length_and_sfx() -> None:
    from adrie_control_plane.domain import style_templates

    a = style_templates.BUILT_IN_STYLES["style_a"]
    longer = a.model_copy(
        update={
            "narration": a.narration.model_copy(
                update={"target_seconds": 60, "max_sfx_cues": 1, "story_arc": False}
            )
        }
    )
    original = dict(style_templates.BUILT_IN_STYLES)
    style_templates.BUILT_IN_STYLES["style_a"] = longer
    try:
        built, seen = styled_ports("style_a")
        run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))
    finally:
        style_templates.BUILT_IN_STYLES.clear()
        style_templates.BUILT_IN_STYLES.update(original)
    user = seen["provider_requests"][0]["user"]
    assert "(60 seconds)" in user and "at most 1" in user


@pytest.mark.parametrize("arc", [False, True])
def test_a_short_script_with_an_arc_is_shown_to_the_writer(
    arc: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    from adrie_control_plane.domain.style_templates import BUILT_IN_STYLES

    b = BUILT_IN_STYLES["style_b"]
    narration = b.narration.model_copy(update={"story_arc": arc})
    monkeypatch.setitem(BUILT_IN_STYLES, "style_b", b.model_copy(update={"narration": narration}))
    built, seen = styled_ports()

    run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))

    first, second = (r["user"] for r in seen["provider_requests"][:2])
    assert ("Story arc: " in first) is arc and second.startswith(first)
    added = second.removeprefix(first)
    assert "Your last script had " in added
    # The writer sees its own script; without an arc the request stays as it was.
    assert (json.dumps(GOOD_ANSWER, ensure_ascii=False) in added) is arc
    assert ("spread over the beats." in added) is not arc
    # Both ask for one length: with an arc, what the facts fill.
    length = re.search(r"Length: about (\d+) words", first)
    assert length and f"about {length[1]}" in added and (length[1] != "135") is arc


def test_an_unstyled_script_keeps_the_project_prompt() -> None:
    built, seen = ports()
    run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))
    assert "card_line" not in seen["provider_requests"][0]["system"]


def test_a_styled_script_keeps_the_title_card_for_its_preview() -> None:
    # Deferred minor (2026-11-10): the cut preview skips the title card the voice will skip.
    async def intro_card(video: Path) -> float | None:
        return 0.4375

    built, seen = styled_ports(intro_card=intro_card)
    run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))
    fps = seen["documents"].document.canvas.fps
    assert seen["store"].intro_frames == math.ceil(0.4375 * fps)


def test_every_voice_is_brought_to_one_level_before_it_is_stored(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Operator, 2026-11-12: the narration was too quiet, and its beats ran 4 dB apart.
    levelled: list[str] = []

    def level(audio: bytes, media_type: str, **_: object) -> bytes:
        levelled.append(media_type)
        return b"LEVEL:" + audio

    monkeypatch.setattr("adrie_control_plane.activities.narration.normalize_loudness", level)
    built, seen = ports()
    activities = NarrationActivities(built)
    run(activities.write_script(NarrationScriptInput(**STEP.model_dump())))
    run(activities.voice(STEP))

    assert len(levelled) == 3
    assert seen["uploaded"] and all(audio.startswith(b"LEVEL:") for audio in seen["uploaded"])


def test_script_writer_lists_only_the_drafts_workspace_sfx() -> None:
    built, seen = ports()
    run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))
    user = seen["provider_requests"][0]["user"]
    assert "lib_whoosh: swipe" in user and "lib_theirs" not in user
    assert seen["library_lists"] == ["ws_one"]


def test_unknown_workspace_gives_no_sfx() -> None:
    built, seen = ports(workspace=None)
    run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))
    assert "No sound effects are available" in seen["provider_requests"][0]["user"]
    assert "library_lists" not in seen


def test_a_placed_cue_is_copied_from_the_workspace_library() -> None:
    built, seen = ports()
    document = narrate_once(built, seen)
    assert seen["library_adds"] == [("ws_one", "project_001", "lib_whoosh")]
    assert any(clip.clip_id == "clip_sfx_0" for clip in document.clips)


def test_only_audio_is_offered_as_an_sfx() -> None:
    built, seen = ports()
    image = library_item("lib_paper", "paper").model_copy(update={"media_type": "image/png"})
    built.library.items = {"ws_one": [library_item("lib_whoosh", "swipe"), image]}
    run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))
    user = seen["provider_requests"][0]["user"]
    assert "lib_whoosh" in user and "lib_paper" not in user


class SlowPlanner:
    def __init__(self, seconds: float = 0.0, plan: Any = None) -> None:
        self.seconds = seconds
        self.plan_value = plan
        self.calls: list[tuple[str, int]] = []

    async def plan(self, project_id, document_id, document, materials, voices, band=None):  # type: ignore[no-untyped-def]
        self.calls.append((document_id, len(voices)))
        await asyncio.sleep(self.seconds)
        return self.plan_value

    async def hold(self, document_id, plan):  # type: ignore[no-untyped-def]
        return plan


def test_a_planned_style_asks_the_planner_once() -> None:
    from adrie_control_plane.domain.planner import DraftPlan

    planner = SlowPlanner(plan=DraftPlan())
    built, seen = styled_ports()
    built.planner = planner
    narrate_once(built, seen)
    assert len(planner.calls) == 1 and planner.calls[0][1] >= 1


def test_only_a_style_that_holds_asks_the_planner_for_it() -> None:  # spec 2026-12-30
    from adrie_control_plane.domain import style_templates
    from adrie_control_plane.domain.planner import DraftPlan

    seen: list[Any] = []

    class Recording(SlowPlanner):
        async def plan(self, *args, **more):  # type: ignore[no-untyped-def,override]
            seen.append(more)
            return plans.pop(0)

        async def hold(self, document_id, plan):  # type: ignore[no-untyped-def]
            seen.append(plan)
            return plan

    plans: list[DraftPlan | None] = [DraftPlan(), DraftPlan(), None]  # a style without holds first
    a = style_templates.BUILT_IN_STYLES["style_a"]
    plain = a.model_copy(update={"cuts": a.cuts.model_copy(update={"hold_seconds": None})})
    original = dict(style_templates.BUILT_IN_STYLES)
    try:
        for style in (plain, a, a):
            style_templates.BUILT_IN_STYLES["style_a"] = style
            built, stored = styled_ports("style_a")
            built.planner = Recording()
            narrate_once(built, stored)
    finally:
        style_templates.BUILT_IN_STYLES.clear()
        style_templates.BUILT_IN_STYLES.update(original)
    assert seen == [{}, {}, DraftPlan(), {}]  # no plan, nothing to ask


def test_an_unplanned_style_never_asks_the_planner() -> None:
    # Every built-in style plans since spec 2026-11-17; a style may still turn it off.
    from adrie_control_plane.domain import style_templates

    a = style_templates.BUILT_IN_STYLES["style_a"]
    unplanned = a.model_copy(update={"cuts": a.cuts.model_copy(update={"planned": False})})
    original = dict(style_templates.BUILT_IN_STYLES)
    style_templates.BUILT_IN_STYLES["style_a"] = unplanned
    try:
        planner = SlowPlanner()
        built, seen = styled_ports("style_a")
        built.planner = planner
        narrate_once(built, seen)
    finally:
        style_templates.BUILT_IN_STYLES.clear()
        style_templates.BUILT_IN_STYLES.update(original)
    assert planner.calls == []


def test_write_draft_survives_a_planner_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    from adrie_control_plane.activities import narration

    monkeypatch.setattr(narration, "PLANNER_DEADLINE_SECONDS", 0.05)
    built, seen = styled_ports()
    built.planner = SlowPlanner(seconds=5.0)
    written = narrate_once(built, seen)
    assert written.style is not None and written.style.template_id == "style_b"


def test_a_late_hold_does_not_cost_a_plan_made_in_time(monkeypatch: pytest.MonkeyPatch) -> None:
    """The planner's deadline covers the pictures only; the hold question has its own."""
    from adrie_control_plane.activities import narration
    from adrie_control_plane.domain.planner import DraftPlan

    monkeypatch.setattr(narration, "PLANNER_DEADLINE_SECONDS", 0.05)
    used: list[Any] = []
    cut = narration.narrate_document
    monkeypatch.setattr(
        narration, "narrate_document", lambda *a, **k: used.append(k["plan"]) or cut(*a, **k)
    )

    class Slow(SlowPlanner):
        async def hold(self, document_id, plan):  # type: ignore[no-untyped-def]
            await asyncio.sleep(0.2)
            return plan

    built, seen = styled_ports("style_a")
    built.planner = Slow(plan=DraftPlan())
    narrate_once(built, seen)
    assert used == [DraftPlan()]


def test_a_hand_edited_beat_is_not_planned(monkeypatch: pytest.MonkeyPatch) -> None:
    from adrie_control_plane.activities import narration
    from adrie_control_plane.domain.planner import DraftPlan

    seen: list[list[str]] = []

    class Recording(SlowPlanner):
        async def plan(self, project_id, document_id, document, materials, voices, band=None):  # type: ignore[no-untyped-def]
            seen.append([v.beat for v in voices])
            return DraftPlan()

    built, written = styled_ports()
    run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))
    run(NarrationActivities(built).voice(STEP))
    voiced = [v.beat for v in run(written["store"].get_voices(STEP.document_id))]
    monkeypatch.setattr(narration, "edited_beats", lambda *_args: [voiced[0]])
    built.planner = Recording()
    run(NarrationActivities(built).write_draft(NarrationWriteInput(**STEP.model_dump())))
    assert seen == [voiced[1:]]


def test_the_planner_fetches_a_real_asset_record(tmp_path: Path) -> None:
    # Stage1, 2026-11-13: the wiring called record.to_asset_ref(); the record holds the asset.
    from adrie_control_plane.activities.narration import fetch_planner_asset
    from adrie_control_plane.domain.editor_assets import EditorAsset, EditorAssetRecord

    record = EditorAssetRecord(
        asset=EditorAsset(
            asset_id="asset_footage",
            project_id="project_001",
            kind="video",
            media_type="video/mp4",
            duration_in_frames=300,
            width=1280,
            height=720,
            has_audio=True,
            validation_state="ready",
            checksum="sha256:" + "b" * 64,
        ),
        artifact_location="uploads/project_001/asset_footage.mp4",
        provenance="operator_upload",
    )

    class Repository:
        async def get_ready_record(self, *, project_id: str, asset_id: str):  # type: ignore[no-untyped-def]
            return record if asset_id == "asset_footage" else None

    class Media:
        def fetch(self, location: str, target: Path) -> None:
            target.write_bytes(location.encode())

    fetched = run(
        fetch_planner_asset(Repository(), Media(), "project_001", "asset_footage", tmp_path)
    )
    assert fetched is not None
    path, ref = fetched
    assert path.read_bytes() == b"uploads/project_001/asset_footage.mp4"
    assert (ref.asset_id, ref.kind, ref.checksum) == (
        "asset_footage",
        "video",
        record.asset.checksum,
    )
    missing = fetch_planner_asset(Repository(), Media(), "project_001", "asset_x", tmp_path)
    assert run(missing) is None


def _long_answer(words: int) -> dict[str, Any]:
    text = " ".join(["kata"] * (words // 3))
    return {
        "beats": [
            {"beat": "hook", "text": f"Kucing ini bikin heboh {text}."},
            {"beat": "main", "text": f"Ikan diambil dalam sekejap {text}."},
            {"beat": "reactions", "text": f"Warganet tertawa, kata Andi {text}."},
        ],
        "sfx_cues": [],
    }


def test_a_script_far_below_its_length_is_asked_for_once_more() -> None:
    # Draft edoc_3ee4719b (2026-11-17): a 45 s target came back as 52 words (about 21 s).
    long_enough = _long_answer(120)
    built, seen = ports(answers=[GOOD_ANSWER, long_enough])
    result = run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))
    assert result.code is None and seen["provider_calls"] == 2
    assert "words" in seen["provider_requests"][1]["user"]  # the retry says how long to write
    script = seen["store"].script
    assert sum(len(beat.text.split()) for beat in script.beats) >= 108


def test_a_short_script_asked_twice_is_still_used() -> None:
    built, seen = ports(answers=[GOOD_ANSWER, GOOD_ANSWER])
    result = run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))
    assert result.code is None and seen["provider_calls"] == 2  # never a failed narration
    assert seen["store"].status[-1] == ("awaiting_approval", None)


# Stressed delivery (spec 2026-11-24): each style's tags and stability reach the script and voice.
def test_write_script_passes_style_delivery_and_counts_spoken_words_for_min_length() -> None:
    built, seen = styled_ports("style_a")
    run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))
    assert "[amused]" in seen["provider_requests"][0]["system"]

    built, seen = styled_ports("style_b")
    run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))
    system = seen["provider_requests"][0]["system"]
    assert "[seriously]" in system and "[amused]" not in system

    # 102 spoken words and 9 tags: 111 tokens would pass the 108-word floor (135 x 0.8), but
    # only spoken words count, so the script is asked for once more.
    words = " ".join(["kata"] * 34)
    tagged = {
        "beats": [
            {"beat": beat, "text": f"[curious] {words} [curious] [curious]"}
            for beat in ("hook", "main", "reactions")
        ],
        "sfx_cues": [],
    }
    built, seen = ports(answers=[tagged, tagged])
    run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))
    assert seen["provider_calls"] == 2


def _stabilities(built: NarrationPorts, seen: dict[str, Any]) -> list[float | None]:
    activities = NarrationActivities(built)
    run(activities.write_script(NarrationScriptInput(**STEP.model_dump())))
    run(activities.voice(STEP))
    run(activities.revoice(NarrationRevoiceInput(**STEP.model_dump(), beat="main")))
    return [request.stability for request in seen["voice"].requests]


def test_voice_and_revoice_pass_style_stability() -> None:
    assert set(_stabilities(*styled_ports("style_a"))) == {0.45}
    assert set(_stabilities(*styled_ports("style_b"))) == {0.50}
    assert set(_stabilities(*ports())) == {0.48}


def test_an_unreadable_draft_voices_with_the_default_stability_and_warns(
    caplog: pytest.LogCaptureFixture,
) -> None:
    built, seen = styled_ports("style_a")
    activities = NarrationActivities(built)
    run(activities.write_script(NarrationScriptInput(**STEP.model_dump())))

    async def down(_p: str, _d: str) -> Any:
        raise RuntimeError("database down")

    seen["documents"].get_latest = down
    with caplog.at_level("WARNING"):
        run(activities.voice(STEP))
    assert {request.stability for request in seen["voice"].requests} == {0.48}
    assert any("default delivery" in record.message for record in caplog.records)


@pytest.mark.parametrize("styled", [False, True])
def test_disputed_numbers_even_if_unspoken(monkeypatch: pytest.MonkeyPatch, styled: bool) -> None:
    from adrie_control_plane.application.narration_script import ScriptFacts, SlideFact

    facts = ScriptFacts(
        description="ZZ5570 ZZ2200 ZZ3300 ZZ4400",
        slides=[SlideFact(label="1", ocr_text="ZZ55470 ZZ2201 ZZ3301 ZZ4401")],
    )
    monkeypatch.setattr(
        "adrie_control_plane.activities.narration.facts_from_materials", lambda *a, **kw: facts
    )
    built, seen = styled_ports("style_a") if styled else ports()
    run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))
    script = seen["store"].script
    assert script.disputed == ["ZZ5570 / ZZ55470", "ZZ2200 / ZZ2201", "ZZ3300 / ZZ3301"]
    assert "ZZ5570" not in script.beats[0].text


def test_old_style_revision_checks_both_openings_and_estimates_final_text() -> None:
    answer = _long_answer(150) | {"opening": "x" * 80}
    built, seen = styled_ports(
        answers=[
            answer,
            {"opening": "Ikan diduga hilang", "accent": "hilang"},
            {"opening": "Mana ikan?"},
            {"opening": "Ikan ke mana?"},
        ]
    )
    result = run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))
    script = seen["store"].script
    assert result.code is None and seen["provider_calls"] == 4
    assert [c.text for c in script.opening_choices if c.checked] == [
        "Ikan diduga hilang",
        "Ikan ke mana?",
    ]
    assert (
        script.accusation
        and script.accent == "hilang"
        and script.beats[0].text.startswith("Ikan diduga hilang. ")
    )
    assert seen["store"].estimate.characters == sum(len(b.text) for b in script.beats)


class ShakyStudio(Studio):
    """The database is out of connections for the first `failing` reads of the story."""

    def __init__(self, failing: int) -> None:
        self.failing = failing

    async def story_context(self, _p: str, _d: str) -> tuple[str, str]:
        self.failing -= 1
        if self.failing >= 0:
            raise WorkflowStudioUnavailable()
        return await super().story_context(_p, _d)


@pytest.mark.parametrize(("failing", "written"), [(1, True), (99, False)])
def test_no_script_is_written_without_the_facts_of_a_story_that_cannot_be_read(
    monkeypatch: pytest.MonkeyPatch, failing: int, written: bool
) -> None:
    monkeypatch.setattr("adrie_control_plane.activities.narration.FACTS_RETRY_SECONDS", 0.0)
    built, seen = ports(studio=ShakyStudio(failing))
    result = run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))

    if written:
        assert result.code is None
        assert "Kucing mencuri ikan" in seen["provider_requests"][0]["user"]
    else:
        assert result.code == "story_unavailable"
        assert seen["provider_calls"] == 0


def test_materials_that_lost_their_run_are_read_again(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("adrie_control_plane.activities.narration.FACTS_RETRY_SECONDS", 0.0)

    class Half(Studio):
        reads = 0

        async def materials(self, _p: str, _d: str) -> StudioMaterials:
            self.reads += 1
            found = await super().materials(_p, _d)
            return found.model_copy(update={"provenance_available": self.reads > 1})

    studio = Half()
    built, _ = ports(studio=studio)
    result = run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))

    assert result.code is None and studio.reads == 2


def test_short_retry_keeps_selected_draft_if_checks_fail() -> None:
    built, seen = styled_ports(
        answers=[
            _long_answer(45) | {"opening": "Terpelaku datang"},
            _long_answer(30) | {"opening": "Wrong"},
            RuntimeError(),
            RuntimeError(),
        ]
    )
    run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))
    script = seen["store"].script
    assert (
        script.opening == "Terpelaku datang"
        and not script.accusation
        and not script.opening_choices[0].checked
    )


@pytest.mark.asyncio
async def test_late_check_cannot_lose_a_finished_alternative(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import asyncio

    from adrie_control_plane.activities import narration

    monkeypatch.setattr(narration, "OPENING_TIMEOUT", 0.05, raising=False)
    built, seen = styled_ports()
    cancelled = asyncio.Event()

    async def respond(**kwargs: Any) -> dict[str, Any]:
        if kwargs["user"].startswith("Sentence: Draft"):
            try:
                await asyncio.Event().wait()
            finally:
                await asyncio.sleep(0)
                cancelled.set()
        if "Beats to write" in kwargs["user"]:
            return _long_answer(150) | {"opening": "Draft"}
        return {"opening": "Other"}

    monkeypatch.setattr(built.provider, "complete_json", respond)
    await asyncio.wait_for(
        NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())), 2
    )
    script = seen["store"].script
    assert cancelled.is_set() and [c.text for c in script.opening_choices] == ["Draft", "Other"]


def test_correcting_a_missing_opening_replaces_the_original_claim() -> None:
    answer = _long_answer(150)
    answer["beats"][0]["text"] = "[amused] Ikan pasti hilang. Ada kabar baru."
    built, seen = styled_ports(answers=[answer, {"opening": "Ikan diduga hilang"}, RuntimeError()])
    run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))
    script = seen["store"].script
    assert script.beats[0].text == "Ikan diduga hilang. Ada kabar baru."
    assert script.opening_choices[0].checked and script.accusation


def test_a_corrected_opening_is_not_followed_by_the_claim_it_replaced() -> None:
    answer = _long_answer(150) | {"opening": "Ikan pasti hilang"}
    answer["beats"][0]["text"] = "Ikan pasti hilang. Ada kabar baru."
    built, seen = styled_ports(answers=[answer, {"opening": "Ikan diduga hilang"}, RuntimeError()])
    run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))
    assert seen["store"].script.beats[0].text == "Ikan diduga hilang. Ada kabar baru."


def test_a_checked_alternative_stands_in_for_an_opening_nobody_can_use() -> None:
    answer = _long_answer(150) | {"opening": "x" * 80}
    answer["beats"][0]["text"] = "y" * 80 + ". Ada kabar baru."
    built, seen = styled_ports()

    async def respond(**kwargs: Any) -> dict[str, Any]:
        if "Beats to write" in kwargs["user"]:
            return answer
        if kwargs["user"].startswith("Sentence: xxx"):
            raise RuntimeError
        return {"opening": "Ikan hilang di pasar", "accent": "hilang"}

    built.provider.complete_json = respond
    run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))
    script = seen["store"].script
    assert script.opening == "Ikan hilang di pasar"
    assert [c.checked for c in script.opening_choices] == [True]


def test_the_beats_own_first_sentence_replaces_an_opening_too_long_to_show() -> None:
    answer = _long_answer(150) | {"opening": "x" * 80}
    answer["beats"][0]["text"] = "Ikan hilang di pasar. Ada kabar baru."
    built, seen = styled_ports(answers=[answer, RuntimeError(), RuntimeError()])
    run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))
    script = seen["store"].script
    assert script.opening == "Ikan hilang di pasar" and not script.opening_choices[0].checked
    assert script.beats[0].text == "Ikan hilang di pasar. Ada kabar baru."


def test_an_opening_that_tells_an_accused_act_as_certain_is_checked_again() -> None:
    answer = _long_answer(150) | {"opening": "Terduga pelaku curi ikan"}
    built, seen = styled_ports()
    asked: list[str] = []

    async def respond(**kwargs: Any) -> dict[str, Any]:
        user = kwargs["user"]
        if "Beats to write" in user:
            return answer
        if "Write one other opening" in user:
            raise RuntimeError
        asked.append(user)
        again = "Check again:" in user
        return {"opening": "Terduga pelaku diduga curi ikan" if again else answer["opening"]}

    built.provider.complete_json = respond
    run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))
    script = seen["store"].script
    assert len(asked) == 2 and script.opening == "Terduga pelaku diduga curi ikan"
    assert script.opening_choices[0].checked


def test_a_failed_second_look_keeps_the_first_check() -> None:
    answer = _long_answer(150) | {"opening": "Terduga pelaku ditangkap polisi"}
    built, seen = styled_ports()

    async def respond(**kwargs: Any) -> dict[str, Any]:
        user = kwargs["user"]
        if "Beats to write" in user:
            return answer
        if "Write one other opening" in user or "Check again:" in user:
            raise RuntimeError
        return {"opening": answer["opening"]}

    built.provider.complete_json = respond
    run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))
    script = seen["store"].script
    assert script.opening == "Terduga pelaku ditangkap polisi"
    assert script.opening_choices[0].checked


def test_an_alternative_that_repeats_the_opening_is_not_offered() -> None:
    answer = _long_answer(150) | {"opening": "Ikan hilang di pasar kota"}
    built, seen = styled_ports()

    async def respond(**kwargs: Any) -> dict[str, Any]:
        user = kwargs["user"]
        if "Beats to write" in user:
            return answer
        other = "Write one other opening" in user or user.startswith("Sentence: Ikan di")
        return {"opening": "Ikan di pasar kota hilang" if other else answer["opening"]}

    built.provider.complete_json = respond
    run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))
    assert [c.text for c in seen["store"].script.opening_choices] == ["Ikan hilang di pasar kota"]


def test_a_second_look_that_runs_out_of_time_keeps_the_first_check(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    answer = _long_answer(150) | {"opening": "Terduga pelaku ditangkap polisi"}
    built, seen = styled_ports()
    monkeypatch.setattr("adrie_control_plane.activities.narration.OPENING_TIMEOUT", 0.2)

    async def respond(**kwargs: Any) -> dict[str, Any]:
        user = kwargs["user"]
        if "Beats to write" in user:
            return answer
        if "Write one other opening" in user:
            raise RuntimeError
        if "Check again:" in user:
            await asyncio.sleep(30)
        return {"opening": answer["opening"]}

    built.provider.complete_json = respond
    run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))
    assert seen["store"].script.opening_choices[0].checked


@pytest.mark.parametrize(
    ("written", "checked", "shown"),
    [
        ("Ikan di pasar itu dilarang?", "Ikan di pasar dilarang?", "Ikan di pasar itu dilarang?"),
        ("Ikan kok nggak dijual?", "Ikan tidak dijual?", "Ikan kok nggak dijual?"),
        ("Ikan pasti hilang", "Ikan diduga hilang", "Ikan diduga hilang"),
        ("Ikan nggak hilang", "Ikan hilang", "Ikan hilang"),
        ("Ikan itu hilang?", "Ikan hilang", "Ikan hilang"),
    ],
)
def test_a_check_that_only_takes_the_tone_out_changes_nothing(
    written: str, checked: str, shown: str
) -> None:
    answer = _long_answer(150) | {"opening": written}
    built, seen = styled_ports(answers=[answer, {"opening": checked}, RuntimeError()])
    run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))
    script = seen["store"].script
    assert script.opening == shown and script.opening_choices[0].checked


@pytest.mark.parametrize(
    ("size", "panel", "cut"), [((430, 932), 430, True), ((600, 600), None, False)]
)
async def test_a_phone_gallery_screen_reaches_the_planner_as_its_photo(
    tmp_path: Path, size: tuple[int, int], panel: int | None, cut: bool
) -> None:
    import numpy as np
    from PIL import Image

    from adrie_control_plane.activities.narration import planner_photo

    noise = np.random.default_rng(1).integers(1, 255, (size[1], size[0], 3), dtype="uint8")
    if panel is not None:
        noise[panel:] = 0
    Image.fromarray(noise).save(tmp_path / "photo.png")
    stored: list[bytes] = []

    class Studio:
        async def material_asset(self, *_: str) -> Any:
            return SimpleNamespace(asset_id="asset_photo")

    async def fetch(*_: Any) -> tuple[Path, str]:
        return tmp_path / "photo.png", "whole"

    async def upload(_project: str, data: bytes, media_type: str) -> str:
        assert media_type == "image/png"
        stored.append(data)
        return "cut"

    found = await planner_photo(Studio(), fetch, upload, "p", "d", "slide_000", tmp_path)
    assert found is not None and found[1] == ("cut" if cut else "whole")
    assert len(stored) == cut
    if cut:
        assert Image.open(found[0]).size == (430, 430)


def _again_ports(monkeypatch: pytest.MonkeyPatch, **answers: Any):  # type: ignore[no-untyped-def]
    """A styled draft whose footage holds one earlier incident; each call answers by its kind."""
    from adrie_control_plane.application.narration_script import EarlierIncident, ScriptFacts

    facts = ScriptFacts(
        title=answers.pop("title", "Taksi hijau pukul warga di Margonda"),
        incidents=["Separate incident (Harbor): Taksi hijau diduga tabrak pagar"],
        earlier=[
            EarlierIncident(
                place="Harbor", caption=answers.pop("caption", "Taksi hijau diduga tabrak pagar")
            )
        ],
    )
    monkeypatch.setattr(
        "adrie_control_plane.activities.narration.facts_from_materials", lambda *a, **kw: facts
    )
    said = {
        "side": {"side": "accused", "words": "diduga tabrak pagar", "names": ["Biru"]},
        "again": {"opening": AGAIN, "accent": "lagi"},
        "check": {"opening": AGAIN},
        "opening": "Sopir taksi diduga pukul warga",
        "nickname": "taksi hijau",
    } | answers
    built, seen = styled_ports()
    seen["asked"] = []

    async def respond(**kwargs: Any) -> dict[str, Any]:
        user = kwargs["user"]
        if "Beats to write" in user:
            return _long_answer(150) | {"opening": said["opening"]}
        if "Write one other opening" in user:
            raise RuntimeError
        if "Captions:" in user:
            seen["asked"].append("nickname")
            if isinstance(said["nickname"], Exception):
                raise said["nickname"]
            return {"nickname": said["nickname"]}
        if "People call this side" in user:
            seen["nickname"] = True
        kind = (
            "side"
            if "Earlier caption:" in user
            else "again"
            if "Write the opening that says it happened again" in user
            else "check"
            if user.startswith((f"Sentence: {AGAIN}", f"Sentence: {PLAIN_AGAIN}"))
            else "plain"
        )
        seen["asked"].append(kind)
        if kind == "plain":
            return said.get("plain") or {"opening": said["opening"]}
        if isinstance(said[kind], Exception):
            raise said[kind]
        return said[kind]

    built.provider.complete_json = respond
    return built, seen


AGAIN = "Taksi hijau diduga berulah lagi, kali ini di Margonda"
PLAIN_AGAIN = "Taksi diduga berulah lagi, kali ini di Margonda"


def test_an_earlier_incident_of_the_same_side_offers_the_again_opening_last(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    built, seen = _again_ports(monkeypatch)
    run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))
    script = seen["store"].script
    assert script.opening == "Sopir taksi diduga pukul warga"  # never the preset one
    assert [c.text for c in script.opening_choices] == [script.opening, AGAIN]
    offered = script.opening_choices[-1]
    assert offered.checked and offered.accent == "lagi"
    assert offered.basis[0] == "Kejadian sebelumnya (Harbor): diduga tabrak pagar"
    assert sorted(seen["asked"]) == ["again", "check", "plain", "side"]


@pytest.mark.parametrize(
    "answers",
    [
        {"side": {"side": "other", "words": "diduga tabrak pagar"}},
        {"side": {"side": "unclear", "words": ""}},
        {"side": RuntimeError()},
        {"side": {"side": "accused", "words": "diduga tabrak pagar", "names": ["Taksi hijau"]}},
        {"again": {"opening": "Taksi hijau berulah lagi di Margonda"}},
        {"again": RuntimeError()},
        {"check": {"opening": "Taksi hijau diduga berulah di Margonda"}},
        {"check": {"opening": "Taksi hijau berulah lagi di Margonda"}},
        {"check": RuntimeError()},
    ],
)
def test_the_again_opening_is_absent_when_any_condition_fails(
    monkeypatch: pytest.MonkeyPatch, answers: dict[str, Any]
) -> None:
    built, seen = _again_ports(monkeypatch, **answers)
    result = run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))
    script = seen["store"].script
    assert result.code is None
    assert [c.text for c in script.opening_choices] == ["Sopir taksi diduga pukul warga"]


def test_the_again_opening_is_not_offered_twice(monkeypatch: pytest.MonkeyPatch) -> None:
    # The post says so itself, and the usual opening came out the same.
    built, seen = _again_ports(monkeypatch, title="Taksi hijau berulah lagi", opening=AGAIN)
    run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))
    assert [c.text for c in seen["store"].script.opening_choices] == [AGAIN]


@pytest.mark.parametrize(
    "line",
    ["Taksi hijau berulah lagi di Margonda", "Kejadian lain, sopir taksi diduga pukul warga"],
)
def test_an_ordinary_opening_may_not_say_again_without_the_posts_word(
    monkeypatch: pytest.MonkeyPatch, line: str
) -> None:
    built, seen = _again_ports(monkeypatch, opening=line, side={"side": "unclear", "words": ""})
    run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))
    script = seen["store"].script
    assert seen["asked"].count("plain") == 2  # asked once more, then dropped
    assert script.opening != line
    assert line not in [c.text for c in script.opening_choices]


def test_an_earlier_clip_that_says_hit_by_our_side_offers_the_again_opening(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    words = "ditabrak dari belakang oleh armada taksi hijau"
    built, seen = _again_ports(
        monkeypatch,
        caption=f"Mobil rusak usai {words}",
        side={"side": "accused", "words": words, "names": []},
    )
    run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))
    assert seen["store"].script.opening_choices[-1].text == AGAIN


def test_a_dropped_opening_leaves_the_voice_too(monkeypatch: pytest.MonkeyPatch) -> None:
    line = "Taksi hijau berulah lagi di Margonda"
    built, seen = _again_ports(monkeypatch, opening=line, side=RuntimeError())
    respond = built.provider.complete_json

    async def spoken(**kwargs: Any) -> dict[str, Any]:
        answer = await respond(**kwargs)
        if "Beats to write" in kwargs["user"]:
            answer["beats"][0]["text"] = f"{line}. Sopir diduga pukul warga. Ini ceritanya."
            answer["sfx_cues"] = []
        return answer

    built.provider.complete_json = spoken
    run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))
    script = seen["store"].script
    # The beat's next sentence opens instead, unchecked and said so.
    assert script.beats[0].text == "Sopir diduga pukul warga. Ini ceritanya."
    assert script.opening == "Sopir diduga pukul warga"
    assert [c.checked for c in script.opening_choices] == [False]


def test_a_dropped_opening_that_is_the_whole_beat_gives_way_to_the_other_one(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    line = "Taksi hijau berulah lagi di Margonda"
    other = "Polisi menyelidiki pukulan di Margonda"
    built, seen = _again_ports(monkeypatch, opening=line, side=RuntimeError())
    respond = built.provider.complete_json

    async def spoken(**kwargs: Any) -> dict[str, Any]:
        user = kwargs["user"]
        if "Write one other opening" in user or user.startswith(f"Sentence: {other}"):
            return {"opening": other}
        answer = await respond(**kwargs)
        if "Beats to write" in user:
            answer["beats"][0]["text"] = f"{line}."
        return answer

    built.provider.complete_json = spoken
    run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))
    script = seen["store"].script
    assert (script.opening, script.beats[0].text) == (other, f"{other}.")


@pytest.mark.parametrize(
    ("nickname", "failing", "used"),
    [("taksi hijau", False, True), (RuntimeError(), False, False), ("taksi hijau", True, False)],
)
def test_the_again_opening_names_the_side_as_the_runs_captions_do(
    monkeypatch: pytest.MonkeyPatch, nickname: Any, failing: bool, used: bool
) -> None:
    built, seen = _again_ports(monkeypatch, title="Sopir Biru pukul warga", nickname=nickname)

    async def captions(project_id: str, document_id: str) -> list[tuple[str, str]]:
        if failing:
            raise RuntimeError
        return [("a", "Taksi hijau Biru di pasar"), ("b", "Taksi hijau ngebut")]

    built.captions = captions
    run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))
    assert seen.get("nickname", False) is used
    # A nickname that cannot be found costs the name only, never the opening.
    assert [c.text for c in seen["store"].script.opening_choices][-1] == AGAIN


def test_the_runs_captions_come_from_the_drafts_own_source_run(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from adrie_control_plane.activities.narration import _run_captions
    from adrie_control_plane.infrastructure import footage_store, studio_import_repository

    source = ["wf_1", None]
    rows = [
        SimpleNamespace(owner_handle="Ani", caption="Halo"),
        SimpleNamespace(owner_handle="b", caption=""),
    ]

    class Imports:
        def __init__(self, database: str) -> None: ...

        async def get_inventory(self, *, project_id: str, document_id: str) -> Any:
            return SimpleNamespace(source_workflow_id=source.pop(0))

    monkeypatch.setattr(studio_import_repository, "PostgresStudioImportRepository", Imports)
    monkeypatch.setattr(
        footage_store.FootageStore,
        "connect",
        lambda url: SimpleNamespace(candidates=lambda workflow: rows if workflow == "wf_1" else 1),
    )
    captions = _run_captions("postgresql://x")
    assert run(captions("p", "d")) == [("ani", "Halo")]
    assert run(captions("p", "d")) == []  # a draft made in Studio has no run


def test_the_fact_check_cannot_cut_a_nickname_the_captions_prove(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Paid test, 2026-12-29: asked about "taksi hijau", the check cut it from 9 of 12."""
    built, seen = _again_ports(
        monkeypatch, title="Sopir Biru pukul warga", check={"opening": PLAIN_AGAIN}
    )
    respond, checks = built.provider.complete_json, []

    async def spoken(**kwargs: Any) -> dict[str, Any]:
        if kwargs["user"].startswith("Sentence: Taksi"):
            checks.append(kwargs["user"])
        return await respond(**kwargs)

    async def captions(project_id: str, document_id: str) -> list[tuple[str, str]]:
        return [("a", "Taksi hijau Biru di pasar"), ("b", "Taksi hijau ngebut")]

    built.provider.complete_json, built.captions = spoken, captions
    run(NarrationActivities(built).write_script(NarrationScriptInput(**STEP.model_dump())))
    assert len(checks) == 1 and checks[0].startswith(f"Sentence: {PLAIN_AGAIN}\n")
    assert "People call this side" not in checks[0]
    offered = seen["store"].script.opening_choices[-1]
    assert offered.text == AGAIN
    # The person who approves sees that the name is not the post's own.
    assert offered.basis[1] == 'Sebutan "taksi hijau": dari keterangan postingan lain'


class PeopleStore(Store):
    def __init__(self, record: Any = None) -> None:
        super().__init__()
        self.people = record
        self.now = "scripting"

    async def get(self, _p: str, _doc: str) -> Any:
        return SimpleNamespace(status=self.now)

    async def get_people(self, _doc: str) -> Any:
        return self.people

    async def update_people(self, _doc: str, _workflow: str, **fields: Any) -> None:
        from adrie_control_plane.domain.people import PeopleRecord

        kept = self.people.model_dump(mode="json") if self.people else {}
        self.people = PeopleRecord.model_validate({**kept, **fields})


def _people_ports(record: Any = None, style: str | None = "style_a", role: str = "penyanyi"):
    """A draft with a style and one named person; the main video shows one face for 4 seconds."""
    import numpy as np

    from adrie_control_plane.domain.edit_document_v2 import AppliedStyle
    from adrie_control_plane.domain.studio_imports import MaterialFigure
    from adrie_control_plane.footage.faces import EMBEDDING_DIM, Face

    vector = np.eye(1, EMBEDDING_DIM, dtype=np.float32)[0]

    class Named(Studio):
        async def materials(self, p: str, d: str) -> StudioMaterials:
            found = await super().materials(p, d)
            found.items[0].asset_id = "asset_main"
            found.figures = [MaterialFigure(name="Mira", type="person", role=role)]
            return found

    class Reader:
        def across(self, _path: Path, _most: int) -> tuple[list[Face], float]:
            return [Face(s, vector, b"j", at=float(s), quality=1.0) for s in range(4)], 1.0

        def frame(self, _path: Path, at: float) -> tuple[Any, list[Face]]:
            face = Face(second=0, embedding=vector, at=at, box=(1.0, 1.0, 50.0, 60.0))
            return np.zeros((99, 99, 3), np.uint8), [face]

    async def fetch(project: str, asset_id: str, directory: Path) -> Any:
        return directory / asset_id, picture_ref(asset_id)

    async def store_photo(_p: str, _data: bytes, _media: str) -> AssetRef:
        return picture_ref("asset_mira")

    built, seen = ports(studio=Named())
    seen["store"] = built.store = PeopleStore(record)
    built.fetch_asset, built.store_photo = fetch, store_photo
    built.faces = Reader()
    built.cutter = lambda: SimpleNamespace(
        picture=lambda sittings: (
            SimpleNamespace(png=b"PNG", framed=False, used=0, preview=lambda: b"small")
            if sittings
            else None
        )
    )
    if style:
        document = seen["documents"].document
        seen["documents"].document = document.model_copy(
            update={"style": AppliedStyle(template_id=style, revision=1)}
        )
    return built, seen


def picture_ref(asset_id: str) -> AssetRef:
    return AssetRef(
        asset_id=asset_id,
        project_id="project_001",
        kind="image",
        width=1080,
        height=1920,
        has_audio=False,
        validation_state="ready",
    )


def test_the_faces_of_a_story_are_kept_for_its_names() -> None:
    built, seen = _people_ports()

    run(NarrationActivities(built).faces(STEP))

    kept = seen["store"].people
    assert (kept.names, kept.blocked) == (["Mira"], [])
    assert [(face.face_id, face.seconds) for face in kept.faces] == [(0, 4)]


@pytest.mark.parametrize(
    "case", [{"style": None}, {"style": "style_b"}, {"role": "terduga pelaku"}]
)
def test_no_face_is_read_when_nobody_can_be_shown(case: dict[str, Any]) -> None:
    built, seen = _people_ports(**case)

    run(NarrationActivities(built).faces(STEP))

    assert seen["store"].people is None


def test_no_face_is_read_after_the_approval() -> None:
    built, seen = _people_ports()
    seen["store"].now = "voicing"
    built.faces = SimpleNamespace(faces=lambda *_: pytest.fail("the voice is waiting"))

    run(NarrationActivities(built).faces(STEP))

    assert seen["store"].people.faces == []


@pytest.mark.parametrize("reader", [None, lambda *_: 1 / 0, lambda *_: ["no face"]])
def test_a_reader_that_fails_ends_the_search_for_faces(reader: Any) -> None:
    built, seen = _people_ports()
    built.faces = reader and SimpleNamespace(faces=reader)

    run(NarrationActivities(built).faces(STEP))

    assert seen["store"].people.faces == []  # the card stops saying that it is looking


def test_a_chosen_face_becomes_a_picture() -> None:
    built, seen = _people_ports()
    activities = NarrationActivities(built)
    run(activities.faces(STEP))
    seen["store"].people = seen["store"].people.model_copy(update={"chosen": {"Mira": 0}})

    run(activities.pictures(STEP))

    assert [(p.name, p.asset.asset_id) for p in seen["store"].people.pictures] == [
        ("Mira", "asset_mira")
    ]


def test_without_a_choice_no_picture_is_made() -> None:
    built, seen = _people_ports()
    activities = NarrationActivities(built)
    run(activities.faces(STEP))
    built.cutter = lambda: pytest.fail("the model was loaded for nobody")

    run(activities.pictures(STEP))

    assert seen["store"].people.pictures == []


def _wide(document: EditDocumentV2) -> EditDocumentV2:
    """The case draft with wide pictures on their blurred copies, as Studio lays them today."""
    data = document.model_dump(mode="json")
    for asset in data["asset_refs"]:
        if asset["kind"] != "audio":
            asset |= {"width": 1920, "height": 1080}
    for clip in data["clips"]:
        if clip["kind"] == "video":
            clip |= {"fit": "contain", "background": "blur_fill", "position": None}
    return EditDocumentV2.model_validate(data)


def test_the_written_draft_shows_the_person_the_voice_names() -> None:
    from adrie_control_plane.domain.people import PeopleRecord, PersonPicture

    record = PeopleRecord(
        names=["Mira"],
        pictures=[PersonPicture(name="Mira", asset=picture_ref("asset_mira"))],
    )
    built, seen = _people_ports(record)
    seen["documents"].document = _wide(seen["documents"].document)
    line = "Ikan diambil dalam sekejap waktu itu. Mira kaget melihat semuanya hilang begitu saja."
    seen["store"].script = NarrationScript(beats=[ScriptBeat(beat="main", text=line)])
    activities = NarrationActivities(built)
    run(activities.voice(STEP))

    run(activities.write_draft(NarrationWriteInput(**STEP.model_dump())))

    written = seen["documents"].written[-1]
    voice = next(c for c in written.clips if c.clip_id == "clip_narration_main")
    [person] = [c for c in written.clips if c.clip_id.startswith("clip_person_")]
    assert person.from_frame == voice.from_frame + round(6 * 0.4 * written.canvas.fps)

    # A style that does not show people takes them out again.
    seen["documents"].document = written.model_copy(
        update={"style": written.style.model_copy(update={"template_id": "style_b"})}
    )
    seen["documents"].written.clear()
    run(activities.write_draft(NarrationWriteInput(**STEP.model_dump())))
    assert not [
        c for c in seen["documents"].written[-1].clips if c.clip_id.startswith("clip_person_")
    ]


def test_a_picture_that_cannot_be_placed_never_stops_the_draft(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from adrie_control_plane.domain.people import PeopleRecord, PersonPicture

    record = PeopleRecord(
        names=["Mira"], pictures=[PersonPicture(name="Mira", asset=picture_ref("asset_mira"))]
    )
    built, seen = _people_ports(record)

    def broken(*_: Any, **__: Any) -> None:
        raise ValueError("no place")

    monkeypatch.setattr("adrie_control_plane.activities.narration.with_people", broken)

    assert narrate_once(built, seen).clips
