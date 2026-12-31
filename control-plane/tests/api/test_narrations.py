"""The narration routes: start, read, decide, edit a beat, re-voice, the preset, the SFX library,
and the editing lock (Task 9)."""

from __future__ import annotations

from typing import Any

import httpx
import pytest

from adrie_control_plane.api import create_app
from adrie_control_plane.application.narrations import NarrationRefused, NarrationService
from adrie_control_plane.config import Settings
from adrie_control_plane.domain.edit_document_v2 import EditDocumentV2
from adrie_control_plane.domain.narration import (
    ACTIVE_STATUSES,
    NarrationDecision,
    NarrationInProgress,
    NarrationPreset,
    NarrationPresetConflict,
    NarrationScript,
    NarrationState,
    ScriptBeat,
    StoredPreset,
    VoiceEstimate,
)
from tests.api.open_projects import OPEN_PROJECTS
from tests.api.test_edit_documents import MemoryEditDocumentRepository
from tests.domain.edit_document_v2_fixtures import document_with_every_clip_kind

pytestmark = pytest.mark.asyncio
AUTH = {"Authorization": "Bearer test-key"}
DOC = "/api/v1/projects/project_001/edit-documents/edoc_abc123"


class Store:
    def __init__(self) -> None:
        self.state: NarrationState | None = None
        self.previous: NarrationState | None = None
        self.preset = StoredPreset(preset=NarrationPreset(), revision=0)

    async def get(self, project_id: str, document_id: str) -> NarrationState | None:
        return self.state if project_id == "project_001" else None

    async def start(
        self, project_id: str, document_id: str, workflow_id: str, preset: Any
    ) -> NarrationState:
        if self.state is not None and self.state.status in ACTIVE_STATUSES:
            raise NarrationInProgress()
        if self.state is not None and self.state.status == "completed":
            self.previous = self.state
        self.state = NarrationState(
            document_id=document_id, workflow_id=workflow_id, status="transcribing"
        )
        return self.state

    async def restore_previous(self, document_id: str) -> bool:
        if self.previous is None:
            return False
        self.state, self.previous = self.previous, None
        return True

    async def set_status(
        self, document_id: str, status: str, *, failure_code: str | None = None
    ) -> None:
        assert self.state is not None
        self.state = self.state.model_copy(update={"status": status, "failure_code": failure_code})

    async def claim(
        self, document_id: str, expected: set[str], status: str, *, opening: str | None = None
    ) -> bool:
        if self.state is None or self.state.status not in expected:
            return False
        if opening and self.state.script:
            from adrie_control_plane.domain.narration import with_opening

            self.state = self.state.model_copy(
                update={"script": with_opening(self.state.script, opening)}
            )
        self.state = self.state.model_copy(update={"status": status})
        return True

    async def set_beat_text(self, document_id: str, beat: str, text: str) -> NarrationScript:
        assert self.state is not None and self.state.script is not None
        script = NarrationScript(
            beats=[
                ScriptBeat(beat=b.beat, text=text if b.beat == beat else b.text)
                for b in self.state.script.beats
            ]
        )
        self.state = self.state.model_copy(update={"script": script, "stale_beats": [beat]})
        return script

    async def get_preset(self, project_id: str) -> StoredPreset:
        return self.preset

    async def save_preset(
        self, project_id: str, preset: NarrationPreset, base_revision: int
    ) -> StoredPreset:
        if base_revision != self.preset.revision:
            raise NarrationPresetConflict()
        self.preset = StoredPreset(preset=preset, revision=base_revision + 1)
        return self.preset


