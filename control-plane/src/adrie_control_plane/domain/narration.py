"""Auto-draft narration: the preset, the script, its state and the voice estimate.

Spec 2026-10-31 (auto-draft, the narrated draft). Every value the Rust engine hard-coded is a
preset field with the Rust value as its default.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Annotated, Literal, TypeAlias

from pydantic import Field, model_validator

from adrie_control_plane.domain.edit_document_v2 import AssetRef
from adrie_control_plane.domain.models import StrictModel
from adrie_control_plane.domain.people import PeopleChoice
from adrie_control_plane.voice.audio_tags import (
    AUDIO_TAG_RE,
    strip_audio_tags,
    supports_audio_tags,
)
from adrie_control_plane.voice.ports import WordTiming

BeatId: TypeAlias = Literal["hook", "main", "evidence", "reactions", "footage", "outro"]
BEAT_ORDER: tuple[BeatId, ...] = ("hook", "main", "evidence", "reactions", "footage", "outro")

NarrationStatus: TypeAlias = Literal[
    "transcribing",
    "scripting",
    "awaiting_approval",
    "voicing",
    "writing",
    "completed",
    "failed",
    "cancelled",
]
#: Reading faces takes minutes, and an approval, a cancel or another story's run must not wait
#: for it: it has a queue of its own.
NARRATION_FACES_TASK_QUEUE = "adrie-narration-faces"
#: The operator can still choose a face.
BEFORE_VOICE: frozenset[str] = frozenset({"transcribing", "scripting", "awaiting_approval"})
#: A narration in one of these states owns the draft: Studio edits wait for it.
ACTIVE_STATUSES: frozenset[str] = frozenset(
    {"transcribing", "scripting", "awaiting_approval", "voicing", "writing"}
)

Level = Annotated[float, Field(ge=0.0, le=1.0)]
ScriptText = Annotated[str, Field(min_length=1, max_length=2000)]


class NarrationPreset(StrictModel):
    """A project's narration settings; the defaults are the Rust `config.toml` values."""

    language: Annotated[str, Field(min_length=2, max_length=8)] = "id"
    target_seconds: Annotated[int, Field(ge=10, le=180)] = 45
    words_per_second: Annotated[float, Field(gt=0.5, le=6.0)] = 3.0
    voice_provider: Literal["elevenlabs"] = "elevenlabs"
    voice_id: Annotated[str, Field(min_length=1, max_length=200)] = "plgKUYgnlZ1DCNh54DwJ"
    voice_model: Annotated[str, Field(min_length=1, max_length=200)] = "eleven_v4"
    duck_volume: Level = 0.12
    leak_volume: Level = 0.45
    lead_in_seconds: Annotated[float, Field(ge=0.0, le=10.0)] = 1.6
    max_sfx_cues: Annotated[int, Field(ge=0, le=10)] = 3


class ScriptBeat(StrictModel):
    beat: BeatId
    text: ScriptText
    #: A style's short card line for the beat, shown on a white card, never voiced (2026-11-10).
    card_line: Annotated[str, Field(max_length=80)] | None = Field(
        default_factory=lambda: None, exclude_if=lambda line: line is None
    )


class SfxCue(StrictModel):
    sfx_id: Annotated[str, Field(min_length=1, max_length=120)]
    beat: BeatId
    moment: Annotated[str, Field(min_length=1, max_length=60)]
    #: The word of the beat's text the effect lands on; none means the beat's start.
    word_index: Annotated[int, Field(ge=0)] | None = None


#: Three lines of the spoken title hold this many characters; the writer is asked for 55.
OPENING_MAX = 72
OpeningText = Annotated[str, Field(min_length=1, max_length=OPENING_MAX)]


class OpeningChoice(StrictModel):
    """One opening sentence offered at approval, with the source's own words behind it."""

    text: OpeningText
    accent: Annotated[str, Field(max_length=40)] | None = None
    basis: Annotated[list[Annotated[str, Field(max_length=200)]], Field(max_length=6)] = Field(
        default_factory=list
    )
    #: False when the check could not run: the sentence is as the writer left it.
    checked: bool = Field(default_factory=lambda: False)


class NarrationScript(StrictModel):
    beats: Annotated[list[ScriptBeat], Field(min_length=1, max_length=len(BEAT_ORDER))]
    sfx_cues: Annotated[list[SfxCue], Field(max_length=10)] = Field(default_factory=list)
    #: A short headline for the top of the video, from the same facts (operator, 2026-11-12).
    headline: Annotated[str, Field(max_length=80)] | None = Field(
        default=None, exclude_if=lambda line: line is None
    )
    #: The first sentence of the first beat when the style shows it as the title (spec
    #: 2026-12-29). The beat's text holds it too, so the voice and the title cannot differ.
    opening: OpeningText | None = Field(default=None, exclude_if=lambda line: line is None)
    #: The one word of the opening that carries the weight.
    accent: Annotated[str, Field(max_length=40)] | None = Field(
        default=None, exclude_if=lambda word: word is None
    )
    opening_choices: Annotated[list[OpeningChoice], Field(max_length=3)] = Field(
        default_factory=list, exclude_if=lambda choices: not choices
    )
    disputed: Annotated[list[Annotated[str, Field(max_length=80)]], Field(max_length=3)] = Field(
        default_factory=list, exclude_if=lambda pairs: not pairs
    )
    #: The script speaks of an accusation: the opening is worth a careful read.
    accusation: bool = Field(default_factory=lambda: False, exclude_if=lambda told: not told)

    @model_validator(mode="after")
    def beats_in_story_order(self) -> NarrationScript:
        positions = [BEAT_ORDER.index(beat.beat) for beat in self.beats]
        if positions != sorted(set(positions)):
            raise ValueError("script beats must be unique and in story order")
        return self


