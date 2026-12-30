"""The narration script: its prompt, the answer it must be, and the evidence check (Task 6)."""

from __future__ import annotations

import re
from typing import Any

import pytest

from adrie_control_plane.application.narration_script import (
    EVERYDAY,
    HEADLINE_MAX,
    ScriptFacts,
    ScriptInvalid,
    build_script_request,
    clean_opening,
    parse_script,
    supported_headline,
    unsupported_tokens,
)
from adrie_control_plane.domain.narration import (
    NarrationPreset,
    NarrationScript,
    ScriptBeat,
    SfxEntry,
    TranscriptSegment,
)
from adrie_control_plane.domain.prompts import ACCUSED_RULE


def test_disputed_numbers() -> None:
    from adrie_control_plane.application.narration_script import SlideFact, disputed_numbers

    def pairs(post: str, *photos: str) -> list[tuple[str, str]]:
        return disputed_numbers(
            ScriptFacts(
                title=post,
                slides=[SlideFact(label="photo", ocr_text=text) for text in photos],
            )
        )

    assert pairs("Taksi ZZ5570", "ZZ55470", "zz-55470") == [("ZZ5570", "ZZ55470")]
    assert pairs("X 4417 QZX", "x-4418 qzx") == [("X 4417 QZX", "x-4418 qzx")]
    assert pairs("ZZ5570 di jalan", "ZZ55470") == [("ZZ5570", "ZZ55470")]
    assert pairs("zz 5570", "ZZ55470") == [("zz 5570", "ZZ55470")]
    assert pairs("4417QZX", "4418qzx") == [("4417QZX", "4418qzx")]
    assert pairs("ZZ5570", "ZZ570") == [("ZZ5570", "ZZ570")]
    assert pairs("ZZ5570", "zz-5570 ZZ55470") == []
    assert pairs("ZZ5570", "ZZ55470", "zz5570") == []
    assert pairs("ZZ5570", "ZZ55271") == []
    assert pairs("CA12", "CA13") == []
    for post, photo in [
        ("20.02", "20.03"),
        ("2026", "2025"),
        ("Rp 1.500", "1.600"),
        ("1,7 juta", "1,8"),
        ("Rp1500", "Rp1600"),
        ("100 orang", "101 orang"),
        ("jam 20.02", "jam 20.03"),
        ("May 2026", "May 2025"),
        ("100 kg", "101 kg"),
        ("MAY 2026", "MAY 2025"),
        ("IDR 1000", "IDR 1001"),
        ("100kg", "101kg"),
        ("100pcs", "101pcs"),
        ("USD 2000", "USD 2001"),
        ("100USD", "101USD"),
        ("jam 20:02", "jam 20:03"),
        ("Rp1.500", "Rp1.600"),
    ]:
        assert pairs(post, photo) == []


def test_disputed_number_instructions() -> None:
    from adrie_control_plane.application.narration_script import SlideFact, _fact_lines

    facts = ScriptFacts(description="ZZ5570", slides=[SlideFact(label="1", ocr_text="ZZ55470")])
    assert "Post: ZZ5570. Photo: ZZ55470. Which is correct is unknown. Say neither number." in (
        _fact_lines(facts, [])
    )


FACTS = ScriptFacts(
    title="Kucing oren viral di pasar",
    description="Video kucing oren mencuri ikan https://example.com/x di Pasar Minggu",
    owner_handle="pecintakucing.id",
    platform="TikTok",
    figures=["Budi Santoso"],
    comments=["lucu banget 😂", "itu kucing saya!"],
)
TRANSCRIPT = [
    TranscriptSegment(text="Lihat itu, 3 ekor ikan diambil", start_seconds=0.0, end_seconds=2.0)
]
SFX = [
    SfxEntry(
        sfx_id="whoosh",
        file_name="whoosh.mp3",
        location="sfx/a.mp3",
        checksum="sha256:a",
        duration_seconds=1.0,
        labels={"description": "Swipe whoosh", "moments": ["comment_appear"]},
    )
]
BEATS = ["hook", "main", "reactions"]


def answer(**overrides: object) -> dict[str, object]:
    value: dict[str, object] = {
        "beats": [
            {"beat": "hook", "text": "Kucing ini bikin satu pasar heboh."},
            {"beat": "main", "text": "Tiga ekor ikan diambil dalam sekejap."},
            {"beat": "reactions", "text": "Warganet malah tertawa."},
        ],
        "sfx_cues": [
            {"sfx_id": "whoosh", "beat": "reactions", "moment": "comment_appear", "word_index": 0}
        ],
    }
    value.update(overrides)
    return value


def test_the_prompt_carries_the_facts_transcript_and_sfx_but_no_url() -> None:
    system, user = build_script_request(
        prompt="Tulis naskah.",
        beats=BEATS,  # type: ignore[arg-type]
        facts=FACTS,
        transcript=TRANSCRIPT,
        preset=NarrationPreset(),
        sfx=SFX,
        note="Hook kurang tajam",
    )
    assert system.startswith("Tulis naskah.") and '"beats"' in system
    for expected in (
        "Kucing oren viral",
        "Budi Santoso",
        "3 ekor ikan",
        "whoosh",
        "Hook kurang tajam",
        "135",
    ):
        assert expected in user
    assert "http" not in user
    assert "hook, main, reactions" in user


def test_a_first_script_is_asked_for_in_everyday_speech_and_a_rewrite_is_not() -> None:
    # Scripts took over the wording of company statements (operator, 2026-12-30). A rewrite
    # changes only what the note asks, so it is not told to restyle the rest.
    script = parse_script(answer(), beats=BEATS, preset=NarrationPreset(), sfx_ids={"whoosh"})  # type: ignore[arg-type]

    def system(note: str | None) -> str:
        return build_script_request(
            prompt="Tulis naskah.",
            beats=BEATS,  # type: ignore[arg-type]
            facts=FACTS,
            transcript=TRANSCRIPT,
            preset=NarrationPreset(),
            sfx=SFX,
            note=note,
            previous=script,
        )[0]

    first = system(None)
    assert EVERYDAY in first
    # The accusation rule comes after it, so a lighter tone never loosens it.
    assert first.index("Tulis naskah.") < first.index(EVERYDAY) < first.index(ACCUSED_RULE)
    assert EVERYDAY not in system("Ganti kata heboh")


def test_a_rewrite_shows_the_writer_the_script_the_note_is_about() -> None:
    script = parse_script(answer(), beats=BEATS, preset=NarrationPreset(), sfx_ids={"whoosh"})  # type: ignore[arg-type]

    def message(note: str | None) -> str:
        return build_script_request(
            prompt="Tulis naskah.",
            beats=BEATS,  # type: ignore[arg-type]
            facts=FACTS,
            transcript=TRANSCRIPT,
            preset=NarrationPreset(),
            sfx=SFX,
            note=note,
            previous=script,
        )[1]

    rewrite = message("Ganti kata heboh")
    for beat in script.beats:
        assert beat.text in rewrite
    # Its own length, never the preset's: a note is not a request for more words.
    assert "Change only what the note asks" in rewrite and "about 135 words" not in rewrite
    # A rejection without a note asks for another script, not for the same one again.
    assert script.beats[1].text not in message(None) and "about 135 words" in message(None)


def _user_message(beats: list[str]) -> str:
    _system, user = build_script_request(
        prompt="Tulis naskah.",
        beats=beats,  # type: ignore[arg-type]
        facts=FACTS,
        transcript=TRANSCRIPT,
        preset=NarrationPreset(),
        sfx=[],
    )
    return user


def test_each_requested_beat_says_what_is_on_screen() -> None:
    user = _user_message(["main", "reactions"])
    assert "- main: " in user and "- reactions: " in user
    # A beat this draft lacks is not described, so the model is not led to write about it.
    assert "- footage: " not in user and "- hook: " not in user


def test_comments_and_the_transcript_are_told_apart_by_who_said_them() -> None:
    user = _user_message(["main"])
    assert "Comments written by viewers, not said in the video:" in user
    assert "Machine transcript of the people in the video, may be misheard:" in user