class Gateway:
    def __init__(self) -> None:
        self.started: list[str] = []
        self.decisions: list[Any] = []
        self.revoiced: list[str] = []
        self.cancelled: list[str] = []
        self.gone = False
        self.start_fails = False

    async def start(self, workflow_id: str, step: Any) -> None:
        if self.start_fails:
            from adrie_control_plane.application.narrations import NarrationUnavailable

            raise NarrationUnavailable()
        self.started.append(workflow_id)

    async def decide(self, workflow_id: str, decision: Any) -> None:
        self.decisions.append(decision)

    async def revoice(self, step: Any) -> None:
        self.revoiced.append(step.beat)

    async def cancel(self, workflow_id: str) -> None:
        if self.gone:
            from adrie_control_plane.application.narrations import NarrationUnavailable

            raise NarrationUnavailable()
        self.cancelled.append(workflow_id)


class Preferences:
    def __init__(self, configured: bool = True) -> None:
        self.configured = configured

    async def get_preference(self, project_id: str, stage_id: str) -> object | None:
        return object() if self.configured and stage_id == "narration_script" else None


def build(
    store: Store,
    gateway: Gateway,
    *,
    run: str | None = "wf_run_1",
    configured: bool = True,
    materials: Any = None,
) -> httpx.AsyncClient:
    repository = MemoryEditDocumentRepository()
    repository.documents[("project_001", "edoc_abc123")] = EditDocumentV2.model_validate(
        document_with_every_clip_kind()
    )
    app = create_app(
        Settings(ADRIE_CONTROL_PLANE_API_KEY="test-key"),
        None,
        repository,
        project_store=OPEN_PROJECTS,
    )

    async def source_run(project_id: str, document_id: str) -> str | None:
        return run

    app.state.narration_service = NarrationService(
        store=store,
        documents=app.state.edit_document_service,
        source_run=source_run,
        preferences=Preferences(configured),
        gateway=gateway,
        materials=materials,
    )
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")


def code(response: httpx.Response) -> Any:
    detail = response.json().get("detail")
    return detail.get("code") if isinstance(detail, dict) else detail


async def test_starting_a_narration_runs_one_workflow_and_refuses_a_second() -> None:
    store, gateway = Store(), Gateway()
    async with build(store, gateway) as api:
        first = await api.post(f"{DOC}/narration", headers=AUTH)
        second = await api.post(f"{DOC}/narration", headers=AUTH)

    assert first.status_code == 202 and first.json()["status"] == "transcribing"
    assert gateway.started == ["narration/edoc_abc123/1"]
    assert (second.status_code, code(second)) == (409, "narration_in_progress")


@pytest.mark.parametrize(
    ("run", "configured", "expected"),
    [(None, True, "narration_not_available"), ("wf_run_1", False, "prompt_not_configured")],
)
async def test_a_draft_that_cannot_be_narrated_spends_nothing(
    run: str | None, configured: bool, expected: str
) -> None:
    store, gateway = Store(), Gateway()
    async with build(store, gateway, run=run, configured=configured) as api:
        response = await api.post(f"{DOC}/narration", headers=AUTH)

    assert (response.status_code, code(response)) == (409, expected)
    assert gateway.started == [] and store.state is None


async def test_the_estimate_shows_while_the_script_awaits_approval_and_one_decision_is_sent() -> (
    None
):
    store, gateway = Store(), Gateway()
    script = NarrationScript(beats=[ScriptBeat(beat="main", text="Halo")])
    store.state = NarrationState(
        document_id="edoc_abc123",
        workflow_id="narration/edoc_abc123/1",
        status="awaiting_approval",
        script=script,
        estimate=VoiceEstimate(characters=4, provider="elevenlabs", voice_id="v"),
    )
    async with build(store, gateway) as api:
        read = await api.get(f"{DOC}/narration", headers=AUTH)
        decided = await api.post(
            f"{DOC}/narration/decision", json={"decision": "approve"}, headers=AUTH
        )
        store.state = store.state.model_copy(update={"status": "voicing"})
        late = await api.post(
            f"{DOC}/narration/decision", json={"decision": "approve"}, headers=AUTH
        )

    assert read.json()["estimate"]["characters"] == 4
    assert decided.status_code == 202 and len(gateway.decisions) == 1
    assert (late.status_code, code(late)) == (409, "narration_not_awaiting_approval")


