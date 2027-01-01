"""Narrations, narration presets and the SFX library on the migrated schema (migration 0027)."""

from __future__ import annotations

import asyncio

import pytest

from adrie_control_plane.domain.narration import (
    NarrationInProgress,
    NarrationPreset,
    NarrationPresetConflict,
    NarrationScript,
    ScriptBeat,
    VoiceEstimate,
)
from adrie_control_plane.domain.planner import BeatPlan, DraftPlan, PlanPhrase
from adrie_control_plane.infrastructure.narration_store import NarrationStore
from tests.postgres_support import DATABASE_URL, empty_tables, needs_postgres, reset_schema

pytestmark = needs_postgres


@pytest.fixture(scope="module")
def migrated() -> None:
    reset_schema()


@pytest.fixture
def store(migrated: None) -> NarrationStore:
    empty_tables()
    return NarrationStore(DATABASE_URL)


def run(awaitable):  # type: ignore[no-untyped-def]
    return asyncio.run(awaitable)


def test_a_draft_holds_one_unfinished_narration_at_a_time(store: NarrationStore) -> None:
    run(store.start("project_a", "edoc_1", "narration/edoc_1/1", NarrationPreset()))
    with pytest.raises(NarrationInProgress):
        run(store.start("project_a", "edoc_1", "narration/edoc_1/2", NarrationPreset()))

    run(store.set_status("edoc_1", "failed", failure_code="voice_not_configured"))
    again = run(store.start("project_a", "edoc_1", "narration/edoc_1/2", NarrationPreset()))
    assert (again.status, again.workflow_id, again.failure_code) == (
        "transcribing",
        "narration/edoc_1/2",
        None,
    )


def test_a_narration_is_invisible_to_another_project(store: NarrationStore) -> None:
    run(store.start("project_a", "edoc_1", "narration/edoc_1/1", NarrationPreset()))
    assert run(store.get("project_b", "edoc_1")) is None
    assert run(store.get("project_a", "edoc_1")) is not None


def test_the_script_estimate_and_stale_beats_round_trip(store: NarrationStore) -> None:
    run(store.start("project_a", "edoc_1", "narration/edoc_1/1", NarrationPreset()))
    script = NarrationScript(beats=[ScriptBeat(beat="main", text="Halo")], sfx_cues=[])
    estimate = VoiceEstimate(characters=4, provider="elevenlabs", voice_id="v", usd=None)
    run(store.set_script("edoc_1", script, estimate, {"main": ["Budi"]}))
    run(store.mark_stale("edoc_1", "main"))
    run(store.mark_stale("edoc_1", "main"))

    state = run(store.get("project_a", "edoc_1"))
    assert state.status == "awaiting_approval"
    assert (state.script, state.estimate, state.unsupported) == (
        script,
        estimate,
        {"main": ["Budi"]},
    )
    assert state.stale_beats == ["main"]
    run(store.clear_stale("edoc_1", "main"))
    assert run(store.get("project_a", "edoc_1")).stale_beats == []


def test_a_preset_defaults_then_saves_with_its_revision(store: NarrationStore) -> None:
    first = run(store.get_preset("project_a"))
    assert (first.preset, first.revision) == (NarrationPreset(), 0)

    saved = run(store.save_preset("project_a", NarrationPreset(target_seconds=30), 0))
    assert (saved.preset.target_seconds, saved.revision) == (30, 1)
    with pytest.raises(NarrationPresetConflict):
        run(store.save_preset("project_a", NarrationPreset(), 0))


def test_a_claim_moves_the_status_once(store: NarrationStore) -> None:
    run(store.start("project_a", "edoc_1", "narration/edoc_1/1", NarrationPreset()))
    run(store.set_status("edoc_1", "awaiting_approval"))

    assert run(store.claim("edoc_1", {"awaiting_approval"}, "voicing")) is True
    assert run(store.claim("edoc_1", {"awaiting_approval"}, "voicing")) is False
    assert run(store.get("project_a", "edoc_1")).status == "voicing"


# Style templates, final review (2026-11-10): a style's undo brings the earlier narration back.
def _completed(store: NarrationStore, workflow_id: str, text: str) -> None:
    run(store.start("project_001", "edoc_1", workflow_id, NarrationPreset()))
    run(
        store.set_script(
            "edoc_1",
            NarrationScript.model_validate(
                {"beats": [{"beat": "main", "text": text}], "sfx_cues": []}
            ),
            VoiceEstimate(characters=4, provider="elevenlabs", voice_id="v", usd=None),
            {},
        )
    )
    run(store.set_status("edoc_1", "completed"))


def test_a_restart_keeps_the_completed_narration_to_restore(store: NarrationStore) -> None:
    _completed(store, "narration/edoc_1/1", "Narasi lama.")
    run(store.start("project_001", "edoc_1", "narration/edoc_1/2", NarrationPreset()))
    assert run(store.restore_previous("edoc_1")) is True
    state = run(store.get("project_001", "edoc_1"))
    assert state is not None
    assert (state.status, state.workflow_id) == ("completed", "narration/edoc_1/1")
    assert state.script is not None and state.script.beats[0].text == "Narasi lama."
    assert run(store.restore_previous("edoc_1")) is False


