"""The text-only question which phrases keep the picture before them (spec 2026-12-30)."""

from __future__ import annotations

import json
from typing import Any

import httpx
import pytest

from adrie_control_plane.assembly.adapters.hold_model import HOLD_PROMPT, HoldModel
from adrie_control_plane.assembly.adapters.planner_model import PlannerModel, PlannerUnavailable

PARTS = [("hook", ["Barang banyak dilarang?"]), ("main", ["Ada yang protes", "keras.", "Tapi"])]


def holder(*replies: Any) -> tuple[HoldModel, list[dict[str, Any]]]:
    bodies: list[dict[str, Any]] = []
    left = list(replies)

    def reply(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        said = left.pop(0)
        if isinstance(said, int):
            return httpx.Response(said)
        choice = {"finish_reason": "stop", "message": {"content": json.dumps({"phrases": said})}}
        return httpx.Response(200, json={"choices": [choice], "usage": {}})

    client = httpx.AsyncClient(transport=httpx.MockTransport(reply))
    return HoldModel(PlannerModel("key", "script/model", None, client=client)), bodies


async def test_the_narration_is_sent_as_text_and_the_same_phrases_are_held() -> None:
    model, bodies = holder(
        [{"id": 3, "label": "same"}, {"id": "4", "label": "new"}, {"id": 2, "label": "same"}]
    )
    # Phrase 2 opens its part: it has no phrase before it, whatever the model says.
    assert await model.ask(PARTS) == [[False], [False, True, False]]
    system, user = (m["content"] for m in bodies[0]["messages"])
    assert system == HOLD_PROMPT and bodies[0]["model"] == "script/model"
    assert user == [
        {
            "type": "text",
            "text": "PART hook\n1 (first): Barang banyak dilarang?\n\n"
            "PART main\n2 (first): Ada yang protes\n3: keras.\n4: Tapi",
        }
    ]


SAME3, NEW4 = {"id": 3, "label": "same"}, {"id": 4, "label": "new"}


async def test_what_the_answer_adds_to_the_asked_phrases_is_ignored() -> None:
    odd = [{"id": 99, "label": "same"}, {"id": None, "label": "same"}, "x", SAME3, NEW4]
    assert await holder(odd)[0].ask(PARTS) == [[False], [False, True, False]]


@pytest.mark.parametrize(
    "reply",
    [500, [], [SAME3], [SAME3, {"id": 4}], [SAME3, {"id": 4, "label": "?"}],
     [SAME3, NEW4, {"id": 3, "label": "new"}]],
)  # fmt: skip
async def test_a_failed_or_incomplete_answer_is_no_answer(reply: Any) -> None:
    """It would be stored as an answer and never asked again."""
    with pytest.raises(PlannerUnavailable):
        await holder(reply)[0].ask(PARTS)


async def test_parts_of_one_phrase_need_no_question() -> None:
    model, bodies = holder()
    assert await model.ask([("hook", ["Ini baru"])]) == [[False]] and bodies == []
