"""A draft's narration as one durable workflow, and one beat's re-voice (spec 2026-10-31, 4).

transcribe -> write the script -> wait for the operator -> voice -> write the draft. Nothing is
voiced before an approval; a rejection writes the script again with the operator's note, and a
cancel at any point spends nothing further. The script step runs on the prompt queue, where the
provider credentials are.
"""

from __future__ import annotations

import asyncio
from datetime import timedelta

from temporalio import workflow
from temporalio.common import RetryPolicy
from temporalio.exceptions import ActivityError

with workflow.unsafe.imports_passed_through():
    from adrie_control_plane.domain.narration import (
        NarrationDecision,
        NarrationMark,
        NarrationRevoiceInput,
        NarrationScriptInput,
        NarrationStepInput,
        NarrationStepResult,
        NarrationWriteInput,
    )
    from adrie_control_plane.workflows.prompt_proposal import PROMPT_PROPOSAL_TASK_QUEUE

#: Per step: (activity name, timeout, attempts). The script makes one provider call per try.
_STEPS = {
    "narration_transcribe": (timedelta(minutes=15), 3),
    "narration_write_script": (timedelta(minutes=5), 1),
    "narration_voice": (timedelta(minutes=10), 3),
    "narration_pictures": (timedelta(minutes=5), 1),
    "narration_write_draft": (timedelta(minutes=5), 3),
    "narration_revoice": (timedelta(minutes=5), 3),
}


#: Narrations started before the people of a story were shown (spec 2026-12-31).
PEOPLE_PATCH = "narration-people"


async def _step(name: str, argument: object, *, queue: str | None = None) -> NarrationStepResult:
    timeout, attempts = _STEPS[name]
    return await workflow.execute_activity(
        name,
        argument,
        result_type=NarrationStepResult,
        start_to_close_timeout=timeout,
        retry_policy=RetryPolicy(maximum_attempts=attempts),
        task_queue=queue,
    )


async def _faces(step: NarrationStepInput) -> None:
    """The faces for the script card, read while the script is written. Nothing waits for them,
    and a story without them is narrated as before."""
    try:
        await workflow.execute_activity(
            "narration_faces",
            step,
            result_type=NarrationStepResult,
            start_to_close_timeout=timedelta(minutes=15),
            heartbeat_timeout=timedelta(minutes=5),
            retry_policy=RetryPolicy(maximum_attempts=2),
        )
    except (ActivityError, asyncio.CancelledError):
        workflow.logger.warning("narration goes on without faces")


async def _mark(document_id: str, status: str, code: str | None = None) -> None:
    await workflow.execute_activity(
        "narration_mark",
        NarrationMark(
            document_id=document_id,
            status=status,  # type: ignore[arg-type]
            failure_code=code,
            workflow_id=workflow.info().workflow_id,
        ),
        start_to_close_timeout=timedelta(seconds=30),
        retry_policy=RetryPolicy(maximum_attempts=5),
    )


@workflow.defn
class NarrationWorkflow:
    def __init__(self) -> None:
        self._awaiting = False
        self._decision: NarrationDecision | None = None
        self._cancel = False

    @workflow.run
    async def run(self, step: NarrationStepInput) -> str:
        try:
            return await self._narrate(step)
        except ActivityError:
            await _mark(step.document_id, "failed", "narration_failed")
            return "failed"
        except asyncio.CancelledError:
            # Cancelled from Temporal itself: still close the row, or the draft stays locked.
            await _mark(step.document_id, "cancelled")
            raise

    async def _narrate(self, step: NarrationStepInput) -> str:
        if (await _step("narration_transcribe", step)).code:
            return "failed"
        if not workflow.patched(PEOPLE_PATCH):
            return await self._write(step, None)
        faces = asyncio.create_task(_faces(step))
        try:
            return await self._write(step, faces)
        finally:
            faces.cancel()

    async def _write(self, step: NarrationStepInput, faces: asyncio.Task[None] | None) -> str:
        note: str | None = None
        while True:
            if self._cancel:
                return await self._cancelled(step)
            script = await _step(
                "narration_write_script",
                NarrationScriptInput(**step.model_dump(), note=note),
                queue=PROMPT_PROPOSAL_TASK_QUEUE,
            )
            if script.code:
                return "failed"
            self._decision, self._awaiting = None, True
            await workflow.wait_condition(lambda: self._cancel or self._decision is not None)
            self._awaiting = False
            if self._cancel:
                return await self._cancelled(step)
            assert self._decision is not None
            if self._decision.decision == "approve":
                break
            note = self._decision.note
        if faces is not None:
            faces.cancel()  # a choice was made without them; the voice must not wait
        if (await _step("narration_voice", step)).code:
            return "failed"
        if self._cancel:
            return await self._cancelled(step)
        if faces is not None:
            try:
                await _step("narration_pictures", step)
            except ActivityError:
                workflow.logger.warning("narration goes on without pictures of its people")
        await _step("narration_write_draft", NarrationWriteInput(**step.model_dump()))
        return "completed"

    async def _cancelled(self, step: NarrationStepInput) -> str:
        await _mark(step.document_id, "cancelled")
        return "cancelled"

    @workflow.signal
    def decide(self, decision: NarrationDecision) -> None:
        # Only the first decision on a waiting script counts; a late or repeated one is ignored.
        if self._awaiting and self._decision is None:
            self._decision = decision

    @workflow.signal
    def cancel(self) -> None:
        self._cancel = True


@workflow.defn
class NarrationRevoiceWorkflow:
    @workflow.run
    async def run(self, step: NarrationRevoiceInput) -> str:
        draft = NarrationWriteInput(
            project_id=step.project_id, document_id=step.document_id, place_sfx=False
        )
        try:
            result = await _step("narration_revoice", step)
            if result.code:
                await _mark(step.document_id, "completed", result.code)
                return "failed"
            await _step("narration_write_draft", draft)
        except (ActivityError, asyncio.CancelledError):
            # The draft keeps its earlier narration; only this beat stays out of date.
            await _mark(step.document_id, "completed", "revoice_failed")
            return "failed"
        return "completed"