def test_the_source_rules_hold_whatever_prompt_the_project_saved() -> None:
    system, _user = build_script_request(
        prompt="Prompt tersimpan.",
        beats=BEATS,  # type: ignore[arg-type]
        facts=FACTS,
        transcript=TRANSCRIPT,
        preset=NarrationPreset(),
        sfx=[],
    )
    assert system.startswith("Prompt tersimpan.")
    for rule in ("viewers", "handle", "misheard", "word for word"):
        assert rule in system


def test_the_model_is_not_given_the_account_so_the_voice_cannot_read_it() -> None:
    assert "pecintakucing" not in _user_message(["main"])


def test_the_attribution_verdict_is_not_offered_to_the_model() -> None:
    assert not hasattr(FACTS, "verdict")
    assert "Attribution" not in _user_message(["main"])


def test_a_handle_loses_its_at_sign_before_the_voice_reads_it() -> None:
    beats = [{"beat": "main", "text": "Kritik dari @syarieffaid (@warga.jogja) ini keras."}]
    script = parse_script(
        answer(beats=beats, sfx_cues=[]), beats=BEATS, preset=NarrationPreset(), sfx_ids=set()
    )  # type: ignore[arg-type]
    assert script.beats[0].text == "Kritik dari syarieffaid (warga.jogja) ini keras."


def test_a_valid_answer_becomes_a_script_in_story_order() -> None:
    shuffled = answer(beats=list(reversed(answer()["beats"])))  # type: ignore[arg-type]
    script = parse_script(shuffled, beats=BEATS, preset=NarrationPreset(), sfx_ids={"whoosh"})  # type: ignore[arg-type]
    assert [beat.beat for beat in script.beats] == BEATS
    assert script.sfx_cues[0].sfx_id == "whoosh"


@pytest.mark.parametrize(
    "bad",
    [
        "not json",
        answer(beats=[{"beat": "outro", "text": "Bukan beat draft ini."}]),
        answer(beats=[{"beat": "main", "text": ""}]),
        answer(beats=[{"beat": "main", "text": "kata " * 200}]),
    ],
    ids=[
        "not-an-object",
        "unknown-beat",
        "empty-text",
        "too-long",
    ],
)
def test_an_answer_the_draft_cannot_use_is_refused(bad: object) -> None:
    with pytest.raises(ScriptInvalid):
        parse_script(bad, beats=BEATS, preset=NarrationPreset(), sfx_ids={"whoosh"})  # type: ignore[arg-type]


def test_tokens_the_evidence_lacks_are_listed_per_beat() -> None:
    script = NarrationScript(
        beats=[
            ScriptBeat(
                beat="hook", text="Budi Santoso kaget. Ada 3 ikan dan 12 kucing di Pasar Minggu."
            ),
            ScriptBeat(beat="main", text="Kata @pecintakucing.id, Andi yang menolong."),
        ],
        sfx_cues=[],
    )
    found = unsupported_tokens(script, FACTS, TRANSCRIPT)
    assert found == {"hook": ["12"], "main": ["Andi"]}


def test_the_facts_come_from_the_materials_and_the_run_context() -> None:
    from adrie_control_plane.application.narration_script import facts_from_materials
    from adrie_control_plane.domain.studio_imports import (
        MaterialFigure,
        StudioMaterial,
        StudioMaterials,
    )

    materials = StudioMaterials(
        document_id="edoc_1",
        provenance_available=True,
        items=[
            StudioMaterial(
                item_id="main",
                role="main",
                label="Main",
                media_kind="video",
                disposition="attached",
                owner_handle="pecintakucing.id",
                platform="tiktok",
                verdict="original",
            ),
            # A card's label names its author: what the author wrote comes from the run.
            StudioMaterial(
                item_id="comment_card_000",
                role="comment_card",
                label="@andi",
                media_kind="image",
                disposition="attached",
            ),
        ],
        figures=[MaterialFigure(name="Budi Santoso", type="person", role="owner")],
    )

    facts = facts_from_materials(materials, ("Judul", "Deskripsi"), ["itu kucing saya!"])

    assert (facts.title, facts.description, facts.owner_handle, facts.platform) == (
        "Judul",
        "Deskripsi",
        "pecintakucing.id",
        "tiktok",
    )
    assert (facts.figures, facts.comments) == (["Budi Santoso"], ["itu kucing saya!"])


def test_a_stored_quote_reaches_the_script_without_emote_tokens() -> None:
    # Older runs stored comments raw; the voice must not read "[Terkekeh]" aloud.
    from adrie_control_plane.application.narration_script import facts_from_materials
    from adrie_control_plane.domain.studio_imports import StudioMaterials

    comments = ["kasihan [Terkekeh] warganya [Sedih]", "[Terkekeh][Tertawa]", "[2024] banjir lagi"]
    materials = StudioMaterials(document_id="edoc_1", provenance_available=True, items=[])

    assert facts_from_materials(materials, None, comments).comments == [
        "kasihan warganya",
        "[2024] banjir lagi",
    ]


def test_sound_effects_the_draft_cannot_use_are_dropped_not_fatal() -> None:
    """An optional SFX never costs the whole script (final review, minor 11 re-graded)."""
    cues = [
        {"sfx_id": "airhorn", "beat": "main", "moment": "x"},
        {"sfx_id": "whoosh", "beat": "footage", "moment": "x"},
    ] + [{"sfx_id": "whoosh", "beat": "main", "moment": "x"}] * 4
    script = parse_script(
        answer(sfx_cues=cues), beats=BEATS, preset=NarrationPreset(), sfx_ids={"whoosh"}
    )  # type: ignore[arg-type]
    assert [cue.sfx_id for cue in script.sfx_cues] == ["whoosh"] * 3


@pytest.mark.parametrize(
    "broken",
    [
        {"sfx_id": "whoosh", "beat": "main"},
        {"sfx_id": "whoosh", "beat": "main", "moment": ""},
        {"sfx_id": "whoosh", "beat": "main", "moment": "x", "word_index": "3"},
        {"sfx_id": "whoosh", "beat": "main", "moment": "x", "word_index": -1},
        {"sfx_id": "whoosh", "beat": "main", "moment": "x", "why": "extra field"},
    ],
)
def test_a_badly_written_cue_is_dropped_and_the_script_stands(broken: dict[str, object]) -> None:
    good = {"sfx_id": "whoosh", "beat": "main", "moment": "x"}
    script = parse_script(
        answer(sfx_cues=[broken, good]), beats=BEATS, preset=NarrationPreset(), sfx_ids={"whoosh"}
    )  # type: ignore[arg-type]
    assert [(cue.moment, cue.word_index) for cue in script.sfx_cues] == [("x", None)]


def test_a_long_reason_for_a_cue_keeps_the_cue() -> None:
    # The contract asks the model why it plays, and the stored field holds 60 characters.
    cue = {"sfx_id": "whoosh", "beat": "main", "moment": "y" * 200}
    script = parse_script(
        answer(sfx_cues=[cue]), beats=BEATS, preset=NarrationPreset(), sfx_ids={"whoosh"}
    )  # type: ignore[arg-type]
    assert [cue.moment for cue in script.sfx_cues] == ["y" * 60]


def test_an_empty_library_asks_for_no_sound_effects() -> None:
    _system, user = build_script_request(
        prompt="Tulis naskah.",
        beats=BEATS,
        facts=FACTS,
        transcript=TRANSCRIPT,  # type: ignore[arg-type]
        preset=NarrationPreset(),
        sfx=[],
    )
    assert "sfx_cues must be []" in user


def test_a_beat_the_model_leaves_empty_is_dropped_not_fatal() -> None:
    """Review Focus 2: an empty beat keeps its visuals and simply has no voice."""
    beats = [*answer()["beats"], {"beat": "main", "text": "   "}]  # type: ignore[misc]
    beats = [beats[0], {"beat": "main", "text": "  "}, beats[2]]
    script = parse_script(
        answer(beats=beats), beats=BEATS, preset=NarrationPreset(), sfx_ids={"whoosh"}
    )  # type: ignore[arg-type]
    assert [beat.beat for beat in script.beats] == ["hook", "reactions"]