async def test_a_completed_beat_can_be_edited_and_then_re_voiced() -> None:
    store, gateway = Store(), Gateway()
    store.state = NarrationState(
        document_id="edoc_abc123",
        workflow_id="narration/edoc_abc123/1",
        status="completed",
        script=NarrationScript(beats=[ScriptBeat(beat="main", text="Halo")]),
    )
    async with build(store, gateway) as api:
        early = await api.post(f"{DOC}/narration/beats/main/revoice", headers=AUTH)
        edited = await api.put(
            f"{DOC}/narration/beats/main", json={"text": "Halo semua"}, headers=AUTH
        )
        revoiced = await api.post(f"{DOC}/narration/beats/main/revoice", headers=AUTH)

    assert (early.status_code, code(early)) == (409, "beat_not_stale")
    assert edited.status_code == 200 and edited.json()["beats"][0]["text"] == "Halo semua"
    assert revoiced.status_code == 202 and gateway.revoiced == ["main"]


async def test_the_draft_is_locked_while_the_narration_runs() -> None:
    store, gateway = Store(), Gateway()
    store.state = NarrationState(
        document_id="edoc_abc123", workflow_id="narration/edoc_abc123/1", status="voicing"
    )
    patch = {
        "base_revision": 1,
        "operations": [
            {
                "kind": "replace_text",
                "operation_id": "op_1",
                "clip_id": "clip_001",
                "field": "heading",
                "value": "Baru",
            }
        ],
    }
    async with build(store, gateway) as api:
        locked = await api.patch(DOC, json=patch, headers=AUTH)
        store.state = store.state.model_copy(update={"status": "completed"})
        open_again = await api.patch(DOC, json=patch, headers=AUTH)

    assert (locked.status_code, code(locked)) == (409, "narration_in_progress")
    assert open_again.status_code == 200


async def test_another_projects_narration_is_not_found() -> None:
    store, gateway = Store(), Gateway()
    store.state = NarrationState(document_id="edoc_abc123", workflow_id="w", status="completed")
    async with build(store, gateway) as api:
        response = await api.get(
            "/api/v1/projects/project_999/edit-documents/edoc_abc123/narration", headers=AUTH
        )
    assert response.status_code in {403, 404}


async def test_the_preset_saves_with_its_revision() -> None:
    store, gateway = Store(), Gateway()
    async with build(store, gateway) as api:
        read = await api.get("/api/v1/projects/project_001/narration-preset", headers=AUTH)
        saved = await api.put(
            "/api/v1/projects/project_001/narration-preset",
            json={"base_revision": 0, "preset": {**read.json()["preset"], "target_seconds": 30}},
            headers=AUTH,
        )
        stale = await api.put(
            "/api/v1/projects/project_001/narration-preset",
            json={"base_revision": 0, "preset": read.json()["preset"]},
            headers=AUTH,
        )

    assert read.json()["revision"] == 0 and saved.json()["revision"] == 1
    assert (stale.status_code, code(stale)) == (409, "narration_preset_conflict")


# --- Final review fixes (C1, I2, I4, re-graded minor 2) ---


async def test_a_workflow_that_never_starts_leaves_the_draft_editable() -> None:
    store, gateway = Store(), Gateway()
    gateway.start_fails = True
    async with build(store, gateway) as api:
        response = await api.post(f"{DOC}/narration", headers=AUTH)

    assert (response.status_code, code(response)) == (503, "narration_unavailable")
    assert store.state is not None and (store.state.status, store.state.failure_code) == (
        "failed",
        "narration_unavailable",
    )


