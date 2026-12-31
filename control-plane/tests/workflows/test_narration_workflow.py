"""The narration workflow: the approval gate, rejections, cancels and failures (Task 8)."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from types import SimpleNamespace

import pytest
import pytest_asyncio
from temporalio import activity
from temporalio.client import WorkflowHistory
from temporalio.contrib.pydantic import pydantic_data_converter
from temporalio.testing import WorkflowEnvironment
from temporalio.worker import Replayer, Worker

from adrie_control_plane.config import Settings
from adrie_control_plane.domain.narration import (
    NARRATION_FACES_TASK_QUEUE,
    NarrationDecision,
    NarrationMark,
    NarrationRevoiceInput,
    NarrationScriptInput,
    NarrationStepInput,
    NarrationStepResult,
    NarrationWriteInput,
)
from adrie_control_plane.infrastructure.temporal_gateway import TASK_QUEUE
from adrie_control_plane.worker import build_source_investigation_worker, old_queue_name
from adrie_control_plane.workflows.narration import NarrationRevoiceWorkflow, NarrationWorkflow
from adrie_control_plane.workflows.prompt_proposal import PROMPT_PROPOSAL_TASK_QUEUE

STEP = NarrationStepInput(project_id="project_001", document_id="edoc_1")


class Calls:
    def __init__(self, voice_fails: bool = False) -> None:
        self.names: list[str] = []
        self.notes: list[str | None] = []
        self.marks: list[NarrationMark] = []
        self.voice_fails = voice_fails
        self.scripted = asyncio.Event()
        self.faces_fail = False
        self.faces_started = asyncio.Event()
        self.faces_wait: asyncio.Event | None = None
        self.pictures_fail = False

    def activities(self) -> list[object]:
        @activity.defn(name="narration_transcribe")
        async def transcribe(_: NarrationStepInput) -> NarrationStepResult:
            self.names.append("transcribe")
            return NarrationStepResult()

        @activity.defn(name="narration_write_script")
        async def script(step: NarrationScriptInput) -> NarrationStepResult:
            self.names.append("script")
            self.notes.append(step.note)
            self.scripted.set()
            return NarrationStepResult()

        @activity.defn(name="narration_voice")
        async def voice(_: NarrationStepInput) -> NarrationStepResult:
            self.names.append("voice")
            if self.voice_fails:
                raise RuntimeError("provider down")
            return NarrationStepResult()

        @activity.defn(name="narration_write_draft")
        async def write(step: NarrationWriteInput) -> NarrationStepResult:
            self.names.append("write" if step.place_sfx else "write:keep_sfx")
            return NarrationStepResult()

        @activity.defn(name="narration_revoice")
        async def revoice(step: NarrationRevoiceInput) -> NarrationStepResult:
            self.names.append(f"revoice:{step.beat}")
            return NarrationStepResult()

        @activity.defn(name="narration_mark")
        async def mark(value: NarrationMark) -> None:
            self.marks.append(value)

        @activity.defn(name="narration_faces")
        async def faces(_: NarrationStepInput) -> NarrationStepResult:
            self.faces_started.set()
            if self.faces_wait is not None:
                await self.faces_wait.wait()
            if self.faces_fail:
                raise RuntimeError("no model")
            return NarrationStepResult()

        @activity.defn(name="narration_pictures")
        async def pictures(_: NarrationStepInput) -> NarrationStepResult:
            self.names.append("pictures")
            if self.pictures_fail:
                raise RuntimeError("no picture")
            return NarrationStepResult()

        return [transcribe, voice, write, revoice, mark, faces, pictures, script]


@pytest_asyncio.fixture
async def env() -> AsyncIterator[WorkflowEnvironment]:
    environment = await WorkflowEnvironment.start_time_skipping(
        data_converter=pydantic_data_converter
    )
    try:
        yield environment
    finally:
        await environment.shutdown()


async def run_with(  # type: ignore[no-untyped-def]
    env: WorkflowEnvironment, calls: Calls, drive
) -> str:
    activities = calls.activities()
    script, faces = activities[-1], activities[5]
    async with (
        Worker(
            env.client,
            task_queue="main",
            workflows=[NarrationWorkflow, NarrationRevoiceWorkflow],
            activities=[a for a in activities[:-1] if a is not faces],
            max_concurrent_activities=1,  # as in production
        ),
        Worker(env.client, task_queue=PROMPT_PROPOSAL_TASK_QUEUE, activities=[script]),
        Worker(env.client, task_queue=NARRATION_FACES_TASK_QUEUE, activities=[faces]),
    ):
        handle = await env.client.start_workflow(
            NarrationWorkflow.run, STEP, id="narration/edoc_1/1", task_queue="main"
        )
        await drive(handle)
        return await handle.result()


async def wait_scripted(calls: Calls) -> None:
    await asyncio.wait_for(calls.scripted.wait(), 10)
    calls.scripted.clear()
    await asyncio.sleep(0.05)


@pytest.mark.asyncio
async def test_nothing_is_voiced_until_the_script_is_approved(env: WorkflowEnvironment) -> None:
    calls = Calls()

    async def drive(handle):  # type: ignore[no-untyped-def]
        await wait_scripted(calls)
        assert "voice" not in calls.names
        await handle.signal(NarrationWorkflow.decide, NarrationDecision(decision="approve"))

    assert await run_with(env, calls, drive) == "completed"
    assert calls.names == ["transcribe", "script", "voice", "pictures", "write"]


@pytest.mark.asyncio
async def test_a_rejection_writes_the_script_again_with_the_note(env: WorkflowEnvironment) -> None:
    calls = Calls()

    async def drive(handle):  # type: ignore[no-untyped-def]
        await wait_scripted(calls)
        await handle.signal(
            NarrationWorkflow.decide, NarrationDecision(decision="reject", note="Hook kurang tajam")
        )
        await wait_scripted(calls)
        await handle.signal(NarrationWorkflow.decide, NarrationDecision(decision="approve"))
        await handle.signal(NarrationWorkflow.decide, NarrationDecision(decision="approve"))

    assert await run_with(env, calls, drive) == "completed"
    assert calls.notes == [None, "Hook kurang tajam"]
    assert calls.names.count("voice") == 1


@pytest.mark.asyncio
async def test_a_cancel_while_waiting_spends_nothing_further(env: WorkflowEnvironment) -> None:
    calls = Calls()

    async def drive(handle):  # type: ignore[no-untyped-def]
        await wait_scripted(calls)
        await handle.signal(NarrationWorkflow.cancel)
        await handle.signal(NarrationWorkflow.decide, NarrationDecision(decision="approve"))

    assert await run_with(env, calls, drive) == "cancelled"
    assert "voice" not in calls.names
    assert [(mark.status, mark.failure_code) for mark in calls.marks] == [("cancelled", None)]


@pytest.mark.asyncio
async def test_a_voice_that_keeps_failing_ends_failed_without_writing(
    env: WorkflowEnvironment,
) -> None:
    calls = Calls(voice_fails=True)

    async def drive(handle):  # type: ignore[no-untyped-def]
        await wait_scripted(calls)
        await handle.signal(NarrationWorkflow.decide, NarrationDecision(decision="approve"))

    assert await run_with(env, calls, drive) == "failed"
    assert calls.names.count("voice") == 3 and "write" not in calls.names
    assert [(mark.status, mark.failure_code) for mark in calls.marks] == [
        ("failed", "narration_failed")
    ]


# --- Final review fixes (C1, I3, I4) ---


@pytest.mark.asyncio
async def test_a_workflow_cancelled_from_temporal_still_closes_its_narration(
    env: WorkflowEnvironment,
) -> None:
    calls = Calls()

    async def drive(handle):  # type: ignore[no-untyped-def]
        await wait_scripted(calls)
        await handle.cancel()

    with pytest.raises(Exception):  # noqa: B017 - the cancelled result itself raises
        await run_with(env, calls, drive)
    assert [(mark.status, mark.failure_code) for mark in calls.marks] == [("cancelled", None)]


@pytest.mark.asyncio
async def test_a_re_voice_voices_one_beat_then_writes_the_draft(env: WorkflowEnvironment) -> None:
    calls = Calls()
    activities = calls.activities()
    async with Worker(
        env.client,
        task_queue="main",
        workflows=[NarrationRevoiceWorkflow],
        activities=activities[:-1],
    ):
        result = await env.client.execute_workflow(
            NarrationRevoiceWorkflow.run,
            NarrationRevoiceInput(project_id="project_001", document_id="edoc_1", beat="main"),
            id="narration-revoice/edoc_1/main/1",
            task_queue="main",
        )
    assert result == "completed"
    assert calls.names == ["revoice:main", "write:keep_sfx"]


@pytest.mark.asyncio
async def test_a_run_from_before_the_queue_rename_finishes_and_replays(
    env: WorkflowEnvironment,
) -> None:
    """Such a run lives on the old queue, and its history names the old queues. The worker must
    still serve it, and the new code must not call that history non-deterministic."""
    calls = Calls()
    transcribe, voice, write, revoice, mark, faces, pictures, script = calls.activities()
    narration = SimpleNamespace(
        transcribe=transcribe,
        voice=voice,
        write_draft=write,
        revoice=revoice,
        mark=mark,
        faces=faces,
        pictures=pictures,
        write_script=script,
    )
    old_queue = old_queue_name(TASK_QUEUE)
    async with (
        build_source_investigation_worker(
            env.client,
            Settings(ADRIE_CONTROL_PLANE_API_KEY="k"),
            reports=object(),  # type: ignore[arg-type]
            media=object(),  # type: ignore[arg-type]
            narration=narration,
            task_queue=old_queue,
        ),
        Worker(env.client, task_queue=PROMPT_PROPOSAL_TASK_QUEUE, activities=[script]),
    ):
        handle = await env.client.start_workflow(
            NarrationWorkflow.run, STEP, id="narration/edoc_1/9", task_queue=old_queue
        )
        await wait_scripted(calls)
        await handle.signal(NarrationWorkflow.decide, NarrationDecision(decision="approve"))
        assert await handle.result() == "completed"
        history = (await handle.fetch_history()).to_json()

    assert '"thoth-control-plane"' in history
    assert '"adrie-prompt-proposals"' in history
    recorded = history.replace("adrie-prompt-proposals", "thoth-prompt-proposals")
    await Replayer(
        workflows=[NarrationWorkflow], data_converter=pydantic_data_converter
    ).replay_workflow(WorkflowHistory.from_json(handle.id, recorded))


async def _approve(calls: Calls, handle) -> None:  # type: ignore[no-untyped-def]
    await wait_scripted(calls)
    await handle.signal(NarrationWorkflow.decide, NarrationDecision(decision="approve"))


@pytest.mark.asyncio
@pytest.mark.parametrize("broken", ["faces_fail", "pictures_fail"])
async def test_a_story_without_its_people_is_still_narrated(
    env: WorkflowEnvironment, broken: str
) -> None:
    calls = Calls()
    setattr(calls, broken, True)

    assert await run_with(env, calls, lambda handle: _approve(calls, handle)) == "completed"
    assert calls.names == ["transcribe", "script", "voice", "pictures", "write"]
    assert calls.marks == []


@pytest.mark.asyncio
async def test_nothing_waits_for_the_faces(env: WorkflowEnvironment) -> None:
    calls = Calls()
    calls.faces_wait = asyncio.Event()

    assert await run_with(env, calls, lambda handle: _approve(calls, handle)) == "completed"
    assert calls.names == ["transcribe", "script", "voice", "pictures", "write"]


@pytest.mark.asyncio
async def test_a_cancel_does_not_wait_for_the_faces(env: WorkflowEnvironment) -> None:
    calls = Calls()
    calls.faces_wait = asyncio.Event()

    async def drive(handle) -> None:  # type: ignore[no-untyped-def]
        await wait_scripted(calls)
        await asyncio.wait_for(calls.faces_started.wait(), 10)
        await handle.signal(NarrationWorkflow.cancel)

    assert await run_with(env, calls, drive) == "cancelled"
    assert [mark.status for mark in calls.marks] == ["cancelled"]


@pytest.mark.asyncio
async def test_a_narration_from_before_the_people_still_replays(env: WorkflowEnvironment) -> None:
    """One waiting for its approval while the worker is updated has neither step in its history."""
    calls = Calls()
    kept: list[str] = []

    async def drive(handle):  # type: ignore[no-untyped-def]
        await _approve(calls, handle)
        await handle.result()
        kept.append((await handle.fetch_history()).to_json())

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr("temporalio.workflow.patched", lambda _id: False)
        assert await run_with(env, calls, drive) == "completed"
    assert calls.names == ["transcribe", "script", "voice", "write"]
    await Replayer(
        workflows=[NarrationWorkflow], data_converter=pydantic_data_converter
    ).replay_workflow(WorkflowHistory.from_json("narration/edoc_1/1", kept[0]))