# Style templates (spec 2026-11-10): a style may ask for one short card line per beat.
def _request(**changes: object) -> tuple[str, str]:
    return build_script_request(
        prompt="Tulis naskah.",
        beats=BEATS,  # type: ignore[arg-type]
        facts=FACTS,
        transcript=TRANSCRIPT,
        preset=NarrationPreset(),
        sfx=[],
        **changes,  # type: ignore[arg-type]
    )


def test_a_style_b_script_asks_for_card_lines() -> None:
    plain_system, plain_user = _request()
    system, user = _request(card_lines=True, card_line_max_words=6)
    assert "card_line" not in plain_system + plain_user
    assert "card_line" in system and "6 words" in user


def test_an_old_script_without_card_lines_still_parses() -> None:
    script = parse_script(
        answer(), beats=BEATS, preset=NarrationPreset(), sfx_ids={"whoosh"}, card_line_max_words=6
    )  # type: ignore[arg-type]
    assert all(beat.card_line is None for beat in script.beats)
    assert "card_line" not in script.model_dump()["beats"][0]


def test_a_card_line_is_kept_and_a_too_long_one_dropped() -> None:
    value = answer()
    value["beats"][0]["card_line"] = "Kok bisa ya?"  # type: ignore[index]
    value["beats"][1]["card_line"] = "satu dua tiga empat lima enam tujuh"  # type: ignore[index]
    script = parse_script(
        value, beats=BEATS, preset=NarrationPreset(), sfx_ids={"whoosh"}, card_line_max_words=6
    )  # type: ignore[arg-type]
    assert [beat.card_line for beat in script.beats] == ["Kok bisa ya?", None, None]


# A headline for the top of the video (operator, 2026-11-12): the raw caption ran past two lines.
def test_every_script_asks_for_a_short_headline() -> None:
    system, user = _request()
    assert '"headline"' in system
    assert f"at most {HEADLINE_MAX} characters" in user


def test_a_short_headline_is_kept_and_a_long_or_handled_one_dropped() -> None:
    def parsed(headline: object) -> str | None:
        return parse_script(
            answer(headline=headline), beats=BEATS, preset=NarrationPreset(), sfx_ids={"whoosh"}
        ).headline  # type: ignore[arg-type]

    assert parsed("  Kucing oren curi ikan di pasar  ") == "Kucing oren curi ikan di pasar"
    assert parsed("x" * (HEADLINE_MAX + 1)) is None
    assert parsed("@pecintakucing.id viral") is None
    assert parsed(None) is None
    assert (
        "headline"
        not in parse_script(
            answer(), beats=BEATS, preset=NarrationPreset(), sfx_ids={"whoosh"}
        ).model_dump()
    )  # type: ignore[arg-type]


def test_a_headline_naming_what_the_facts_lack_is_dropped() -> None:
    def kept(headline: str) -> str | None:
        script = parse_script(
            answer(headline=headline), beats=BEATS, preset=NarrationPreset(), sfx_ids={"whoosh"}
        )  # type: ignore[arg-type]
        return supported_headline(script, FACTS, TRANSCRIPT).headline

    assert kept("Kucing oren curi 3 ikan di Pasar Minggu") is not None
    assert kept("Kucing Joko curi 9 ikan") is None


def test_the_headline_asks_for_sentence_case_so_the_name_check_holds() -> None:
    # Side review, 2026-11-12: a Title Case headline reads every word as a name, and one word
    # the facts lack would drop the whole headline.
    _, user = _request()
    assert "sentence case" in user
    assert "capital only for the first word and for names" in user


def test_a_dropped_headline_is_logged_with_what_the_facts_lack(
    caplog: pytest.LogCaptureFixture,
) -> None:
    script = parse_script(
        answer(headline="Kucing Joko curi ikan"),
        beats=BEATS,
        preset=NarrationPreset(),
        sfx_ids={"whoosh"},
    )  # type: ignore[arg-type]
    with caplog.at_level("WARNING"):
        assert supported_headline(script, FACTS, TRANSCRIPT).headline is None
    assert "Joko" in caplog.text


# Footage talk (spec 2026-11-15, 9.5): what people say in the footage videos.

PODCAST_TALK = "Saiful bilang dia bawa pedang karena mau diundang ke podcast"


def _talk_facts() -> ScriptFacts:
    from adrie_control_plane.application.narration_script import FootageTalk

    return FACTS.model_copy(
        update={"footage_talk": [FootageTalk(label="YouTube video 1", text=PODCAST_TALK)]}
    )


def test_footage_talk_is_sent_with_its_source() -> None:
    _system, user = build_script_request(
        prompt="Tulis naskah.",
        beats=BEATS,  # type: ignore[arg-type]
        facts=_talk_facts(),
        transcript=TRANSCRIPT,
        preset=NarrationPreset(),
        sfx=[],
    )
    assert "What people say in other videos (auto-captions, may be misheard):" in user
    assert f"- from YouTube video 1: {PODCAST_TALK}" in user


def test_no_footage_talk_no_block() -> None:
    assert "other videos" not in _request()[1]


def test_the_system_prompt_says_to_attribute_footage_talk() -> None:
    system, _user = _request()
    assert "other videos" in system and "who said it and where" in system


def test_footage_talk_counts_as_evidence() -> None:
    script = NarrationScript(
        beats=[ScriptBeat(beat="main", text="Di podcast, Saiful mengaku membawa pedang.")],
        sfx_cues=[],
    )
    assert unsupported_tokens(script, FACTS, TRANSCRIPT) == {"main": ["Saiful"]}
    assert unsupported_tokens(script, _talk_facts(), TRANSCRIPT) == {}


def test_footage_said_becomes_footage_talk_in_the_facts() -> None:
    from adrie_control_plane.application.narration_script import facts_from_materials
    from adrie_control_plane.domain.studio_imports import (
        SpokenLine,
        StudioMaterial,
        StudioMaterials,
    )

    def item(item_id: str, role: str, said: list[SpokenLine]) -> StudioMaterial:
        return StudioMaterial(
            item_id=item_id,
            role=role,  # type: ignore[arg-type]
            label="Footage",
            media_kind="video",
            disposition="attached",
            platform="youtube",
            owner_handle="CURHAT BANG",
            said=said,
        )

    lines = [
        SpokenLine(text="Saiful bilang dia bawa pedang", start_seconds=292.0, end_seconds=296.0),
        SpokenLine(text="karena mau diundang", start_seconds=296.0, end_seconds=298.0),
    ]
    materials = StudioMaterials(
        document_id="edoc_1",
        provenance_available=True,
        items=[item("footage_000", "footage", lines), item("footage_001", "footage", [])],
    )
    facts = facts_from_materials(materials, None)
    assert [(t.label, t.text) for t in facts.footage_talk] == [
        ("YouTube video 1", "Saiful bilang dia bawa pedang karena mau diundang")
    ]
    # The voice never sees an account (final review, Important 9).
    assert "CURHAT" not in facts.model_dump_json()


def test_a_background_clip_is_told_to_the_writer_as_reports_in_general() -> None:
    from adrie_control_plane.application.narration_script import facts_from_materials
    from adrie_control_plane.domain.prompts import BACKGROUND_NOTE
    from adrie_control_plane.domain.studio_imports import (
        SpokenLine,
        StudioMaterial,
        StudioMaterials,
    )

    def request(description: str) -> str:
        item = StudioMaterial(
            item_id="footage_000",
            role="footage",
            label="Footage",
            media_kind="video",
            disposition="attached",
            platform="tiktok",
            description=description,
            said=[SpokenLine(text="kami melapor", start_seconds=0.0, end_seconds=1.0)],
        )
        materials = StudioMaterials(document_id="edoc_1", provenance_available=True, items=[item])
        return build_script_request(
            prompt="Tulis naskah.",
            beats=BEATS,  # type: ignore[arg-type]
            facts=facts_from_materials(materials, None),
            transcript=TRANSCRIPT,
            preset=NarrationPreset(),
            sfx=[],
        )[1]

    background = request(f"{BACKGROUND_NOTE} People queue at a police station.")
    assert "victims' reports in general" in background
    assert "- from TikTok video 1 (background): kami melapor" in background
    assert "victims' reports" not in request("People queue at a police station.")


