"""The caption reader: whether a searched clip tells the card's own event (spec 2026-12-30)."""

from __future__ import annotations

from typing import Any

import pytest

from adrie_control_plane.assembly.adapters.planner_model import PlannerUnavailable
from adrie_control_plane.footage.caption_reader import QUESTION, CaptionReader, told
from adrie_control_plane.footage.context import CardPerson, ContextCard

CARD = ContextCard(
    people=[CardPerson(name="AB", role="terduga pelaku")],
    event="Bus Biru Laut menabrak warung",
    place="Kemang",
    when="12 Oktober 2026",
    related=[  # type: ignore[list-item]
        {"kind": "alike", "event": "Lain", "query": "viral", "shares": ["Biru Laut", "bus biru"]}
    ],
)


def _answer(label: str, shared: str = "", **more: Any) -> dict[str, Any]:
    return {"label": label, "shared": shared, "same_kind": None, **more}


@pytest.mark.parametrize(
    ("answer", "caption", "expected"),
    [
        # A detail few other incidents have.
        (_answer("story", "Bu Tini"), "Rumah makan Bu Tini hancur", "story"),
        # The model copied only the company, the vehicle, the kind of case or general words.
        (_answer("story", "Biru Laut"), "Kecelakaan bus Biru Laut", "other"),
        (_answer("story", "bus Biru Laut, kecelakaan"), "Kecelakaan bus Biru Laut", "other"),
        (_answer("story"), "Viral! Bus Biru Laut", "other"),
        (_answer("story", "penumpang"), "Penumpang bus Biru Laut", "other"),
        (_answer("story", "diduga"), "Bus Biru Laut diduga ugal", "other"),
        (_answer("story", "tergelincir"), "Bus Biru Laut menabrak", "other"),
        # The place stands in the caption and in the card, whatever the model copied.
        (_answer("story", "Biru Laut"), "Bus Biru Laut di Kemang", "story"),
        (_answer("same_people"), "AB saat liburan", "story"),
        (_answer("other_incident", same_kind=True), "Bus Biru Laut di Solo", "alike"),
        (_answer("other_incident", same_kind=False), "Bus Biru Laut di Solo", "other"),
        (_answer("other_incident", same_kind="true"), "Bus Biru Laut di Solo", "other"),
        (_answer("neither", "warung"), "Tips naik bus di Kemang", "other"),
        ({}, "Bus Biru Laut di Kemang", None),
        (_answer("maybe"), "Bus Biru Laut di Kemang", None),
    ],
)
def test_what_an_answer_makes_of_a_clip(
    answer: dict[str, Any], caption: str, expected: str | None
) -> None:
    assert told(answer, caption, CARD) == expected


class _Model:
    def __init__(self, answer: dict[str, Any] | None) -> None:
        self.given, self.calls = answer, []

    async def answer(self, content: list[dict[str, Any]], system: str) -> dict[str, Any]:
        self.calls.append((content, system))
        if self.given is None:
            raise PlannerUnavailable()
        return self.given


async def test_the_reader_asks_what_the_exam_asked() -> None:
    model = _Model(_answer("story", "warung"))
    assert await CaptionReader(model).read("Bus menabrak warung", CARD) == "story"
    ((content, system),) = model.calls
    assert system == QUESTION
    assert content == [
        {
            "type": "text",
            "text": "STORY\nevent: Bus Biru Laut menabrak warung\nplace: Kemang\n"
            "when: 12 Oktober 2026\npeople: AB (terduga pelaku)\n"
            "company or group: Biru Laut, bus biru\n\nCAPTION\nBus menabrak warung",
        }
    ]


async def test_a_card_with_gaps_is_asked_with_dashes() -> None:
    model = _Model(_answer("neither"))
    bare = CARD.model_copy(update={"people": [CardPerson(role="korban")], "place": "", "when": ""})
    await CaptionReader(model).read("x", bare)
    text = model.calls[0][0][0]["text"]
    assert "\nplace: -\nwhen: -\ncompany or group: Biru Laut" in text and "people:" not in text


async def test_no_answer_is_told_apart_from_another_subject() -> None:
    assert await CaptionReader(_Model(None)).read("x", CARD) is None
