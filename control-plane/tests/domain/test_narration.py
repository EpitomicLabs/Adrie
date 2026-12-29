"""The narration preset, script and the voice estimate (spec 2026-10-31 auto-draft)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from adrie_control_plane.domain.narration import (
    BEAT_ORDER,
    NarrationDecision,
    NarrationPreset,
    NarrationScript,
    ScriptBeat,
    SfxCue,
    VoiceEstimate,
    estimate_voice,
    first_sentence,
    folded,
    with_opening,
)


def test_the_preset_defaults_are_the_rust_values() -> None:
    preset = NarrationPreset()
    assert preset.language == "id"
    assert (preset.target_seconds, preset.words_per_second) == (45, 3.0)
    assert (preset.voice_id, preset.voice_model) == (
        "plgKUYgnlZ1DCNh54DwJ",
        "eleven_v4",
    )
    assert (preset.duck_volume, preset.leak_volume, preset.lead_in_seconds) == (0.12, 0.45, 1.6)
    assert preset.max_sfx_cues == 3


def test_the_beats_follow_the_story_order() -> None:
    assert BEAT_ORDER == ("hook", "main", "evidence", "reactions", "footage", "outro")


@pytest.mark.parametrize(
    "beats",
    [
        [("main", "a"), ("main", "b")],
        [("main", "a"), ("hook", "b")],
    ],
)
def test_a_script_refuses_a_repeated_or_unordered_beat(beats: list[tuple[str, str]]) -> None:
    with pytest.raises(ValidationError):
        NarrationScript(
            beats=[ScriptBeat(beat=beat, text=text) for beat, text in beats],  # type: ignore[arg-type]
            sfx_cues=[],
        )


def test_the_estimate_counts_characters_and_prices_them_when_a_price_exists() -> None:
    script = NarrationScript(
        beats=[ScriptBeat(beat="hook", text="abcd"), ScriptBeat(beat="main", text="ef")],
        sfx_cues=[],
    )
    unpriced = estimate_voice(script, NarrationPreset(), {})
    assert (unpriced.characters, unpriced.usd) == (6, None)
    assert (unpriced.provider, unpriced.voice_id) == ("elevenlabs", "plgKUYgnlZ1DCNh54DwJ")

    priced = estimate_voice(
        script,
        NarrationPreset(),
        {("provider_call", "elevenlabs/eleven_v4", "character"): 0.0003},
    )
    assert priced.usd == pytest.approx(0.0018)

    wildcard = estimate_voice(
        script, NarrationPreset(), {("provider_call", "*", "character"): 0.001}
    )
    assert wildcard.usd == pytest.approx(0.006)


def test_estimate_voice_counts_tags_on_v4_and_strips_on_v2() -> None:
    """Eleven v4 bills the tags it reads; an older model is sent the spoken words only."""
    script = NarrationScript(
        beats=[ScriptBeat(beat="hook", text="[curious] Halo dunia!")], sfx_cues=[]
    )
    assert estimate_voice(script, NarrationPreset(voice_model="eleven_v4"), {}).characters == 21
    v2 = NarrationPreset(voice_model="eleven_multilingual_v2")
    assert estimate_voice(script, v2, {}).characters == 11


def test_the_estimate_names_the_model_it_counted_for() -> None:
    """The dashboard prices a re-voiced beat the way this estimate counted (tags or not)."""
    script = NarrationScript(beats=[ScriptBeat(beat="hook", text="Halo")], sfx_cues=[])
    v2 = NarrationPreset(voice_model="eleven_multilingual_v2")
    assert estimate_voice(script, v2, {}).voice_model == "eleven_multilingual_v2"
    assert VoiceEstimate(characters=1, provider="elevenlabs", voice_id="v").voice_model is None


def test_disputed_readings_are_optional_and_bounded() -> None:
    script = NarrationScript(beats=[ScriptBeat(beat="main", text="Halo")])
    assert script.disputed == [] and "disputed" not in script.model_dump()
    for invalid in [["A123 / A124"] * 4, ["x" * 81]]:
        with pytest.raises(ValidationError):
            NarrationScript(beats=script.beats, disputed=invalid)


def _opening_script(text: str = "Banyak yang protes.", index: int = 1) -> NarrationScript:
    return NarrationScript(
        beats=[
            ScriptBeat(beat="main", text=text),
            ScriptBeat(beat="outro", text="Menurut kamu gimana?"),
        ],
        sfx_cues=[SfxCue(sfx_id="whoosh", beat="main", moment="protes", word_index=index)],
    )


def test_the_opening_is_both_the_first_words_said_and_the_title() -> None:
    script = with_opening(_opening_script(), "Barang dagangan di KRL dilarang?", "dilarang")
    assert script.beats[0].text == "Barang dagangan di KRL dilarang? Banyak yang protes."
    assert script.opening == script.headline == "Barang dagangan di KRL dilarang?"
    assert script.accent == "dilarang"
    assert script.sfx_cues[0].word_index == 6  # still "yang", five words later


def test_another_opening_replaces_the_first_one() -> None:
    first = with_opening(_opening_script(), "Barang dagangan di KRL dilarang?", "dilarang")
    script = with_opening(first, "Penumpang KRL mengeluh.", "dilarang")
    assert script.beats[0].text == "Penumpang KRL mengeluh. Banyak yang protes."
    assert script.opening == "Penumpang KRL mengeluh"  # a title carries no full stop
    assert script.accent is None  # the word is not in this sentence
    assert script.sfx_cues[0].word_index == 4


def test_a_beat_that_repeats_the_opening_says_it_once() -> None:
    script = with_opening(
        _opening_script("[curious] Penumpang KRL mengeluh! Banyak yang protes.", 4),
        "Penumpang KRL mengeluh",
    )
    assert script.beats[0].text == "Penumpang KRL mengeluh. Banyak yang protes."
    assert script.sfx_cues[0].word_index == 4


@pytest.mark.parametrize(
    ("text", "sentence"),
    [
        ("[curious] Penumpang KRL mengeluh. Lalu?", "Penumpang KRL mengeluh"),
        (
            "Dapat 1,7 juta pengikut dalam 3.5 minggu? Wah.",
            "Dapat 1,7 juta pengikut dalam 3.5 minggu?",
        ),
        ("Tunggu... ternyata benar.", "Tunggu... ternyata benar"),
        ("a" * 73 + ". Lalu?", None),
        ("[curious]", None),
    ],
)
def test_the_first_sentence_of_a_beat(text: str, sentence: str | None) -> None:
    assert first_sentence(text) == sentence


def test_a_script_without_an_opening_is_stored_as_before() -> None:
    stored = _opening_script().model_dump(mode="json")
    assert set(stored) == {"beats", "sfx_cues"}


def test_a_plain_decision_holds_no_opening_an_older_worker_would_refuse() -> None:
    assert NarrationDecision(decision="approve").model_dump() == {
        "decision": "approve",
        "note": None,
    }


@pytest.mark.parametrize(
    ("text", "sentence"),
    [
        ("Dr. Budi mundur hari ini. Warga kaget.", "Dr. Budi mundur hari ini"),
        ("Rp. 10 juta hilang. Polisi turun tangan.", "Rp. 10 juta hilang"),
        (
            "Katanya gratis... tapi disuruh bayar. Warga protes.",
            "Katanya gratis... tapi disuruh bayar",
        ),
        ('Dia teriak "Dilarang!" Banyak yang protes.', 'Dia teriak "Dilarang!"'),
        ('"KRL penuh?" tanya warga. Petugas diam.', '"KRL penuh?" tanya warga'),
        ("KRL penuh? iya, penuh.", "KRL penuh?"),
    ],
)
def test_a_first_sentence_ends_where_the_sentence_does(text: str, sentence: str) -> None:
    assert first_sentence(text) == sentence
    script = NarrationScript(beats=[ScriptBeat(beat="main", text=text)], sfx_cues=[])
    # The beat already says it: nothing is said twice and nothing else is lost.
    assert folded(with_opening(script, sentence).beats[0].text) == folded(text)


def test_an_opening_leaves_the_words_and_the_tag_after_it() -> None:
    script = NarrationScript(
        beats=[ScriptBeat(beat="main", text="KRL penuh.[amused] Banyak yang protes. Warga kesal.")],
        sfx_cues=[SfxCue(sfx_id="whoosh", beat="main", moment="x", word_index=2)],
    )
    opened = with_opening(script, "KRL penuh")
    assert opened.beats[0].text == "KRL penuh. [amused] Banyak yang protes. Warga kesal."
    assert opened.sfx_cues[0].word_index == 2


def test_a_sentence_too_long_for_a_title_is_still_not_said_twice() -> None:
    long = "Kucing oren " + "yang terkenal " * 5 + "mencuri ikan"
    script = NarrationScript(beats=[ScriptBeat(beat="main", text=f"{long}. Heboh.")], sfx_cues=[])
    assert with_opening(script, long).beats[0].text == f"{long}. Heboh."
    assert with_opening(script, "Kucing oren").beats[0].text == f"Kucing oren. {long}. Heboh."