def test_an_other_moment_clip_is_told_apart_from_the_event() -> None:
    from adrie_control_plane.application.narration_script import facts_from_materials
    from adrie_control_plane.domain.prompts import OTHER_MOMENT_NOTE
    from adrie_control_plane.domain.studio_imports import (
        SpokenLine,
        StudioMaterial,
        StudioMaterials,
    )

    def request(description: str, *, spoken: bool = True) -> str:
        said = [SpokenLine(text="halo semua", start_seconds=0.0, end_seconds=1.0)] if spoken else []
        item = StudioMaterial(
            item_id="footage_000",
            role="footage",
            label="Footage",
            media_kind="video",
            disposition="attached",
            platform="tiktok",
            description=description,
            said=said,
        )
        materials = StudioMaterials(document_id="edoc_1", provenance_available=True, items=[item])
        return build_script_request(
            prompt="Tulis naskah.",
            beats=BEATS,  # type: ignore[arg-type]
            facts=facts_from_materials(materials, None),
            transcript=TRANSCRIPT,
            preset=NarrationPreset(),
            sfx=[],
        )[1]

    dated = request(f"{OTHER_MOMENT_NOTE} (March 2026): A person sings on a stage.")
    assert "- from TikTok video 1 (another moment): halo semua" in dated
    assert "other moments, not the event" in dated
    assert "Never tell it as part of the event or as having happened then" in dated
    assert "another moment." in dated
    assert "(background)" not in dated

    silent = request(f"{OTHER_MOMENT_NOTE}: A person sings on a stage.", spoken=False)
    assert "other moments, not the event" in silent
    assert "Never tell it as part of the event or as having happened then" in silent
    assert "(another moment)" not in silent

    event = request("Two people meet at a mall.")
    assert "(another moment)" not in event
    assert "other moments" not in event
    assert "- from TikTok video 1: halo semua" in event


# Stressed delivery (spec 2026-11-24): Eleven v4 audio tags inside the beat text.
def test_build_script_request_includes_delivery_rules_for_v4_and_omits_for_v2() -> None:
    from adrie_control_plane.domain.style_templates import BUILT_IN_STYLES

    def request(model: str, **changes: object) -> str:
        system, _ = build_script_request(
            prompt="Tulis naskah.",
            beats=BEATS,  # type: ignore[arg-type]
            facts=FACTS,
            transcript=TRANSCRIPT,
            preset=NarrationPreset(voice_model=model),
            sfx=[],
            **changes,  # type: ignore[arg-type]
        )
        return system

    style_a = BUILT_IN_STYLES["style_a"].narration.delivery
    system = request("eleven_v4", delivery=style_a)
    assert "[curious]" in system and "[amused]" in system
    assert "at most 3 tags per beat" in system
    assert style_a.guide in system
    assert "word_index counts spoken words only" in system

    default = request("eleven_v4")
    assert "[intrigued]" in default and "[amused]" not in default

    v2 = request("eleven_multilingual_v2", delivery=style_a)
    assert "[curious]" not in v2 and "tags per beat" not in v2


def test_parse_script_sanitizes_caps_and_drops_tags_where_they_cannot_go() -> None:
    tagged = answer(
        beats=[
            {
                "beat": "hook",
                "text": "[curious] Kucing ini [tertawa] bikin heboh.",
                "card_line": "[amused] Wah",
            },
            {"beat": "main", "text": "[curious] Tiga [amused] ikan [excited] diambil."},
            {"beat": "reactions", "text": "[curious] [excited]"},
        ],
        headline="[curious] Kucing oren viral di pasar",
    )
    allowed = frozenset({"curious", "amused", "excited"})
    script = parse_script(
        tagged,
        beats=BEATS,  # type: ignore[arg-type]
        preset=NarrationPreset(voice_model="eleven_v4"),
        sfx_ids={"whoosh"},
        card_line_max_words=6,
        allowed_tags=allowed,
        max_tags_per_beat=2,
    )
    assert [beat.text for beat in script.beats] == [
        "[curious] Kucing ini bikin heboh.",
        "[curious] Tiga [amused] ikan diambil.",
    ]
    assert script.beats[0].card_line == "Wah"
    assert script.headline == "Kucing oren viral di pasar"

    plain = parse_script(
        tagged,
        beats=BEATS,  # type: ignore[arg-type]
        preset=NarrationPreset(voice_model="eleven_multilingual_v2"),
        sfx_ids={"whoosh"},
        allowed_tags=allowed,
    )
    assert [beat.text for beat in plain.beats] == [
        "Kucing ini bikin heboh.",
        "Tiga ikan diambil.",
    ]

    with pytest.raises(ScriptInvalid):
        parse_script(
            answer(beats=[{"beat": "hook", "text": "[curious] [excited]"}]),
            beats=BEATS,  # type: ignore[arg-type]
            preset=NarrationPreset(voice_model="eleven_v4"),
            sfx_ids=set(),
            allowed_tags=allowed,
        )

    # The length limit counts spoken words: 168 words fit 45 s x 3 w/s x 1.25, tags do not count.
    words = " ".join(["kata"] * 54)
    long_tagged = answer(
        beats=[
            {"beat": beat, "text": f"[curious] {words} [amused] lagi [excited] ya"}
            for beat in BEATS
        ]
    )
    fits = parse_script(
        long_tagged,
        beats=BEATS,  # type: ignore[arg-type]
        preset=NarrationPreset(voice_model="eleven_v4", target_seconds=45, words_per_second=3.0),
        sfx_ids=set(),
        allowed_tags=allowed,
    )
    assert len(fits.beats) == 3


def test_the_initials_of_a_name_in_the_facts_are_supported() -> None:
    """A script calls someone who is only accused by initials (operator, 2026-12-27)."""
    facts = ScriptFacts(description="Penipu tiket Budi Contoh ngaku di kantor polisi")

    def missing(text: str) -> dict[str, list[str]]:
        beats = [{"beat": "main", "text": text}]
        return unsupported_tokens(NarrationScript.model_validate({"beats": beats}), facts, [])

    assert missing("Kata terduga pelaku B, uangnya habis.") == {}
    assert missing("Kata terduga pelaku B.C., uangnya habis.") == {}
    assert missing("Kata terduga pelaku BC. Uangnya habis.") == {}
    assert missing("Kata terduga pelaku R, uangnya habis.") == {"main": ["R"]}
    assert missing("Kata terduga pelaku CB, uangnya habis.") == {"main": ["CB"]}
    script = NarrationScript.model_validate(
        {"beats": [{"beat": "main", "text": "Uang habis."}], "headline": "Pengakuan terduga B"}
    )
    assert supported_headline(script, facts, []).headline == "Pengakuan terduga B"


def test_unsupported_tokens_ignores_tags_and_preserves_sentence_start() -> None:
    script = NarrationScript(
        beats=[
            ScriptBeat(
                beat="hook",
                text="[curious] Mutant nggak suka. [amused] Tiba-tiba Densu datang sama Budi.",
            )
        ],
        sfx_cues=[],
    )
    facts = ScriptFacts(title="Densu datang", description="")
    assert unsupported_tokens(script, facts, []) == {"hook": ["Budi"]}


def _slide_materials() -> object:
    from adrie_control_plane.domain.studio_imports import StudioMaterial, StudioMaterials

    return StudioMaterials(
        document_id="edoc_1",
        provenance_available=True,
        items=[
            StudioMaterial(
                item_id="main_000",
                role="main",
                label="Main",
                media_kind="video",
                disposition="attached",
                owner_handle="trendingbuzz.id",
                platform="instagram",
            ),
            StudioMaterial(
                item_id="slide_000",
                role="slide",
                label="Slide 2",
                media_kind="image",
                disposition="excluded",
                ocr_text="Sumber:TikTok/dubbers17\nDitonton 120.000 kali",
                objects=["TikTok profile screenshot", "phone"],
                description="A TikTok profile page",
            ),
            StudioMaterial(
                item_id="slide_001",
                role="slide",
                label="Slide 3",
                media_kind="image",
                disposition="excluded",
            ),
        ],
    )