def folded(text: str) -> str:
    """The sentence's words alone, for comparing what is said with what is shown."""
    return " ".join(re.findall(r"\w+", strip_audio_tags(text).casefold()))


#: A dot after one of these ends no sentence.
_SHORT_FORM = re.compile(
    r"\b(?:dr|drs|dra|ir|prof|hj?|rp|pt|cv|no|jl|st|tn|ny|mr|mrs|ms)\.$", re.IGNORECASE
)
_CLOSING = "\"'\u201d\u2019)"
_SENTENCE_END = re.compile(rf"[.!?\u2026]+[{_CLOSING}]*(?=\s)")


def first_sentence(text: str) -> str | None:
    """The spoken first sentence of a beat, when it is short enough to be the title."""
    sentence = spoken = strip_audio_tags(text).strip()
    for end in _SENTENCE_END.finditer(spoken):
        goes_on = spoken[end.end() :].lstrip()[:1].islower() and end.group().strip("!?")
        if not goes_on and not _SHORT_FORM.search(spoken[: end.end()]):
            sentence = spoken[: end.end()]
            break
    sentence = re.sub(r"(?<!\.)\.$", "", sentence).strip()
    return sentence if folded(sentence) and len(sentence) <= OPENING_MAX else None


def after_sentence(text: str, sentence: str) -> str:
    """`text` without this sentence at its start, compared word by word; else `text` itself."""
    words = folded(sentence).split()
    if not words:
        return text
    between = rf"(?:{AUDIO_TAG_RE.pattern}|[^\w\[])*"
    said = re.match(
        between + between.join(map(re.escape, words)) + r"(\s*[^\w\s\[]*)(?=\s|\[|$)",
        text,
        re.IGNORECASE,
    )
    if said is None or not (said.end() == len(text) or re.search(r"[.!?\u2026]", said.group(1))):
        return text
    return text[said.end() :].strip()


def _said(opening: str) -> str:
    return opening if re.search(rf"[.!?\u2026][{_CLOSING}]*$", opening) else f"{opening}."


def without_sentence(script: NarrationScript, sentence: str) -> NarrationScript:
    """`script` without this sentence at its start; the same script when nothing else is said."""
    first = script.beats[0]
    rest = after_sentence(first.text.strip(), sentence)
    if not rest or rest == first.text.strip():
        return script
    gone = len(strip_audio_tags(first.text).split()) - len(strip_audio_tags(rest).split())
    return script.model_copy(
        update={
            "beats": [first.model_copy(update={"text": rest}), *script.beats[1:]],
            "sfx_cues": [
                cue.model_copy(update={"word_index": max(cue.word_index - gone, 0)})
                if cue.beat == first.beat and cue.word_index is not None
                else cue
                for cue in script.sfx_cues
            ],
        }
    )


def with_opening(
    script: NarrationScript, opening: str, accent: str | None = None
) -> NarrationScript:
    """`script` opening on this sentence, which is also its title: it replaces the opening the
    first beat had, and a beat that already starts with it does not say it twice."""
    opening = re.sub(r"(?<!\.)\.$", "", " ".join(opening.split()))
    first = script.beats[0]
    rest = after_sentence(first.text.strip(), script.opening or "")
    rest = after_sentence(rest, opening)
    before = len(strip_audio_tags(first.text).split()) - len(strip_audio_tags(rest).split())
    shift = len(opening.split()) - before
    text = f"{_said(opening)} {rest}".strip()
    words = {folded(word) for word in opening.split()}
    return script.model_copy(
        update={
            "beats": [first.model_copy(update={"text": text}), *script.beats[1:]],
            # A cue's word is counted in the beat's text, which just changed length.
            "sfx_cues": [
                cue.model_copy(update={"word_index": max(cue.word_index + shift, 0)})
                if cue.beat == first.beat and cue.word_index is not None
                else cue
                for cue in script.sfx_cues
            ],
            "headline": opening,
            "opening": opening,
            "accent": accent if accent and folded(accent) in words else None,
        }
    )


class TranscriptSegment(StrictModel):
    """What was said in the main video; captions are timed by the voice, not by this."""

    text: str
    start_seconds: Annotated[float, Field(ge=0.0)]
    end_seconds: Annotated[float, Field(ge=0.0)]


