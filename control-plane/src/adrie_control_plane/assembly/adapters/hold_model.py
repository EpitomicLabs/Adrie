"""Which narration phrases keep the picture before them: one text-only question per draft."""

from __future__ import annotations

from collections.abc import Sequence

from adrie_control_plane.assembly.adapters.planner_model import PlannerModel, PlannerUnavailable

#: Word for word the question that passed the blind test (2026-12-30): 137 of 155 phrases right,
#: 2 of 53 new ones held. The same rule inside the picture planner's own prompt got 39 of 70.
HOLD_PROMPT = """\
You decide for an Indonesian short news video, phrase by phrase, whether the picture of the \
phrase just before may stay on screen or a new picture is needed. The phrases of one part of the \
narration follow in spoken order. They are cut by length, often in the middle of a sentence.

For every phrase but the first, compare it with the phrase just before it:
- "same": it goes on about what the phrase just before it is about. It finishes that sentence, \
or says more about the same person, act, place, thing or quoted text. The same picture would \
still fit.
- "new": it brings something new to see: another person, act, place, thing or time, the next \
item of a list, a turn in the story ("tapi", "ternyata"), or the start of what somebody says or \
feels ("ada yang bilang", "dia bilang").
A phrase that starts a new sentence is "same" only when nobody and nothing else has come in. \
When both answers fit, choose "new".

Return JSON only: {"phrases": [{"id": 12, "about": "<at most 6 words: what this phrase is \
about>", "label": "same"}]}
Give every phrase after the first exactly once, in order."""


class HoldModel:
    def __init__(self, model: PlannerModel) -> None:
        self._model = model

    async def ask(self, parts: Sequence[tuple[str, Sequence[str]]]) -> list[list[bool]]:
        """Per part (its name and its phrases in spoken order), whether each phrase keeps the
        picture of the one before it. A part's first phrase never does. An answer that leaves a
        phrase out, or says both, is no answer: it would be kept and never asked again."""
        if all(len(phrases) < 2 for _, phrases in parts):
            return [[False] * len(phrases) for _, phrases in parts]
        blocks: list[str] = []
        firsts: list[int] = []
        number = 0
        for name, phrases in parts:
            firsts.append(number + 1)
            lines = [f"PART {name}"]
            for index, text in enumerate(phrases):
                number += 1
                lines.append(f"{number}{'' if index else ' (first)'}: {text}")
            blocks.append("\n".join(lines))
        raw = await self._model.answer([{"type": "text", "text": "\n\n".join(blocks)}], HOLD_PROMPT)
        said: dict[str, set[str]] = {}
        for item in raw.get("phrases") or []:
            if isinstance(item, dict):
                said.setdefault(str(item.get("id")), set()).add(str(item.get("label")))
        asked = {str(n) for n in range(1, number + 1)} - {str(first) for first in firsts}
        if any(said.get(n) not in ({"same"}, {"new"}) for n in asked):
            raise PlannerUnavailable()
        return [
            [index > 0 and said[str(first + index)] == {"same"} for index, _ in enumerate(phrases)]
            for first, (_, phrases) in zip(firsts, parts, strict=True)
        ]