def test_facts_from_materials_and_evidence_include_slide_ocr_and_objects() -> None:
    from adrie_control_plane.application.narration_script import SlideFact, facts_from_materials

    facts = facts_from_materials(_slide_materials(), ("Judul", "Deskripsi"))

    assert facts.slides == [
        SlideFact(
            label="Photo 1",
            ocr_text="Sumber:TikTok/dubbers17\nDitonton 120.000 kali",
            objects=["TikTok profile screenshot", "phone"],
            summary="A TikTok profile page",
        )
    ]
    script = NarrationScript(
        beats=[
            ScriptBeat(
                beat="hook", text="Video dari @dubbers17 di TikTok sudah ditonton 120.000 kali."
            )
        ],
        sfx_cues=[],
    )
    assert unsupported_tokens(script, facts, []) == {}


def test_the_script_request_shows_what_the_photos_say_and_show() -> None:
    from adrie_control_plane.application.narration_script import facts_from_materials

    facts = facts_from_materials(_slide_materials(), ("Judul", "Deskripsi"))

    _, message = build_script_request(
        prompt="p", beats=BEATS, facts=facts, transcript=[], preset=NarrationPreset(), sfx=[]
    )

    assert "Sumber:TikTok/dubbers17 Ditonton 120.000 kali" in message
    assert "TikTok profile screenshot, phone" in message


def test_opening_requests_use_the_same_facts() -> None:
    from adrie_control_plane.application import narration_script as ns

    system, user = build_script_request(
        prompt="Tell",
        beats=["main"],
        facts=FACTS,
        transcript=TRANSCRIPT,
        preset=NarrationPreset(),
        sfx=SFX,
        spoken_title=True,
    )
    assert "Opening: " in user and "Headline: " not in user and '"opening"' in system
    facts = user[user.index("Title:") : user.index("Sound effects")].strip()
    check, message = ns.opening_check_request("Halo", FACTS, TRANSCRIPT)
    assert message == "Sentence: Halo\n\nFacts:\n" + facts and ns.ACCUSED_RULE in check
    other, message = ns.other_opening_request("Halo", FACTS, TRANSCRIPT, "id")
    assert ns.SOURCE_RULES in other and ns.ACCUSED_RULE in other
    assert "Halo" in message and facts in message and "Opening: " in message


def test_a_story_arc_changes_only_what_it_asks_for() -> None:
    from adrie_control_plane.application import narration_script as ns

    def request(beats: list[Any], arc: bool) -> tuple[str, str]:
        return build_script_request(
            prompt="Tell",
            beats=beats,
            facts=FACTS,
            transcript=TRANSCRIPT,
            preset=NarrationPreset(),
            sfx=SFX,
            spoken_title=True,
            story_arc=arc,
        )

    system, user = request(["hook", "main", "footage"], False)
    arc_system, arc_user = request(["hook", "main", "footage"], True)
    assert "arc" not in system and "Story arc" not in user
    assert f"- footage: {ns.BEAT_GUIDE['footage']}" in user
    # Added at the end of the contract and before the language line; the last part's guide goes.
    assert arc_system == f"{system}\n\n{ns.ARC_CONTRACT}"
    words = ns.script_words(NarrationPreset(), FACTS, TRANSCRIPT, story_arc=True)
    assert words < 135
    assert f"Length: about {words} words in total ({round(words / 3)} seconds)." in arc_user
    arc_user = re.sub(r"Length: .*", "Length", arc_user)
    user = re.sub(r"Length: .*", "Length", user)
    assert arc_user == user.replace(
        f"- footage: {ns.BEAT_GUIDE['footage']}\n", f"- footage: {ns.ARC_FOOTAGE}\n"
    ).replace("Language: ", f"{ns.STORY_ARC}\nLanguage: ", 1)
    # A last part with something of its own on screen keeps its guide.
    assert f"- reactions: {ns.BEAT_GUIDE['reactions']}" in request(["main", "reactions"], True)[1]


def test_a_script_with_an_arc_is_as_long_as_its_facts() -> None:
    from adrie_control_plane.application import narration_script as ns

    preset = NarrationPreset()  # 45 seconds at 3 words a second

    def words(count: int, *, arc: bool = True, **more: Any) -> int:
        told = ScriptFacts(title=" ".join(f"k{i}" for i in range(count)), **more)
        return ns.script_words(preset, told, [], story_arc=arc)

    assert words(2, arc=False) == 135
    assert words(5) == 70  # never under what a short video needs
    assert words(99) == 110  # "Title" and 99 words, a tenth more to tell them in
    # Never over the style's own length.
    short = NarrationPreset(target_seconds=20)
    assert ns.script_words(short, ScriptFacts(title="satu dua"), [], story_arc=True) == 60
    # A fact told twice is one fact, and a rule for the writer is none.
    once = " ".join(f"k{i}" for i in range(80))
    twice = ScriptFacts(title=once, description=once.upper())
    assert ns.script_words(preset, twice, [], story_arc=True) == round((80 + 3) * 1.1)
    assert words(80, background=True, other_moment=True, incidents=["satu"]) == words(80) + 1


def test_a_story_arc_still_tells_a_separate_incident() -> None:
    from adrie_control_plane.application import narration_script as ns

    facts = FACTS.model_copy(update={"incidents": ["Kejadian lain: sopir lain di Tebet"]})
    _, user = build_script_request(
        prompt="Tell",
        beats=["main", "footage"],
        facts=facts,
        transcript=TRANSCRIPT,
        preset=NarrationPreset(),
        sfx=[],
        story_arc=True,
    )
    assert f"- footage: tell the separate incident from the supplied facts. {ns.ARC_END}" in user


def test_opening_only_keeps_real_quotes() -> None:
    from adrie_control_plane.application import narration_script as ns

    for raw in [[], None, {"opening": 42}, {"opening": "@"}, {"opening": "x" * 73}]:
        assert ns.parse_opening_check(raw, FACTS, TRANSCRIPT) is None
    claims = [
        None,
        {"basis": []},
        *({"basis": q} for q in ["oren", "Oren!", "ore", "ikan diambil", "never said"]),
    ]
    choice = ns.parse_opening_check(
        {"opening": "[amused] @Oren datang", "accent": {}, "claims": claims}, FACTS, TRANSCRIPT
    )
    assert choice and choice.checked and choice.text == "Oren datang" and choice.accent is None
    assert choice.basis == ["oren", "ikan diambil"]


def test_reviewed_headline_stays_flagged() -> None:
    from adrie_control_plane.domain.narration import with_opening

    script = with_opening(
        NarrationScript(beats=[ScriptBeat(beat="main", text="Halo")]), "Ada 987 ikan"
    )
    assert supported_headline(script, FACTS, TRANSCRIPT) == script
    assert "987" in unsupported_tokens(script, FACTS, TRANSCRIPT)["main"]


def test_basis_matches_the_continuous_transcript_and_caps_quotes() -> None:
    from adrie_control_plane.application.narration_script import parse_opening_check

    transcript = [
        *TRANSCRIPT,
        TranscriptSegment(text="pagi tadi", start_seconds=2.0, end_seconds=3.0),
    ]
    quotes = ["diambil pagi", "a" * 205, "oren", "pasar", "kucing", "ikan", "di pasar"]
    facts = FACTS.model_copy(update={"description": quotes[1]})
    choice = parse_opening_check(
        {"opening": "Ada ikan", "claims": [{"basis": q} for q in quotes]}, facts, transcript
    )
    assert choice and choice.basis == [q[:200] for q in quotes[:6]]


def test_an_opening_holds_no_space_before_its_punctuation() -> None:
    assert clean_opening("KRL penuh ?") == "KRL penuh?"
    assert clean_opening("KRL penuh .") == "KRL penuh"