async def test_cancel_signals_a_running_narration_or_closes_one_whose_workflow_is_gone() -> None:
    store, gateway = Store(), Gateway()
    store.state = NarrationState(
        document_id="edoc_abc123", workflow_id="narration/edoc_abc123/1", status="awaiting_approval"
    )
    async with build(store, gateway) as api:
        first = await api.post(f"{DOC}/narration/cancel", headers=AUTH)
        gateway.gone = True
        second = await api.post(f"{DOC}/narration/cancel", headers=AUTH)
        closed = store.state.status
        store.state = store.state.model_copy(update={"status": "completed"})
        idle = await api.post(f"{DOC}/narration/cancel", headers=AUTH)

    assert first.status_code == 202 and gateway.cancelled == ["narration/edoc_abc123/1"]
    assert second.status_code == 202 and closed == "cancelled"
    assert (idle.status_code, code(idle)) == (409, "narration_not_active")


async def test_a_decision_is_taken_once_and_the_answer_shows_the_next_step() -> None:
    store, gateway = Store(), Gateway()
    store.state = NarrationState(
        document_id="edoc_abc123", workflow_id="narration/edoc_abc123/1", status="awaiting_approval"
    )
    async with build(store, gateway) as api:
        rejected = await api.post(
            f"{DOC}/narration/decision", json={"decision": "reject"}, headers=AUTH
        )
        again = await api.post(
            f"{DOC}/narration/decision", json={"decision": "approve"}, headers=AUTH
        )

    assert rejected.json()["status"] == "scripting"
    assert (again.status_code, code(again)) == (409, "narration_not_awaiting_approval")
    assert len(gateway.decisions) == 1


async def test_a_re_voice_runs_once_and_locks_the_draft_while_it_runs() -> None:
    store, gateway = Store(), Gateway()
    store.state = NarrationState(
        document_id="edoc_abc123",
        workflow_id="narration/edoc_abc123/1",
        status="completed",
        stale_beats=["main"],
        script=NarrationScript(beats=[ScriptBeat(beat="main", text="Halo")]),
    )
    async with build(store, gateway) as api:
        first = await api.post(f"{DOC}/narration/beats/main/revoice", headers=AUTH)
        second = await api.post(f"{DOC}/narration/beats/main/revoice", headers=AUTH)

    assert first.status_code == 202 and first.json()["status"] == "voicing"
    assert (second.status_code, code(second)) == (409, "beat_not_stale")
    assert gateway.revoiced == ["main"]


# --- Deferred minors fixed before push ---


async def test_a_draft_that_already_has_a_narration_is_not_narrated_again() -> None:
    store, gateway = Store(), Gateway()
    store.state = NarrationState(
        document_id="edoc_abc123", workflow_id="narration/edoc_abc123/1", status="completed"
    )
    async with build(store, gateway) as api:
        response = await api.post(f"{DOC}/narration", headers=AUTH)
    assert (response.status_code, code(response)) == (409, "narration_exists")
    assert gateway.started == []


async def test_a_line_cannot_be_edited_while_its_voice_is_being_made() -> None:
    store, gateway = Store(), Gateway()
    store.state = NarrationState(
        document_id="edoc_abc123",
        workflow_id="narration/edoc_abc123/1",
        status="voicing",
        script=NarrationScript(beats=[ScriptBeat(beat="main", text="Halo")]),
    )
    async with build(store, gateway) as api:
        response = await api.put(f"{DOC}/narration/beats/main", json={"text": "Baru"}, headers=AUTH)
    assert (response.status_code, code(response)) == (409, "narration_not_completed")


async def test_store_outages_answer_unavailable_not_a_missing_run() -> None:
    from adrie_control_plane.application.edit_documents import EditorUnavailable

    store, gateway = Store(), Gateway()
    client = build(store, gateway)
    service = client._transport.app.state.narration_service  # type: ignore[attr-defined]

    async def down(project_id: str, document_id: str) -> str | None:
        raise EditorUnavailable()

    service._source_run = down
    async with client as api:
        response = await api.post(f"{DOC}/narration", headers=AUTH)
    assert (response.status_code, code(response)) == (503, "narration_unavailable")

    class BrokenPreferences:
        async def get_preference(self, project_id: str, stage_id: str) -> object:
            raise RuntimeError("prompt store down")

    async def present(project_id: str, document_id: str) -> str | None:
        return "wf_run_1"

    service._source_run = present
    service._preferences = BrokenPreferences()
    async with build(store, gateway) as api2:
        api2._transport.app.state.narration_service = service  # type: ignore[attr-defined]
        response = await api2.post(f"{DOC}/narration", headers=AUTH)
    assert (response.status_code, code(response)) == (503, "narration_unavailable")