class SfxEntry(StrictModel):
    """One sound effect in the shared library; `labels` holds its catalog row."""

    sfx_id: Annotated[str, Field(min_length=1, max_length=120)]
    file_name: Annotated[str, Field(min_length=1, max_length=200)]
    location: Annotated[str, Field(min_length=1, max_length=500)]
    checksum: Annotated[str, Field(min_length=1, max_length=100)]
    duration_seconds: Annotated[float, Field(gt=0.0)]
    labels: dict[str, object] = Field(default_factory=dict)


class VoiceEstimate(StrictModel):
    characters: Annotated[int, Field(ge=0)]
    provider: str
    voice_id: str
    #: None when no price is set (prices stay unset until billing go-live).
    usd: float | None = None
    #: The model the characters were counted for (tags count on Eleven v4 only); None on
    #: estimates stored before 2026-11-24, which were all counted without tags.
    voice_model: str | None = None


class NarrationState(StrictModel):
    document_id: str
    workflow_id: str
    status: NarrationStatus
    script: NarrationScript | None = None
    estimate: VoiceEstimate | None = None
    #: Per beat, script tokens the evidence does not contain; shown, never a refusal.
    unsupported: dict[BeatId, list[str]] = Field(default_factory=dict)
    stale_beats: list[BeatId] = Field(default_factory=list)
    failure_code: str | None = None
    #: A styled draft's beats with hand edits since the last write: a re-voice only stretches
    #: them. Computed on read, never stored (operator, 2026-11-10).
    edited_beats: list[BeatId] = Field(default_factory=list)
    #: Which face belongs to each name a waiting script says (spec 2026-12-31).
    people: PeopleChoice | None = Field(default=None, exclude_if=lambda choice: choice is None)


def estimate_voice(
    script: NarrationScript,
    preset: NarrationPreset,
    prices: Mapping[tuple[str, str, str], float],
) -> VoiceEstimate:
    """The characters TTS will bill, priced the way `metering.estimate` prices a key."""
    # Eleven v4 is sent (and bills) the audio tags; an older model gets the spoken words only.
    tagged = supports_audio_tags(preset.voice_model)
    characters = sum(
        len(beat.text if tagged else strip_audio_tags(beat.text)) for beat in script.beats
    )
    # The adapter meters `<provider>/<model>` (voice/adapters/elevenlabs.py), so price that key.
    price = prices.get(
        ("provider_call", f"{preset.voice_provider}/{preset.voice_model}", "character")
    )
    if price is None:
        price = prices.get(("provider_call", "*", "character"))
    return VoiceEstimate(
        characters=characters,
        provider=preset.voice_provider,
        voice_id=preset.voice_id,
        voice_model=preset.voice_model,
        usd=None if price is None else characters * price,
    )


class NarrationInProgress(RuntimeError):
    """The draft already has a narration that is not finished."""


class NarrationPresetConflict(RuntimeError):
    """The preset was saved by someone else since the given revision."""


class NarrationStoreUnavailable(RuntimeError):
    """The editor database could not be reached; nothing was written."""


class VoiceRef(StrictModel):
    """One beat's synthesized voice as stored: its asset and the word timings it came with."""

    beat: BeatId
    asset: AssetRef
    duration_seconds: Annotated[float, Field(gt=0.0)]
    words: list[WordTiming] = Field(default_factory=list)


class NarrationStepInput(StrictModel):
    project_id: str
    document_id: str


class NarrationScriptInput(NarrationStepInput):
    #: The operator's note on a rejected script, for the next attempt.
    note: Annotated[str, Field(max_length=500)] | None = None


class NarrationWriteInput(NarrationStepInput):
    #: A narration (first or recreated) places its approved script's SFX; a re-voice keeps
    #: the SFX the operator already arranged.
    place_sfx: bool = True


class NarrationRevoiceInput(NarrationStepInput):
    beat: BeatId


class NarrationStepResult(StrictModel):
    """None when the step succeeded; otherwise the safe failure code already recorded."""

    code: str | None = None


class StoredPreset(StrictModel):
    preset: NarrationPreset
    revision: Annotated[int, Field(ge=0)]


class NarrationDecision(StrictModel):
    decision: Literal["approve", "reject"]
    note: Annotated[str, Field(max_length=500)] | None = None
    #: The opening the person approved, when it is not the script's own.
    opening: OpeningText | None = Field(default=None, exclude_if=lambda line: line is None)
    #: The face the operator gave each name; a name left out shows nobody (spec 2026-12-31).
    people: dict[str, Annotated[int, Field(ge=0)]] = Field(
        default_factory=dict, exclude_if=lambda chosen: not chosen
    )


class NarrationMark(StrictModel):
    """A terminal state the workflow records itself (cancelled, or failed after retries)."""

    document_id: str
    #: `completed` closes a re-voice that could not finish; the draft keeps its narration.
    status: Literal["failed", "cancelled", "completed"]
    failure_code: str | None = None
    #: The workflow marking itself; a row since given to another narration is left alone.
    workflow_id: str | None = None