@pytest.mark.parametrize(
    ("opening", "certain"),
    [
        ("Terduga pelaku curi tiket pakai KTP palsu", True),
        ("Terduga pelaku B.C. pasang spycam", True),
        ("Terduga penipu bawa kabur uang", True),
        ("Terduga pelaku diduga curi tiket", False),
        ("Terduga pelaku dituduh menipu", False),
        ("Warga cari terduga pelaku", False),
        ("Mahasiswi rekam terduga pelaku pelecehan", False),
        ("Terduga pelaku pencurian tiket diminta dipenjara", False),
        ("Terduga pelaku paku kucing di pohon", True),
        ("Warga Jogja bertanya", False),
    ],
)
def test_marking_the_person_does_not_mark_the_act(opening: str, certain: bool) -> None:
    from adrie_control_plane.application.narration_script import second_look

    assert bool(second_look(opening, ScriptFacts(title="Kasus"))) is certain


def test_hearsay_told_as_fact_gets_a_second_look() -> None:
    from adrie_control_plane.application.narration_script import second_look

    rumour = ScriptFacts(description="Keempat tersangka dikabarkan minta pulang.")
    assert "hearsay" in (second_look("Empat tersangka minta pulang", rumour) or "")
    assert second_look("Empat tersangka dikabarkan minta pulang", rumour) is None
    assert second_look("Kabarnya empat tersangka minta pulang", rumour) is None
    assert second_look("Empat tersangka minta pulang", ScriptFacts(title="Minta pulang")) is None


@pytest.mark.parametrize(
    ("first", "second", "same"),
    [
        (
            "Tersangka penipuan tiket Coldplay berhasil ditangkap",
            "Tersangka penipuan tiket Coldplay ditangkap",
            True,
        ),
        (
            "Timnas Australia keliling Melbourne setelah menang",
            "Timnas Australia di Melbourne usai kemenangan",
            True,
        ),
        (
            "Ada terduga pelaku diduga intip kamar mandi pakai spycam",
            "Terduga pelaku diduga mengintip kamar mandi dan minta maaf",
            False,
        ),
        (
            "Rocky Gerung disebut penjilat nasional oleh warga",
            "Warga minta Rocky Gerung tetap konsisten",
            False,
        ),
    ],
)
def test_a_second_opening_must_say_something_else(first: str, second: str, same: bool) -> None:
    from adrie_control_plane.application.narration_script import says_the_same

    assert says_the_same(first, second) is same


def test_the_two_openings_are_a_question_and_a_statement() -> None:
    from adrie_control_plane.application import narration_script as ns

    _, asked = ns.other_opening_request("Warga protes", FACTS, TRANSCRIPT, "id")
    assert "Write one other opening, this time a question" in asked
    _, told = ns.other_opening_request("Parkir di sini dilarang?", FACTS, TRANSCRIPT, "id")
    assert "Write one other opening, this time a statement" in told
    assert not ns.says_the_same("Warga protes parkir mahal", "Kenapa parkir mahal, warga protes?")
    assert ns.says_the_same("Mahasiswa demo pakai tomat", "Mahasiswa demo pakai tomat?")


@pytest.mark.parametrize(
    ("opening", "clear"),
    [
        ("Anak-anak ini mandi di sungai saat langit oranye", False),
        ("Kenapa warga ini protes?", False),
        ("Anak-anak Kalimantan mandi di sungai", True),
        ("AS serang Iran Sabtu ini?", True),
        ("Harga beras naik tahun ini", True),
    ],
)
def test_an_opening_that_points_at_someone_unseen_gets_a_second_look(
    opening: str, clear: bool
) -> None:
    from adrie_control_plane.application.narration_script import second_look

    assert (second_look(opening, ScriptFacts(title="Kabar")) is None) is clear


def test_beats_written_as_an_object_are_read_like_the_list() -> None:
    """Trial of 2026-12-29: one of ten scripts came as {"main": text}, whole but refused."""
    preset = NarrationPreset()
    beats = {"hook": "Halo semua.", "main": {"text": "Ini isinya.", "card_line": "Isi"}}
    script = parse_script(
        {"beats": beats},
        beats=["hook", "main"],
        preset=preset,
        sfx_ids=set(),
        card_line_max_words=5,
    )
    assert [(b.beat, b.text) for b in script.beats] == [
        ("hook", "Halo semua."),
        ("main", "Ini isinya."),
    ]
    with pytest.raises(ScriptInvalid):
        parse_script({"beats": {}}, beats=["hook"], preset=preset, sfx_ids=set())


def test_separate_incident_rules_and_caption_follow_the_choice() -> None:
    from adrie_control_plane.application.narration_script import facts_from_materials
    from adrie_control_plane.domain.prompts import CONTEXT_NOTE
    from adrie_control_plane.domain.studio_imports import (
        SpokenLine,
        StudioMaterial,
        StudioMaterials,
    )

    item = StudioMaterial(
        item_id="creator_footage_000",
        role="creator_footage",
        label="Clip",
        media_kind="video",
        disposition="attached",
        description=f"{CONTEXT_NOTE} (Harbor): Queue",
        caption="A   queue" + " outside" * 100,
        said=[SpokenLine(text="halo", start_seconds=0, end_seconds=1)],
    )
    materials = StudioMaterials(document_id="edoc_1", provenance_available=True, items=[item])

    def request() -> str:
        return build_script_request(
            prompt="Write.",
            beats=["main", "footage"],
            facts=facts_from_materials(materials, None),
            transcript=TRANSCRIPT,
            preset=NarrationPreset(),
            sfx=[],
        )[1]

    prompt = request()
    assert "Separate incident (Harbor): A queue" in prompt and " outside" * 60 not in prompt
    assert "with no new fact" not in prompt
    assert "(separate incident): halo" in prompt
    for term in ("kejadian lain", "terduga", "first sentence", "month or year", "habit"):
        assert term in prompt
    materials.items[0].footage_role = "story"
    plain = request()
    assert "kejadian lain" not in plain and "Harbor" not in plain
    assert "happened before" in plain


def _context_item(n: int, note: str, caption: str) -> Any:
    from adrie_control_plane.domain.prompts import CONTEXT_NOTE
    from adrie_control_plane.domain.studio_imports import StudioMaterial

    return StudioMaterial(
        item_id=f"creator_footage_{n:03d}",
        role="creator_footage",
        label="Clip",
        media_kind="video",
        disposition="attached",
        asset_id=f"asset_{n}",
        description=f"{CONTEXT_NOTE} ({note}): a taxi",
        caption=caption,
    )


HARBOR = "Sopir taksi biru diduga tabrak pagar di Harbor"


def test_only_an_earlier_incident_still_in_the_cut_can_be_told_as_again() -> None:
    from adrie_control_plane.application.narration_script import facts_from_materials
    from adrie_control_plane.domain.studio_imports import StudioMaterials

    items = [_context_item(0, "Harbor; earlier", HARBOR), _context_item(1, "Tebet", "Taksi biru")]
    materials = StudioMaterials(document_id="edoc_1", provenance_available=True, items=items)
    facts = facts_from_materials(materials, None)
    assert [(e.place, e.caption) for e in facts.earlier] == [("Harbor", HARBOR)]
    # The mark is for the code: the writer reads the place alone.
    assert facts.incidents[0] == f"Separate incident (Harbor): {HARBOR}"
    # A clip that was hidden or taken out of the cut is told neither as another incident.
    gone = facts_from_materials(materials, None, shown_assets={"asset_1"})
    assert gone.earlier == [] and len(gone.incidents) == 1
    items[0].footage_role = "story"
    assert facts_from_materials(materials, None).earlier == []