async def test_resolving_an_import_item_waits_for_the_narration() -> None:
    store, gateway = Store(), Gateway()
    store.state = NarrationState(
        document_id="edoc_abc123", workflow_id="narration/edoc_abc123/1", status="writing"
    )
    async with build(store, gateway) as api:
        response = await api.post(
            "/api/v1/projects/project_001/studio-imports/documents/edoc_abc123/items/main/resolve",
            json={"base_revision": 1, "decision": {"kind": "exclude"}},
            headers=AUTH,
        )
    assert (response.status_code, code(response)) == (409, "narration_in_progress")


async def test_recreating_a_finished_narration_is_its_own_action() -> None:
    """Operator 2026-10-31: a finished narration can be written again, deliberately."""
    store, gateway = Store(), Gateway()
    store.state = NarrationState(
        document_id="edoc_abc123", workflow_id="narration/edoc_abc123/1", status="completed"
    )
    async with build(store, gateway) as api:
        plain = await api.post(f"{DOC}/narration", headers=AUTH)
        again = await api.post(f"{DOC}/narration/restart", headers=AUTH)
        busy = await api.post(f"{DOC}/narration/restart", headers=AUTH)

    assert (plain.status_code, code(plain)) == (409, "narration_exists")
    assert again.status_code == 202 and gateway.started == ["narration/edoc_abc123/2"]
    assert (busy.status_code, code(busy)) == (409, "narration_in_progress")


async def test_a_narration_read_names_no_edited_beat_on_an_unstyled_draft() -> None:
    # Operator, 2026-11-10: the read carries the beats a re-voice would only stretch.
    store = Store()
    async with build(store, Gateway()) as api:
        await api.post(f"{DOC}/narration", headers=AUTH)
        read = await api.get(f"{DOC}/narration", headers=AUTH)
    assert read.status_code == 200
    assert read.json()["edited_beats"] == []


@pytest.mark.asyncio
async def test_approve_cleans_opening_and_returns_the_saved_script() -> None:
    store, gateway = Store(), Gateway()
    store.state = NarrationState(
        document_id="edoc_abc123",
        workflow_id="narration/edoc_abc123/1",
        status="awaiting_approval",
        script=NarrationScript(
            beats=[ScriptBeat(beat="main", text="Old. Hello")], opening="Old", headline="Old"
        ),
    )
    async with build(store, gateway) as api:
        path = f"{DOC}/narration/decision"
        empty = await api.post(
            path, json={"decision": "approve", "opening": "[amused] @"}, headers=AUTH
        )
        assert code(empty) == "invalid_opening" and not gateway.decisions
        response = await api.post(
            path, json={"decision": "approve", "opening": "[amused] @New"}, headers=AUTH
        )
    assert response.json()["script"]["beats"][0]["text"] == "New. Hello"
    assert store.state.script and store.state.script.headline == "New"


def _stored_script(monkeypatch: pytest.MonkeyPatch, script: NarrationScript) -> tuple[Any, Any]:
    """Run the real store transaction body against a single in-memory row."""
    from types import SimpleNamespace

    from adrie_control_plane.infrastructure.narration_store import NarrationStore

    store = NarrationStore("unused")
    row = SimpleNamespace(
        script=script.model_dump(mode="json"), status="awaiting_approval", stale_beats=[]
    )

    async def run_work(work: Any) -> Any:
        return work(SimpleNamespace(get=lambda *args, **kwargs: row))

    monkeypatch.setattr(store, "_run", run_work)
    return store, row