def test_a_cancelled_workflow_cannot_close_a_restored_narration(store: NarrationStore) -> None:
    _completed(store, "narration/edoc_1/1", "Narasi lama.")
    run(store.start("project_001", "edoc_1", "narration/edoc_1/2", NarrationPreset()))
    run(store.restore_previous("edoc_1"))
    run(store.close("edoc_1", "narration/edoc_1/2", "cancelled"))
    state = run(store.get("project_001", "edoc_1"))
    assert state is not None and state.status == "completed"
    run(store.close("edoc_1", "narration/edoc_1/1", "failed", failure_code="narration_failed"))
    assert run(store.get("project_001", "edoc_1")).status == "failed"


def test_a_scripts_title_card_is_kept_until_the_next_narration(store: NarrationStore) -> None:
    # Deferred minor (2026-11-10): the cut preview reads the title card the script step found.
    run(store.start("project_001", "edoc_1", "narration/edoc_1/1", NarrationPreset()))
    run(
        store.set_script(
            "edoc_1",
            NarrationScript.model_validate(
                {"beats": [{"beat": "main", "text": "Satu."}], "sfx_cues": []}
            ),
            VoiceEstimate(characters=5, provider="elevenlabs", voice_id="v", usd=None),
            {},
            intro_frames=27,
        )
    )
    assert run(store.get_intro_frames("edoc_1")) == 27
    run(store.set_status("edoc_1", "completed"))
    run(store.start("project_001", "edoc_1", "narration/edoc_1/2", NarrationPreset()))
    assert run(store.get_intro_frames("edoc_1")) is None


def test_a_plan_round_trips(store: NarrationStore) -> None:
    run(store.start("project_a", "edoc_1", "narration/edoc_1/1", NarrationPreset()))
    assert run(store.get_plan("edoc_1")) is None
    plan = DraftPlan(
        model="qwen/qwen3.7-flash",
        beats=[
            BeatPlan(
                beat="main",
                words_key="k",
                phrases=[PlanPhrase(phrase_id="P1", first_word=0, last_word=2, text="a b c")],
            )
        ],
    )
    run(store.set_plan("edoc_1", plan))
    assert run(store.get_plan("edoc_1")) == plan


def test_the_shot_cache_keeps_the_first_write(store: NarrationStore) -> None:
    assert run(store.get_shots("sha256:missing")) is None
    run(store.put_shots("sha256:x", [(0.0, 1.5), (1.5, 4.0)]))
    run(store.put_shots("sha256:x", [(0.0, 9.0)]))
    assert run(store.get_shots("sha256:x")) == [(0.0, 1.5), (1.5, 4.0)]


def _waiting(store: NarrationStore, text: str) -> None:
    run(store.start("project_001", "edoc_1", "narration/edoc_1/1", NarrationPreset()))
    run(
        store.set_script(
            "edoc_1",
            NarrationScript.model_validate({"beats": [{"beat": "main", "text": text}]}),
            VoiceEstimate(characters=5, provider="elevenlabs", voice_id="v", usd=None),
            {},
        )
    )


FACE = {
    "face_id": 0,
    "seconds": 7,
    "image": "data:image/jpeg;base64,AA",
    "template": "AA==",
    "frames": [{"asset_id": "asset_main", "at": 3.0}],
}


def test_a_waiting_script_asks_which_face_belongs_to_the_names_it_says(
    store: NarrationStore,
) -> None:
    _waiting(store, "Mira datang.")
    assert run(store.get("project_001", "edoc_1")).people is None
    first = "narration/edoc_1/1"
    run(store.update_people("edoc_1", first, names=["Mira", "Tara"], blocked=["Bagas"]))
    asked = run(store.get("project_001", "edoc_1")).people
    assert (asked.names, asked.faces) == (["Mira"], None)  # the faces are still being read

    run(store.update_people("edoc_1", first, faces=[FACE]))
    asked = run(store.get("project_001", "edoc_1")).people
    assert [face.face_id for face in asked.faces] == [0]
    assert "template" not in asked.faces[0].model_dump()

    assert run(store.claim("edoc_1", {"awaiting_approval"}, "voicing", people={"Mira": 0}))
    assert run(store.get("project_001", "edoc_1")).people is None
    # The choice points into the faces that were shown, so a repeated reading changes neither.
    swapped = {**FACE, "image": "data:image/jpeg;base64,BB"}
    run(store.update_people("edoc_1", first, faces=[swapped], pictures=[]))
    run(store.update_people("edoc_1", "narration/edoc_1/9", names=[]))
    kept = run(store.get_people("edoc_1"))
    assert (kept.names, kept.chosen) == (["Mira", "Tara"], {"Mira": 0})
    assert [face.image for face in kept.faces] == [FACE["image"]]

    run(store.set_status("edoc_1", "completed"))
    run(store.start("project_001", "edoc_1", "narration/edoc_1/2", NarrationPreset()))
    assert run(store.get_people("edoc_1")) is None
    assert run(store.restore_previous("edoc_1"))
    assert run(store.get_people("edoc_1")).chosen == {"Mira": 0}


def test_a_story_without_a_clear_face_asks_nothing(store: NarrationStore) -> None:
    _waiting(store, "Mira datang.")
    run(store.update_people("edoc_1", "narration/edoc_1/1", names=["Mira"], faces=[]))
    assert run(store.get("project_001", "edoc_1")).people is None