@pytest.mark.parametrize(
    ("answer", "accused"),
    [
        ({"side": "accused", "words": "diduga tabrak pagar", "names": []}, "diduga tabrak pagar"),
        (
            {"side": "accused", "words": "Diduga  tabrak pagar.", "names": ["Biru Laut"]},
            "Diduga  tabrak pagar.",
        ),
        ({"side": "accused", "words": "diduga tabrak pagar"}, None),  # which brand to keep out?
        ({"side": "accused", "words": "di Harbor", "names": []}, None),  # tells no wrong
        ({"side": "accused", "words": "sopirnya mabuk", "names": []}, None),  # not in the caption
        ({"side": "accused", "words": "pagar", "names": []}, None),  # one word shows nothing
        ({"side": "accused", "words": "", "names": []}, None),
        ({"side": "other", "words": "diduga tabrak pagar", "names": []}, None),
        ({"side": "unclear", "words": ""}, None),
        ({"side": "accused"}, None),
        ("accused", None),
    ],
)
def test_the_same_side_counts_only_with_the_captions_own_words(
    answer: object, accused: str | None
) -> None:
    from adrie_control_plane.application.narration_script import (
        EarlierIncident,
        parse_side,
        side_request,
    )

    incident = EarlierIncident(place="Harbor", caption=HARBOR)
    found = parse_side(answer, incident)
    assert (found and found[0]) == accused
    system, user = side_request(ScriptFacts(title="Taksi biru pukul warga"), incident)
    assert HARBOR in user and "Taksi biru pukul warga" in user
    assert "victim" in system and "copy" in system


@pytest.mark.parametrize(
    ("caption", "words"),
    [
        ("Sopir taksi ditabrak motor di Tebet", "Sopir taksi ditabrak motor"),
        ("Sopir taksi jadi korban tabrakan", "jadi korban tabrakan"),
        ("Polisi: sopir tidak menabrak warga", "menabrak warga"),
        ("Bukan sopir taksi yang diduga menabrak warga", "diduga menabrak warga"),
        ("Sopir tidak menabrak warga", "tidak menabrak warga"),
        ("Sopir taksi dilecehkan penumpang", "dilecehkan penumpang"),
        ("Sopir taksi tewas di Tebet", "sopir taksi tewas"),
        ("Sopir diduga ada di Tebet", "sopir diduga"),
        (
            "Sopir " + "melaju " * 25 + "menabrak warga",
            "Sopir " + "melaju " * 25 + "menabrak warga",
        ),
    ],
)
def test_a_victim_a_denial_or_an_endless_quote_accuses_nobody(caption: str, words: str) -> None:
    from adrie_control_plane.application.narration_script import EarlierIncident, parse_side

    incident = EarlierIncident(place="Tebet", caption=caption)
    assert parse_side({"side": "accused", "words": words, "names": []}, incident) is None


@pytest.mark.parametrize(
    ("caption", "words", "accuses"),
    [
        # The Karang Tengah clip of 2026-12-30: read right five times of five, refused each time.
        (
            "Mobil sport rusak parah usai ditabrak dari belakang oleh armada taksi hijau.",
            "ditabrak dari belakang oleh armada taksi hijau",
            True,
        ),
        ("Warga dipukul oleh sopir Biru Laut di Tebet", "dipukul oleh sopir Biru Laut", True),
        ("Korban diserang oleh sopir taksi", "Korban diserang oleh sopir taksi", True),
        # The side was hit, or nobody can tell whose car it was.
        ("Sopir taksi online dipukul oleh oknum polisi", "dipukul oleh oknum polisi", False),
        ("Taksi hijau ditabrak oleh mobil pribadi", "ditabrak oleh mobil pribadi", False),
        ("Taksi hijau ditabrak oleh taksi merah", "ditabrak oleh taksi merah", False),
        ("Warga ditabrak oleh bus kota", "ditabrak oleh bus kota", False),  # no bus in the story
        ("Warga ditabrak oleh mobil Harbor", "ditabrak oleh mobil Harbor", False),
        ("Warga ditabrak bukan oleh taksi", "ditabrak bukan oleh taksi", False),
        ("Bukan ditabrak oleh taksi hijau", "ditabrak oleh taksi hijau", False),
        (
            "Warga ditabrak oleh taksi yang diserempet motor",
            "ditabrak oleh taksi yang diserempet motor",
            False,
        ),
        ("Mobil ditabrak dari belakang", "ditabrak dari belakang", False),  # by whom?
    ],
)
def test_hit_by_our_side_accuses_it_and_hit_by_another_does_not(
    caption: str, words: str, accuses: bool
) -> None:
    from adrie_control_plane.application.narration_script import EarlierIncident, parse_side

    facts = ScriptFacts(title="Taksi mundur nabrak mobil saya", description="Kata @birulaut?")
    answer = {"side": "accused", "words": words, "names": ["Biru Laut", "Harbor"]}
    found = parse_side(answer, EarlierIncident(place="Tebet", caption=caption), facts)
    assert (found and found[0]) == (words if accuses else None)


@pytest.mark.parametrize(
    ("line", "fits"),
    [
        ("Taksi hijau diduga berulah lagi, kali ini di Margonda", True),
        ("Sopir taksi hijau lagi-lagi diduga pukul warga", True),
        ("Taksi hijau berulah lagi, kali ini di Margonda", False),  # told as certain
        ("Taksi hijau diduga berulah di Margonda", False),  # says nothing of before
        ("Taksi hijau diduga sering berulah lagi", False),  # a habit
        ("Taksi hijau diduga berulah lagi untuk ke-3 kalinya", False),  # a count
        ("Taksi hijau diduga berulah lagi sejak April", False),  # a date
        ("Sopir diduga menabrak lagi untuk kedua kalinya", False),
        ("Sopir diduga berulah lagi tiap Senin", False),
        ("Biru Laut diduga berulah lagi di Margonda", False),  # the company
        ("Taksi birulaut diduga berulah lagi", False),
    ],
)
def test_the_again_opening_keeps_its_conditions(line: str, fits: bool) -> None:
    from adrie_control_plane.application.narration_script import again_fits

    assert again_fits(line, ["Biru Laut"]) is fits


@pytest.mark.parametrize(
    ("line", "again"),
    [
        ("Taksi hijau berulah lagi di Margonda", True),
        ("Sopir taksi pukul warga lagi?", True),
        ("Lagi-lagi sopir taksi pukul warga", True),
        ("Kejadian ini terulang di Margonda", True),
        ("KRL kembali terlambat hari ini", True),
        ("Tidak kapok, taksi hijau diduga berulah lagi", True),
        ("Sopir tidak kapok berulah lagi", True),
        ("Sopir taksi diduga kembali pukul warga", True),
        ("Sopir taksi lagi menunggu penumpang", False),
        ("Korban kembali ke rumah", False),
        ("Sopir tidak ditahan dan berulah lagi", True),
        ("Taksi hijau diduga tabrak lagi pejalan kaki", True),
        ("Sopir kembali menuju kantor", False),
        ("Kenapa ojol lagi ramai dibahas?", False),  # going on now
        ("Uang korban nggak bisa kembali", False),
        ("Korban nggak mau naik taksi lagi", False),  # no longer
        ("KRL baru jalan dua minggu lagi, kata KAI", False),  # from now
        ("Tarif naik, siapa lagi yang rugi?", False),
        ("Konser bubar, dan masih banyak lagi", False),
        ("Sopir taksi pukul warga di Margonda", False),
    ],
)
def test_an_opening_that_says_again_needs_the_post_to_say_so(line: str, again: bool) -> None:
    from adrie_control_plane.application.narration_script import unfounded_again

    assert unfounded_again(line, ScriptFacts(title="Sopir taksi pukul warga")) is again
    assert not unfounded_again(line, ScriptFacts(description="Taksi hijau berulah lagi!"))
    # Another incident in the footage is no ground: that is the again opening's own path.
    assert unfounded_again(line, ScriptFacts(incidents=["Separate incident: pukul lagi"])) is again


@pytest.mark.parametrize(
    ("line", "other"),
    [
        ("Kejadian lain, terduga pelaku diduga nonjok di Margonda", True),
        ("Insiden lainnya, sopir taksi diduga pukul warga", True),
        ("Another incident: driver allegedly hits a man", True),
        ("Sopir taksi diduga nonjok setelah tabrakan di Margonda?", False),
        ("Sopir taksi diduga pukul orang lain di Margonda", False),
    ],
)
def test_the_opening_never_calls_its_own_story_another_incident(line: str, other: bool) -> None:
    from adrie_control_plane.application.narration_script import another_story, second_look

    assert another_story(line) is other
    fault = second_look(line, ScriptFacts(title="Sopir taksi pukul warga"))
    assert ("another incident" in (fault or "")) is other