@pytest.mark.asyncio
async def test_opening_is_saved_only_on_a_successful_claim(monkeypatch: pytest.MonkeyPatch) -> None:
    from adrie_control_plane.domain.narration import OpeningChoice

    script = NarrationScript(
        beats=[ScriptBeat(beat="main", text="Old. Hello")],
        opening="Old",
        headline="Old",
        opening_choices=[OpeningChoice(text="New", accent="New")],
    )
    store, row = _stored_script(monkeypatch, script)
    assert await store.claim("doc", {"awaiting_approval"}, "voicing", opening="New")
    assert not await store.claim("doc", {"awaiting_approval"}, "voicing", opening="Wrong")
    assert row.script["accent"] == row.script["opening"] == "New"


@pytest.mark.asyncio
async def test_first_beat_edit_tracks_or_retires_the_opening(
    monkeypatch: pytest.MonkeyPatch,
) -> None:

    script = NarrationScript(
        beats=[ScriptBeat(beat="main", text="Old. Hello")],
        opening="Old",
        headline="Old",
        accent="Old",
    )
    store, _ = _stored_script(monkeypatch, script)
    text = "[amused] Old news! Here"
    saved = await store.set_beat_text("doc", "main", text)
    assert (
        saved.beats[0].text == text
        and saved.opening == saved.headline == "Old news!"
        and saved.accent == "Old"
    )
    saved = await store.set_beat_text("doc", "main", "New story.")
    assert saved.opening == "New story" and saved.accent is None
    saved = await store.set_beat_text("doc", "main", "x" * 73)
    assert saved.opening is None and saved.headline == "New story"