def test_a_post_that_says_right_now_does_not_say_again() -> None:
    from adrie_control_plane.application.narration_script import unfounded_again

    line = "Taksi hijau berulah lagi di Margonda"
    assert unfounded_again(line, ScriptFacts(title="Sopir lagi di jalan, pukul warga"))
    assert unfounded_again(line, ScriptFacts(title="Sopir kini kembali bersama keluarga"))
    # The Margonda post itself (2026-12-29): told once more, not done once more.
    assert unfounded_again(line, ScriptFacts(description="Nih saya suapin lagi, buat kalian"))
    assert not unfounded_again(line, ScriptFacts(title="Taksi hijau nabrak lagi di Depok"))


def test_a_beat_that_says_again_without_ground_is_marked_for_the_reader() -> None:
    from adrie_control_plane.application.narration_script import unsupported_tokens

    script = NarrationScript(
        beats=[
            ScriptBeat(beat="hook", text="Lagi-lagi taksi berulah. Warga lagi ramai."),
            ScriptBeat(beat="main", text="Taksi berulah lagi, kata warga."),
            ScriptBeat(beat="outro", text="Sopir diduga tabrak lari lagi di pasar."),
        ]
    )
    marked = unsupported_tokens(script, ScriptFacts(title="taksi berulah"), [])
    assert marked == {"hook": ["Lagi-lagi"], "main": ["lagi"], "outro": ["lagi"]}
    assert unsupported_tokens(script, ScriptFacts(title="Taksi berulah lagi"), []) == {}


def test_a_hidden_incident_leaves_no_words_behind() -> None:
    from types import SimpleNamespace

    from adrie_control_plane.application.narration_script import facts_from_materials, shown_assets
    from adrie_control_plane.domain.studio_imports import SpokenLine, StudioMaterials

    item = _context_item(0, "Harbor; earlier", HARBOR)
    item.said = [SpokenLine(text="kejadian di Harbor", start_seconds=0, end_seconds=1)]
    materials = StudioMaterials(document_id="edoc_1", provenance_available=True, items=[item])

    def facts(clip_hidden: bool, track_hidden: bool) -> ScriptFacts:
        document = SimpleNamespace(
            clips=[SimpleNamespace(hidden=clip_hidden, asset_id="asset_0", track_id="t")],
            tracks=[SimpleNamespace(track_id="t", hidden=track_hidden)],
        )
        return facts_from_materials(materials, None, shown_assets=shown_assets(document))

    assert facts(False, False).earlier and facts(False, False).footage_talk
    for hidden in ((True, False), (False, True)):
        assert not facts(*hidden).earlier and not facts(*hidden).footage_talk


def test_the_again_request_holds_the_earlier_incident_and_its_limits() -> None:
    from adrie_control_plane.application.narration_script import EarlierIncident, again_request

    incident = EarlierIncident(place="Harbor", caption=HARBOR)
    system, user = again_request(
        ScriptFacts(title="Taksi biru pukul warga"), incident, TRANSCRIPT, "id"
    )
    assert HARBOR in user and "diduga" in user and "Do not claim it happened before" not in user
    assert '"opening"' in system


NICKNAMED = [
    ("a", "Drama taksi biru Laju Cab di pasar"),
    ("b", "Taksi biru ngebut di tol"),
    ("c", "Sopir Laju Cab minta maaf"),
    ("d", "Bus kota mogok"),
]
STORY = ScriptFacts(title="Sopir pukul warga", description="Kok gitu ya @id.lajucab")


def test_the_nickname_question_holds_only_captions_that_name_the_storys_company() -> None:
    from adrie_control_plane.application.narration_script import nickname_request

    asked = nickname_request(NICKNAMED, ["Laju Cab", "Bus"], STORY)
    assert asked is not None and NICKNAMED[0][1] in asked[1] and NICKNAMED[2][1] in asked[1]
    # "Bus" is a name the story never uses, so its captions link nothing to this story.
    assert NICKNAMED[1][1] not in asked[1] and NICKNAMED[3][1] not in asked[1]
    assert nickname_request(NICKNAMED[1:2], ["Laju Cab"], STORY) is None
    assert nickname_request(NICKNAMED, ["Laju Cab"], ScriptFacts(title="Sopir pukul")) is None


@pytest.mark.parametrize(
    ("said", "captions", "kept"),
    [
        ("Taksi Biru", NICKNAMED, "taksi biru"),
        ("taksi biru", NICKNAMED[:1], ""),  # one account's own words are no nickname
        ("taksi biru", [("a", NICKNAMED[0][1]), ("a", NICKNAMED[1][1])], ""),
        # Two accounts say it, and nobody ties it to this company.
        ("taksi biru", [*NICKNAMED[1:], ("e", "Taksi biru parkir")], ""),
        ("taksi ungu", NICKNAMED, ""),
        ("taksi", NICKNAMED, ""),
        ("Laju Cab", [*NICKNAMED, ("e", "Laju Cab lagi")], ""),
        ("taksi laju", [("a", "Taksi Laju Cab"), ("b", "Taksi laju cab")], ""),  # half its name
        ("taksi maut", [("a", "Taksi maut Laju Cab"), ("b", "Taksi maut")], ""),
        (
            "taksi penyebab macet",
            [("a", "Taksi penyebab macet Laju Cab"), ("b", "taksi penyebab macet")],
            "",
        ),
        ("taksi 123", [("a", "Taksi 123 Laju Cab"), ("b", "Taksi 123")], ""),
        (None, NICKNAMED, ""),
    ],
)
def test_a_nickname_must_be_common_neutral_and_tied_to_the_storys_company(
    said: object, captions: list[tuple[str, str]], kept: str
) -> None:
    from adrie_control_plane.application.narration_script import parse_nickname

    assert parse_nickname({"nickname": said}, captions, ["Laju Cab"], STORY) == kept
    assert parse_nickname("x", captions, ["Laju Cab"], STORY) == ""


def test_the_again_opening_gets_its_name_for_the_side_from_the_captions_alone() -> None:
    from adrie_control_plane.application.narration_script import EarlierIncident, again_request

    incident = EarlierIncident(place="Harbor", caption=HARBOR)
    named = STORY.model_copy(update={"nickname": "taksi biru"})
    assert 'People call this side "taksi biru"' in again_request(named, incident, [], "id")[1]
    # Without one, no example in the prompt may lend it a colour (paid test, 2026-12-29).
    plain = " ".join(again_request(STORY, incident, [], "id")).casefold()
    assert "people call this side" not in plain
    assert "green" not in plain and "hijau" not in plain


@pytest.mark.parametrize(
    ("line", "checked", "shown"),
    [
        ("Taksi biru diduga berulah lagi", None, "Taksi biru diduga berulah lagi"),
        ("Taksi biru berulah", "Sopir taksi diduga berulah", "Sopir taksi biru diduga berulah"),
        ("Sopir pukul warga", "Taksi berulah", "Taksi berulah"),  # the writer did not use it
        ("Taksi biru berulah", "Sopir berulah", "Sopir berulah"),
        ("Taksi biru berulah", "Taksi biru berulah", "Taksi biru berulah"),
        ("Taksi biru berulah", f"Taksi {'x' * 63}", f"Taksi {'x' * 63}"),  # 74 cannot be stored
    ],
)
def test_the_fact_check_reads_the_plain_word_and_the_nickname_comes_back(
    line: str, checked: str | None, shown: str
) -> None:
    from adrie_control_plane.application.narration_script import with_nickname, without_nickname

    plain = without_nickname(line, "taksi biru", "id")
    assert "biru" not in plain
    assert with_nickname(checked or plain, line, "taksi biru", "id") == shown


def test_an_english_nickname_keeps_its_last_word() -> None:
    from adrie_control_plane.application.narration_script import with_nickname, without_nickname

    line = "Blue taxi allegedly at it again"
    assert without_nickname(line, "blue taxi", "en") == "Taxi allegedly at it again"
    assert with_nickname("Taxi allegedly at it again", line, "blue taxi", "en") == line
    assert without_nickname(line, "", "en") == with_nickname(line, line, "", "en") == line