@pytest.mark.asyncio
async def test_an_opening_comes_back_after_an_edit_too_long_for_a_title(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from adrie_control_plane.domain.narration import OpeningChoice

    script = NarrationScript(
        beats=[ScriptBeat(beat="main", text="Awas! KRL penuh. Hello")],
        opening="Awas! KRL penuh",
        headline="Awas! KRL penuh",
        opening_choices=[OpeningChoice(text="Awas! KRL penuh")],
    )
    store, _ = _stored_script(monkeypatch, script)
    # Words after the opening changed: the title is still the whole opening.
    saved = await store.set_beat_text("doc", "main", "Awas! KRL penuh. Halo")
    assert saved.opening == "Awas! KRL penuh"
    assert (await store.set_beat_text("doc", "main", "x" * 73)).opening is None
    saved = await store.set_beat_text("doc", "main", "Judul baru. Halo")
    assert saved.opening == saved.headline == "Judul baru"


async def test_the_again_opening_is_refused_once_its_clip_is_no_longer_context() -> None:
    from adrie_control_plane.domain.narration import OpeningChoice
    from adrie_control_plane.domain.prompts import CONTEXT_NOTE
    from adrie_control_plane.domain.studio_imports import StudioMaterial, StudioMaterials

    line = "Taksi hijau diduga berulah lagi"
    basis = "Kejadian sebelumnya (Harbor): diduga tabrak pagar"
    waiting = NarrationState(
        document_id="edoc_abc123",
        workflow_id="narration/edoc_abc123/1",
        status="awaiting_approval",
        script=NarrationScript(
            beats=[ScriptBeat(beat="main", text="Old. Hello")],
            opening="Old",
            headline="Old",
            opening_choices=[OpeningChoice(text="Old"), OpeningChoice(text=line, basis=[basis])],
        ),
    )
    document = EditDocumentV2.model_validate(document_with_every_clip_kind())
    clip = next(c for c in document.clips if getattr(c, "asset_id", None) and not c.hidden)
    item = StudioMaterial(
        item_id="creator_footage_000",
        role="creator_footage",
        label="Clip",
        media_kind="video",
        disposition="attached",
        asset_id=clip.asset_id,
        description=f"{CONTEXT_NOTE} (Harbor; earlier): a taxi",
        caption="Sopir taksi hijau diduga tabrak pagar di Harbor",
    )
    path = f"{DOC}/narration/decision"

    async def decide(found: Any, body: dict[str, Any]) -> tuple[httpx.Response, Gateway]:
        store, gateway = Store(), Gateway()
        store.state = waiting

        async def materials(_project: str, _document: str) -> StudioMaterials:
            if isinstance(found, Exception):
                raise found
            return StudioMaterials(
                document_id="edoc_abc123", provenance_available=True, items=[found]
            )

        async with build(store, gateway, materials=materials) as api:
            return await api.post(path, json={"decision": "approve", **body}, headers=AUTH), gateway

    kept, gateway = await decide(item, {"opening": line})
    assert kept.status_code == 202 and gateway.decisions
    for gone in (
        item.model_copy(update={"footage_role": "story"}),
        item.model_copy(update={"asset_id": "asset_not_in_the_cut"}),
        item.model_copy(update={"caption": "Another caption"}),
        item.model_copy(update={"caption": "Sopir taksi hijau tidak diduga tabrak pagar"}),
        # The same words told of another place are another incident.
        item.model_copy(update={"description": f"{CONTEXT_NOTE} (Tebet; earlier): a taxi"}),
    ):
        refused, gateway = await decide(gone, {"opening": line})
        assert (refused.status_code, code(refused)) == (409, "earlier_incident_gone")
        assert not gateway.decisions
    unread, gateway = await decide(RuntimeError(), {"opening": line})
    assert unread.status_code == 503 and not gateway.decisions
    # The usual opening, what the operator types and a rejection need no earlier clip.
    for body in ({}, {"opening": "Taksi hijau berulah lagi"}, {"decision": "reject"}):
        assert (await decide(RuntimeError(), body))[0].status_code == 202


def _asked(**fields: Any) -> NarrationState:
    from adrie_control_plane.domain.people import PeopleChoice, PersonFace

    faces = [
        PersonFace(face_id=n, seconds=9 - n, image="data:image/jpeg;base64,AA") for n in (0, 1)
    ]
    return NarrationState(
        document_id="edoc_abc123",
        workflow_id="narration/edoc_abc123/1",
        status="awaiting_approval",
        script=NarrationScript(beats=[ScriptBeat(beat="main", text="Mira ketemu Tara.")]),
        people=PeopleChoice(**{"names": ["Mira", "Tara"], "faces": faces, **fields}),
    )


class PeopleStore(Store):
    chosen: dict[str, int] | None = None

    async def claim(self, *args: Any, people: dict[str, int] | None = None, **rest: Any) -> bool:
        self.chosen = people
        return await super().claim(*args, **rest)


def _people_service(store: Store, gateway: Any) -> NarrationService:
    return NarrationService(
        store=store, documents=None, source_run=None, preferences=None, gateway=gateway
    )


class Decisions:
    def __init__(self) -> None:
        self.sent: list[Any] = []

    async def decide(self, workflow_id: str, decision: Any) -> None:
        self.sent.append(decision)


async def test_the_faces_chosen_for_names_are_kept_with_the_approval() -> None:
    store, gateway = PeopleStore(), Decisions()
    store.state = _asked()
    decision = NarrationDecision(decision="approve", people={"Tara": 1})

    await _people_service(store, gateway).decide("project_001", "edoc_abc123", decision)

    assert store.chosen == {"Tara": 1}
    # A narration started by the older version reads no such field.
    assert "people" not in gateway.sent[0].model_dump()


@pytest.mark.parametrize("people", [{"Bagas": 0}, {"Mira": 7}])
async def test_a_name_or_face_the_script_did_not_offer_is_refused(people: dict[str, int]) -> None:
    store, gateway = PeopleStore(), Decisions()
    store.state = _asked()

    with pytest.raises(NarrationRefused, match="unknown_face"):
        await _people_service(store, gateway).decide(
            "project_001", "edoc_abc123", NarrationDecision(decision="approve", people=people)
        )

    assert store.state.status == "awaiting_approval" and gateway.sent == []


async def test_a_state_without_people_answers_as_before() -> None:
    assert "people" not in _asked().model_copy(update={"people": None}).model_dump()
