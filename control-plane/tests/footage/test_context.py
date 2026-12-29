"""The context card (footage library spec 2026-11-15, 4.1) and its matching (4.2-4.3)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from adrie_control_plane.acquisition.models import ReportComment
from adrie_control_plane.footage.context import (
    CARD_PROMPT,
    PERSON_VISUAL,
    PERSON_WINDOW,
    REFINE_PROMPT,
    CardPerson,
    ContextCard,
    RelatedEvent,
    alike_event,
    angle_of,
    another_event,
    background_report,
    before_event,
    card_material,
    card_names,
    card_objects,
    context_objects,
    context_reason,
    discussed_names,
    event_terms,
    has_event_term,
    in_window,
    lists_accused,
    named_company,
    names_angle_person,
    names_discussed_with_context,
    names_subject,
    norm,
    own_report,
    planned_angles,
    same_event,
    separate_event,
    strip_names,
    subject_names,
    tells_event,
    wide_story,
    with_first_angles,
)
from tests.assembly.support import report as support_report

CARDS = Path(__file__).resolve().parents[1] / "fixtures" / "footage" / "context"


def card(name: str) -> ContextCard:
    return ContextCard.model_validate_json((CARDS / f"{name}.json").read_text(encoding="utf-8"))


def test_the_spike_cards_decode() -> None:
    mutant = card("mutant_card")
    assert [p.name for p in mutant.people] == ["Mutant", "Denny Sumargo"]
    assert "Densu" in mutant.people[1].aliases
    for name in ("rocky_card", "persib_card", "erio_card"):
        assert card(name).people


def test_nulls_and_junk_become_empty() -> None:
    empty = ContextCard.model_validate({"people": None, "queries": "x", "event": None})
    assert empty == ContextCard()
    assert ContextCard.model_validate({"model": "m", "people": [{"name": "A", "aliases": None}]})


def test_card_material_takes_the_top_comments_by_likes() -> None:
    main = support_report(
        url="https://www.tiktok.com/@akun/video/7499999999999999999",
        owner="akun",
        text="Mutant pengen diundang podcast Densu",
        media="none",
    )
    comments = [
        ReportComment(comment_id=f"77{n:017d}", author="u", text=f"komen {n}", likes=n)
        for n in range(30)
    ]
    main = main.model_copy(update={"comments": comments})
    material = json.loads(card_material(main, [{"name": "Mutant"}], "halo " * 2000, "akun > GRUP"))
    assert len(material["comments"]) == 25
    assert material["comments"][0] == {"text": "komen 29", "likes": 29}
    assert material["caption"] == "Mutant pengen diundang podcast Densu"
    assert material["figures"] == [{"name": "Mutant"}]
    assert len(material["transcript"]) == 6000
    assert material["post_card_text"] == "akun > GRUP"
    assert material["videos"] == 0


def _candidates() -> list[dict[str, object]]:
    return json.loads((CARDS / "mutant_candidates.json").read_text(encoding="utf-8"))


def test_short_and_marked_aliases_are_dropped() -> None:
    rocky = ContextCard(people=[CardPerson(name="Bung Rocky", aliases=["TG", "Rocky?"])])
    assert card_names(rocky) == ["bung rocky", "rocky"]


def test_a_name_matches_whole_words_only() -> None:
    sandy = ContextCard(people=[CardPerson(name="Sandy")])
    assert context_reason("Sandyakala di Bandung", sandy) == "story"
    assert context_reason("Sandy Walsh cetak gol", sandy) is None


def test_the_mutant_candidates_pass_on_the_card() -> None:
    mutant = card("mutant_card")
    mutant.people[0].aliases.append("Saiful")
    by_caption = {str(c["caption"]): c for c in _candidates()}
    for start in (
        "SAIFUL BUKAN MUTAN",
        "Momen Saeful temui Denny Sumargo di acara Urban Sneaker Society",
    ):
        matches = [text for text in by_caption if text.startswith(start)]
        assert matches, start
        assert context_reason(matches[0], mutant) is None, start
    # A news recap naming only Denny Sumargo is off the story (spec 10.12, revision 1).
    (recap,) = [t for t in by_caption if t.startswith("Detik-detik Pria Mengamuk di Depan")]
    assert context_reason(recap, mutant) == "story"
    sneakers = [str(c["caption"]) for c in _candidates() if c["query"] == "sneakers"]
    assert len(sneakers) == 13
    assert all(context_reason(text, mutant) == "story" for text in sneakers)


def test_an_unknown_time_stays_in_the_window() -> None:
    now = datetime(2026, 11, 14, tzinfo=UTC)
    main = "2026-11-10T11:16:32Z"
    assert in_window(None, main, now)
    assert not in_window("2026-10-01T00:00:00Z", main, now)
    assert in_window("2026-11-12T00:00:00Z", main, now)
    assert not in_window("2026-11-15T00:00:00Z", main, now)


def test_context_objects_mark_person_queries() -> None:
    mutant = card("mutant_card")
    person, place = context_objects(
        mutant, ["Mutant USS Denny Sumargo", "Urban Sneaker Society 2026 viral"]
    )
    assert person.person and person.visual == "a person on camera"  # spec 10.12
    assert person.query == "Mutant USS Denny Sumargo"
    assert not place.person and place.visual


def test_english_filler_words_are_not_event_terms() -> None:  # final review, Important 3
    rocky, mutant = card("rocky_card"), card("mutant_card")
    assert context_reason("The best street food and the night market", rocky) == "story"
    assert context_reason("Podcast terbaru di Jakarta bareng komika", mutant) == "story"
    assert context_reason("the sneaker drop event this weekend", mutant) == "story"
    assert context_reason("Keseruan Urban Sneaker Society hari kedua", mutant) is None


def test_spoken_words_are_single_lowercase_words() -> None:  # spec 9.2
    card = ContextCard.model_validate(
        {
            "spoken": [
                "Pedang",
                "marah",
                None,
                {"x": 1},
                "dua kata",
                "marah",
                *[f"w{i}" for i in range(20)],
            ]
        }
    )
    assert card.spoken[:2] == ["pedang", "marah"]
    assert "dua kata" not in card.spoken
    assert len(card.spoken) == 12


def test_an_old_card_decodes_without_spoken() -> None:
    assert ContextCard.model_validate({"event": "x"}).spoken == []


def test_subject_names_are_the_first_persons() -> None:
    card = ContextCard.model_validate(
        {"people": [{"name": "Mutant", "aliases": ["Saiful", "Ipul"]}, {"name": "Denny Sumargo"}]}
    )
    assert subject_names(card) == ["mutant", "saiful", "ipul"]  # longest first, stable
    assert subject_names(ContextCard()) == []


def test_the_prompts_ask_for_the_subject_first_and_spoken_words() -> None:
    assert '"spoken"' in CARD_PROMPT
    assert "people[0]" in CARD_PROMPT
    assert "only in comments" in CARD_PROMPT
    assert "people[0]" in REFINE_PROMPT


def _mutant(**overrides: object) -> ContextCard:
    return card("mutant_card").model_copy(update=overrides)


def test_the_card_reads_related_events() -> None:  # spec 10.4
    read = ContextCard.model_validate(
        {
            "people": [{"name": "Mutant"}],
            "related": [
                {"event": "Mutant at a medical check-up", "query": "Mutant Sekolah Normal"},
                {"event": "no query"},
                "junk",
            ],
        }
    )
    assert [r.query for r in read.related] == ["Mutant Sekolah Normal"]


def test_an_old_card_decodes_without_related() -> None:
    assert card("mutant_card").related == []


def test_card_objects_take_two_incident_queries_and_the_related_ones() -> None:
    mutant = card("mutant_card")
    mutant.people[0].aliases.append("Saiful")
    mutant = mutant.model_copy(
        update={
            "queries": ["a USS", "b USS", "c USS"],
            "related": [
                {"event": "Saiful's clarification with Gofar Hilman", "query": "Saiful Gofar"}
            ],
        }
    )
    mutant = ContextCard.model_validate(mutant.model_dump())
    objects = card_objects(mutant)
    assert [o.query for o in objects] == ["a USS", "b USS", "Saiful Gofar"]
    related = objects[-1]
    assert related.person  # the query names the subject
    assert related.visual == "a person's clarification with Gofar Hilman"  # no card names


def test_a_person_query_visual_names_nobody() -> None:  # spec 10.12, revision 3
    (person,) = context_objects(_mutant(), ["Mutant bawa pedang"])
    assert person.visual == "a person on camera" and person.person


def test_names_match_hashtag_and_nya_forms_only() -> None:  # spec 10.5
    from adrie_control_plane.footage.gates import mentions, norm

    assert mentions(norm("#sekolahnormal #mutan #tretanmuslim"), "tretan muslim")
    assert mentions(norm("Klarifikasi soal mutannya Saiful"), "mutan")
    assert mentions(norm("Tretan Muslimnya datang"), "tretan muslim")
    assert not mentions(norm("#mutantsquad"), "mutant")
    assert not mentions(norm("komutan"), "mutan")


def test_a_subject_clip_may_be_two_years_old() -> None:  # spec 10.5 and 10.12
    now = datetime(2026, 11, 16, tzinfo=UTC)
    old, main = "2024-12-11T08:24:00Z", "2026-11-08T00:00:00Z"
    assert names_subject(norm_text("Mutant diajarin acting Jefri nichol"), _mutant())
    assert not names_subject(norm_text("Podcast Denny Sumargo bareng artis"), _mutant())
    assert in_window(old, main, now, before=PERSON_WINDOW)
    assert not in_window(old, main, now)


def norm_text(text: str) -> str:
    from adrie_control_plane.footage.gates import norm

    return norm(text)


def test_a_name_without_its_title_names_the_subject() -> None:  # live wf_4ac021d9
    titled = ContextCard.model_validate(
        {"people": [{"name": "Saeful", "aliases": ["Master Saiful", "Bang Densu"]}]}
    )
    assert "saiful" in subject_names(titled)
    assert names_subject(norm_text("saiful datang ke podcast"), titled)
    assert "master" not in subject_names(titled)  # a title alone is never a name


def test_the_card_prompt_asks_for_names_without_titles() -> None:
    assert "without titles" in CARD_PROMPT


# Commentary cards (spec 2026-11-26): Ernest Prakasa on FFI 2026, run wf_18344b47.


def test_main_kind_defaults_to_incident_and_reads_commentary() -> None:
    assert ContextCard().main_kind == "incident"
    assert ContextCard.model_validate({"main_kind": " Commentary "}).main_kind == "commentary"
    for odd in (None, "unknown", 123, ["commentary"]):
        assert ContextCard.model_validate({"main_kind": odd}).main_kind == "incident"
    assert card("mutant_card").main_kind == "incident"  # an old stored card


def test_the_prompts_ask_for_the_kind_and_the_post_language() -> None:
    assert '"main_kind"' in CARD_PROMPT and '"commentary"' in CARD_PROMPT
    assert "language of the post" in CARD_PROMPT  # event and place, not English
    assert "people[1:]" in CARD_PROMPT  # the figures a commentary discusses
    assert "visible scene" in CARD_PROMPT  # related[].event is what frames can show
    assert '"main_kind"' in REFINE_PROMPT
    assert "language of the post" in REFINE_PROMPT


def test_event_terms_keep_years_and_drop_indonesian_filler() -> None:
    # Names stay in; the callers drop them ("fadli" is no event word on its own).
    assert event_terms(card("ffi_card")) == ["2026", "citra", "fadli", "ffi", "kemenbud", "piala"]
    filler = ContextCard(
        event="Tanggapan Respons Kritik Soal Tentang Terkait Berita Kasus Momen Aksi Polemik "
        "Pernyataan Panggung Tahun Hari Orang Warga Publik Pemerintah Sosial 1998",
    )
    assert event_terms(filler) == ["1998"]


def test_a_year_and_the_place_alone_are_not_the_event() -> None:
    polemic = ContextCard(event="Polemik FFI 2026", place="Jakarta")
    assert context_reason("Konser musik di Jakarta 2026", polemic) == "story"
    assert context_reason("Sineas acungkan 3 jari di panggung FFI 2026", polemic) is None
    siera = polemic.model_copy(update={"people": [CardPerson(name="Siera")]})
    assert not same_event(siera, "Konser Jakarta 2026", ["siera"])
    assert same_event(siera, "Pidato FFI 2026", ["siera"])


def test_a_commentary_card_admits_the_discussed_events_and_figures() -> None:
    ffi = card("ffi_card")
    for text in (
        "Menang Piala Citra! Produser Film Para Perasuk Kritik Fadli Zon Soal Pemerkosaan Mei 1998",
        "Sentilan Keras Siera Tamihardja untuk Fadli Zon di Panggung FFI 2026 Soal Tragedi 1998",
        "Respons Fadli Zon seusai Dikritik Terang-terangan di Panggung FFI 2026 soal Pemerkosaan "
        "Massal",
        "Sejumlah Sineas Gunakan Panggung FFI 2026 untuk Suarakan Protes, Ini Tanggapan Kemenbud",
        "Fadli Zon bantah pemerkosaan massal Mei 1998",
        "Sineas acungkan 3 jari di panggung FFI 2026",
        "Irini Dewi Wanti tanggapi kritik panggung FFI 2026",
    ):
        assert context_reason(text, ffi) is None, text
    for text in (
        "Fadli Zon kunjungi museum batik di Solo",
        "Berita terbaru panggung musik tahun ini",
        "Tanggapan kasus viral hari ini",
    ):
        assert context_reason(text, ffi) == "story", text


def test_a_discussed_name_needs_a_context_word() -> None:
    ffi = card("ffi_card")
    assert discussed_names(ffi) == ["irini dewi wanti", "fadli zon"]
    assert names_discussed_with_context(norm_text("Fadli Zon bantah soal 1998"), ffi)
    assert not names_discussed_with_context(norm_text("Fadli Zon kunjungi museum batik"), ffi)
    assert not names_discussed_with_context(norm_text("Ernest Prakasa soal 1998"), ffi)
    incident = ffi.model_copy(update={"main_kind": "incident"})
    assert not names_discussed_with_context(norm_text("Fadli Zon bantah soal 1998"), incident)


BEGINU = "Ernest Prakasa, Anak-anak Stand Up Prospeknya Mau Ke Mana? | Beginu"
PULANG_KAMPUNG = "Film Pulang Kampung bisa ditonton oleh SEMUA UMUR! @ernestprakasa"


def test_the_commentators_name_alone_is_off_a_commentary_story() -> None:  # wf_0c1e0f15
    from adrie_control_plane.footage.context import names_subject_with_context

    ffi = card("ffi_card")
    for text in (BEGINU, PULANG_KAMPUNG):
        assert context_reason(text, ffi) == "story", text
        assert not names_subject_with_context(norm_text(text), ffi), text
    for text in (
        "Ernest Prakasa Respons Pernyataan Kemenbud soal Sineas Bersuara",
        "Ernest Prakasa kritik panggung FFI 2026",
    ):
        assert context_reason(text, ffi) is None, text
        assert names_subject_with_context(norm_text(text), ffi), text
    assert context_reason("Mutant datang ke podcast", card("mutant_card")) is None
    incident = ffi.model_copy(update={"main_kind": "incident"})
    assert context_reason(BEGINU, incident) is None
    assert not names_subject_with_context(norm_text("Ernest Prakasa kritik FFI 2026"), incident)


def test_has_event_term_matches_whole_words_only() -> None:
    ffi, mutant = card("ffi_card"), card("mutant_card")
    assert has_event_term(norm_text("Ernest Prakasa kritik FFI 2026"), ffi)
    assert not has_event_term(norm_text("Ernest Prakasa standup"), ffi)
    assert has_event_term(norm_text("Mutant di USS"), mutant)
    assert not has_event_term(norm_text("Ernest khusus"), mutant)  # "uss" inside a word


def test_an_incident_card_still_needs_the_subject_or_two_event_terms() -> None:
    mutant = card("mutant_card")
    assert context_reason("Podcast Denny Sumargo soal pedang", mutant) == "story"
    assert not names_discussed_with_context(norm_text("Denny Sumargo podcast"), mutant)


# Commentary precision (spec 2026-11-27 ocr video credit, 3.4): live run wf_aea765e4.

WULAN = (
    "Semalam menghadiri Festival Film Indonesia 2026. Sebuah ajang yang selalu punya tempat "
    "istimewa bagi kita semua, insan perfilman Indonesia. Tahun ini terasa lebih spesial, karena "
    "menjadi tahun terakhir kepemimpinan Ario Bayu bersama seluruh Komite FFI. wulanguritno81"
)
IDN = (
    "Damai di hati damai di bumi Peraih penghargaan pemeran utama perempuan terbaik Festival "
    "Film Indonesia 2026 #festivalfilmindonesia #ffi #ffi2026 #festivalfilm theidnpageant"
)
TRIBUN = (
    "Sejumlah Sineas Gunakan Panggung FFI 2026 untuk Suarakan Protes, Ini Tanggapan Kemenbud "
    "tribunnews"
)
STAGE = "Sineas acungkan 3 jari di panggung FFI 2026"


def _aea(**overrides: object) -> ContextCard:
    base = ContextCard(
        main_kind="commentary",
        people=[CardPerson(name="Ernest Prakasa"), CardPerson(name="Irini Dewi Wanti")],
        event="Kritik terhadap pernyataan Irini Dewi Wanti terkait penggunaan panggung FFI 2026 "
        "untuk kritik pemerintah",
        place="Indonesia",
        queries=["Irini Dewi Wanti FFI 2026", "Ernest Prakasa kritik Kemenbud FFI"],
        related=[
            RelatedEvent(
                event="Polemik penggunaan panggung FFI 2026 untuk kritik pemerintah",
                query="FFI 2026 kritik pemerintah",
            )
        ],
        spoken=["kritik", "protes", "panggung"],
    )
    return base.model_copy(update=overrides)


def test_the_card_prompts_read_the_whole_transcript_and_absorb_new_figures() -> None:
    assert "entire transcript" in CARD_PROMPT
    assert "gesture" in CARD_PROMPT
    assert "titles repeat" in REFINE_PROMPT
    assert "award winners" in REFINE_PROMPT and "gestures" in REFINE_PROMPT


def test_a_commentary_figure_query_checks_the_event_scene_not_any_person() -> None:
    aea, ffi = _aea(), card("ffi_card")
    (irini,) = context_objects(aea, ["Irini Dewi Wanti FFI 2026"])
    assert irini.person and irini.visual == " ".join(strip_names(aea.event, aea).split())
    assert irini.visual != PERSON_VISUAL
    (fadli,) = context_objects(ffi, ["Pernyataan Fadli Zon FFI 2026"])
    assert fadli.person and fadli.visual == " ".join(strip_names(ffi.event, ffi).split())


def test_a_commentator_only_or_incident_person_query_still_wants_a_person() -> None:
    (ernest,) = context_objects(_aea(), ["Ernest Prakasa standup"])
    assert ernest.person and ernest.visual == PERSON_VISUAL
    (saiful,) = context_objects(card("mutant_card"), ["Mutant USS Denny Sumargo"])
    assert saiful.person and saiful.visual == PERSON_VISUAL


def test_a_commentary_event_match_needs_a_topic_word_or_three_terms() -> None:
    aea = _aea()
    assert context_reason(WULAN, aea) == "story"
    assert context_reason(IDN, aea) == "story"
    assert context_reason(TRIBUN, aea) is None
    jari = _aea(
        spoken=[],
        related=[RelatedEvent(event="Polemik panggung FFI 2026", query="FFI 2026 3 jari")],
    )
    assert context_reason(STAGE, jari) is None
    assert context_reason(WULAN, jari) == "story"


def test_the_vlog_guard_leaves_incident_and_signal_free_cards_alone() -> None:
    assert context_reason(WULAN, _aea(main_kind="incident")) is None
    bare = _aea(spoken=[], queries=[], related=[])
    assert context_reason(WULAN, bare) is None


def test_a_dotted_subject_account_matches_its_handle_whole() -> None:
    card = ContextCard(
        main_kind="commentary",
        event="Dudut viral karena konten Wearing vs Styling",
        spoken=["report", "akun"],
        people=[CardPerson(name="Dudut", accounts=["@vincentius.christ76?", "@dubbers17", "@x.y"])],
    )
    assert context_reason("akun ig aku ke report dubbers17", card) is None
    assert context_reason("akun ig aku ke report vincentius.christ76", card) is None
    assert context_reason("resep kue enak dubbers17", card) == "story"
    assert context_reason("akun ig aku ke report vincentius", card) == "story"
    assert context_reason("akun ig aku ke report x y", card) == "story"


def test_the_reposter_account_never_counts_as_the_subject_account() -> None:
    card = ContextCard(
        people=[CardPerson(name="Dudut", accounts=["@trendingbuzz.id?", "@dubbers17"])]
    )
    assert (
        context_reason("berita hari ini trendingbuzz.id", card, exclude_account="trendingbuzz.id")
        == "story"
    )
    assert (
        context_reason("ootd hari ini dubbers17", card, exclude_account="trendingbuzz.id") is None
    )


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("tiktok.com/@sicontoh", ("tiktok", "sicontoh")),
        ("https://www.instagram.com/contoh.s/", ("instagram", "contoh.s")),
        ("https://www.tiktok.com/@contoh?lang=id", ("tiktok", "contoh")),
        ("twitter.com/contoh", ("x", "contoh")),
        ("tiktok/contoh.s", ("tiktok", "contoh.s")),  # wf_0c3bcd46: listed on Instagram
        ("TikTok/@contoh?", ("tiktok", "contoh")),
        ("youtube.com/@contoh", ("youtube", "contoh")),
        ("@contoh.s", (None, "contoh.s")),
        ("@contoh?", (None, "contoh")),
        ("Si Contoh", (None, "Si Contoh")),
    ],
)
def test_a_card_account_names_its_platform_and_handle(
    raw: str, expected: tuple[str | None, str]
) -> None:
    from adrie_control_plane.footage.context import account_ref

    assert account_ref(raw) == expected


def test_an_account_written_as_a_url_still_names_the_subject() -> None:
    card = ContextCard(people=[CardPerson(name="Contoh", accounts=["tiktok.com/@sicontoh"])])
    assert names_subject(norm("hari pertama sicontoh"), card)


def test_the_card_prompts_name_no_real_person_or_event() -> None:
    """The model copies an example into the card: a film producer named in the prompt became a
    person of a story about a school (wf_0c3bcd46)."""
    for name in ("Siera", "Tamihardja", "Perasuk", "Fadli", "Citra", "FFI", "Saiful", "3 jari"):
        assert name not in CARD_PROMPT, name
        assert name not in REFINE_PROMPT, name


def test_a_rejected_event_takes_its_searches_with_it() -> None:
    """wf_1927361bad088456f7a979cd: the other campus survived in searches."""
    from adrie_control_plane.footage.context import grounded_card, keep_story

    first = ContextCard(event="Rekaman Candapura", place="Candapura")
    for event in ("Grup Rektor UI", "Rekaman Candapura dan Grup Rektor UI"):
        refined = ContextCard(
            event=event,
            place="UI",
            queries=["mahasiswa ui", "rekaman Candapura"],
            related=[
                {"event": "klarifikasi", "query": "Rektor bicara"},
                {"event": "Grup UI", "query": "isi percakapan"},
                {"event": "rekaman", "query": "asal rekaman"},
            ],
        )
        kept = grounded_card(keep_story(refined, first), first, [])
        assert (kept.event, kept.place) == (first.event, first.place)
        assert kept.queries == ["rekaman Candapura"]
        assert [r.query for r in kept.related] == ["asal rekaman"]


def test_two_letter_initials_nobody_said_give_the_event_back() -> None:
    from adrie_control_plane.footage.context import grounded_card, keep_story

    first = ContextCard(event="Rekaman Candapura", place="Candapura")
    refined = ContextCard(
        event="Rekaman Candapura di UI", place="UI", queries=["mahasiswa ui", "rekaman Candapura"]
    )
    kept = grounded_card(keep_story(refined, first), first, [])
    assert (kept.event, kept.place) == (first.event, first.place)
    assert kept.queries == ["rekaman Candapura"]


def test_the_capital_that_opens_a_search_is_no_name() -> None:
    from adrie_control_plane.footage.context import grounded_card, keep_story

    first = ContextCard(
        people=[CardPerson(name="Budi Contoh")], event="Penipuan tiket GRUP", place="Jakarta"
    )
    refined = ContextCard(
        people=first.people,
        event=first.event,
        place="Istora",
        queries=["Klarifikasi Budi Contoh", "Penipuan di Istora"],
        related=[{"event": "Pengakuan Budi Contoh", "query": "Budi Contoh minta maaf"}],
    )
    kept = grounded_card(keep_story(refined, first), first, [])
    assert kept.place == "Jakarta" and kept.queries == ["Klarifikasi Budi Contoh"]
    assert [r.query for r in kept.related] == ["Budi Contoh minta maaf"]


def test_a_reworded_event_keeps_the_searches_its_own_titles_support() -> None:
    from adrie_control_plane.footage.context import grounded_card, keep_story

    first = ContextCard(event="Rekaman Candapura", place="Candapura")
    refined = ContextCard(
        event="Pengakuan Tara Rekaan",
        place="Candapura",
        queries=["Tara Rekaan minta maaf", "Rektor UI"],
    )
    titles = ["Tara Rekaan akui rekaman di Candapura"]
    kept = grounded_card(keep_story(refined, first, titles), first, titles)
    assert kept.event == first.event
    assert kept.queries == ["Tara Rekaan minta maaf"]


def test_a_refined_card_keeps_only_people_its_material_names() -> None:
    from adrie_control_plane.footage.context import grounded_card

    card = ContextCard(
        people=[
            CardPerson(name="Nama Asli", aliases=["Pria Topi"]),
            CardPerson(name="Budi Contoh", aliases=["Budi"]),
            CardPerson(name="Orang Luar", aliases=["Luar"]),
        ],
        queries=["Nama Asli viral", "Orang Luar Nama Asli", "Budi Contoh klarifikasi"],
        related=[
            {"event": "Orang Luar pidato", "query": "pidato Orang Luar"},
            {"event": "Klarifikasi", "query": "klarifikasi Budi"},
        ],
    )

    first = ContextCard(people=[CardPerson(name="Pria Topi")])
    kept = grounded_card(card, first, ["Heboh Nama Asli si pria topi, begini kata Budi Contoh"])

    assert [person.name for person in kept.people] == ["Nama Asli", "Budi Contoh"]
    assert kept.queries == ["Nama Asli viral", "Budi Contoh klarifikasi"]
    assert [event.query for event in kept.related] == ["klarifikasi Budi"]


def test_an_incident_takes_no_name_from_a_case_beside_it() -> None:
    """wf_46377350: one suspect was made of three women from three titles about the same wave of
    ticket fraud, and none of those titles spoke of the post or of anyone in it."""
    from adrie_control_plane.footage.context import grounded_card

    first = ContextCard(
        people=[CardPerson(name="korbanasli", aliases=["korban"], accounts=["@korbanasli"])],
        event="Penipuan tiket GRUP",
        place="Jakarta",
    )
    refined = ContextCard(
        people=[
            CardPerson(name="korbanasli", aliases=["PW"]),
            CardPerson(name="Rahayu", aliases=["R", "NF"]),
            CardPerson(name="Lestari", aliases=["Tari", "NF"]),
        ],
        event="Penipuan tiket GRUP oleh Rahayu",
        place="Istora",
        queries=["Rahayu tiket GRUP", "Lestari tiket GRUP", "NF tiket GRUP"],
    )
    beside = ["Rahayu diduga menipu korban tiket GRUP", "NF jual tiket GRUP", "PW diamankan"]
    linked = "korbanasli bertemu Lestari alias Tari soal tiket GRUP"

    kept = grounded_card(refined, first, [*beside, linked])

    assert [(p.name, p.aliases) for p in kept.people] == [
        ("korbanasli", []),
        ("Lestari", ["Tari"]),
    ]
    assert kept.queries == ["Lestari tiket GRUP"]
    assert (kept.event, kept.place) == (first.event, first.place)  # it named the wrong person


def test_a_described_subject_gets_a_real_name_only_from_a_linked_title() -> None:
    from adrie_control_plane.footage.context import grounded_card

    first = ContextCard(people=[CardPerson(name="pria bawa pedang"), CardPerson(name="Tuan Rumah")])
    refined = first.model_copy(
        update={"people": [CardPerson(name="Orang Baru", aliases=["pria bawa pedang"])]}
    )

    def subject(title: str) -> tuple[str, list[str]]:
        person = grounded_card(refined, first, [title]).people[0]
        return person.name, person.aliases

    assert subject("Orang Baru ditangkap") == ("pria bawa pedang", [])
    assert subject("Orang Baru datang ke\nTuan Rumah") == ("Orang Baru", ["pria bawa pedang"])


def test_a_commentary_still_takes_the_figures_its_titles_name() -> None:
    from adrie_control_plane.footage.context import grounded_card

    first = ContextCard(main_kind="commentary", people=[CardPerson(name="Komentator")])
    refined = first.model_copy(
        update={"people": [*first.people, CardPerson(name="Pejabat", aliases=["Pak Menteri"])]}
    )
    kept = grounded_card(refined, first, ["Pejabat bantah kritik"])
    assert kept.people == refined.people


def test_a_commentary_takes_an_accused_person_only_from_a_linked_title() -> None:
    """wf_800b34e3: two suspects of other cases joined the story of the one the post is about."""
    from adrie_control_plane.footage.context import grounded_card

    first = ContextCard(main_kind="commentary", people=[CardPerson(name="Budi Contoh")])
    refined = first.model_copy(
        update={
            "people": [
                *first.people,
                CardPerson(name="PW", role="terduga pelaku penipuan tiket"),
                CardPerson(name="Lestari", role="Tersangka?"),
                CardPerson(name="Kombes Contoh", role="Kabid Humas Polda"),
            ],
            "queries": ["PW penipu tiket", "Lestari tiket"],
        }
    )
    titles = ["PW diamankan warga", "Lestari rekan Budi Contoh", "Kombes Contoh angkat bicara"]
    kept = grounded_card(refined, first, titles)
    assert [p.name for p in kept.people] == ["Budi Contoh", "Lestari", "Kombes Contoh"]
    assert kept.queries == ["Lestari tiket"]


def test_an_incident_takes_no_detail_from_a_case_beside_it() -> None:
    """wf_70ee8eb1: the forged ID and the hall of another suspect's arrest joined this story."""
    from adrie_control_plane.footage.context import grounded_card

    first = ContextCard(
        people=[CardPerson(name="Budi Contoh")], event="Penipuan tiket GRUP", place="Indonesia"
    )
    refined = first.model_copy(
        update={"event": "Penipuan tiket GRUP di Istora dengan KTP palsu", "place": "Istora"}
    )

    def story(*titles: str) -> tuple[str, str]:
        kept = grounded_card(refined, first, titles)
        return kept.event, kept.place

    beside = "Penipuan tiket GRUP: wanita ber-KTP palsu diamankan di Istora"
    assert story(beside) == (first.event, first.place)
    assert story(beside, "Budi Contoh ditangkap di Istora") == (first.event, first.place)
    assert story("Budi Contoh pakai KTP palsu di Istora") == (refined.event, refined.place)
    talk = first.model_copy(update={"main_kind": "commentary"})
    said = refined.model_copy(update={"main_kind": "commentary"})
    assert grounded_card(said, talk, [beside]).event == refined.event


@pytest.mark.parametrize(
    ("name", "role", "reason"),
    [
        ("Budi Contoh", "terduga pelaku penipuan tiket", "story"),
        ("Budi Contoh", "Penipu tiket", "story"),
        ("Budi Contoh", "korban penipuan tiket", None),
        ("Budi Contoh", "pengacara tersangka", None),
        ("Budi Contoh", "pelaku usaha kuliner", None),  # a trader is accused of nothing
        ("HP", "tersangka pencurian", None),  # initials: no other caption can be asked for them
        ("Pria Bertopi", "pelaku pencurian", None),  # a description, not a name
        ("bocah", "pelaku penganiayaan hewan", None),
    ],
)
def test_a_clip_must_name_a_suspect_the_post_names(
    name: str, role: str, reason: str | None
) -> None:
    """wf_70ee8eb1: four clips of the same wave of fraud were kept, none of them on its suspect."""
    card = ContextCard(
        people=[CardPerson(name=name, role=role)], event="Penipuan tiket GRUP", place="Istora"
    )
    assert context_reason("Penipuan tiket GRUP di Istora, pelaku diamankan", card) == reason
    # A description alone is anybody (wf_995f40ec, wf_4cd57af9): it needs the event beside it.
    alone = "story" if name in ("HP", "Pria Bertopi", "bocah") else None
    assert context_reason(f"{name} bicara", card) == alone


@pytest.mark.parametrize(
    ("text", "general"),
    [
        ("Puluhan korban penipuan tiket GRUP melapor ke polisi", True),
        ("Ratusan orang laporkan penipuan tiket GRUP di Istora", True),
        ("Polisi menerima 14 laporan penipuan tiket GRUP", True),
        ("Korban penipuan tiket GRUP melapor, pelaku masih dicari", False),
        ("Korban melapor, wanita berinisial PW menipu tiket GRUP", False),
        ("Penipuan tiket GRUP: polisi tangkap seorang wanita usai laporan korban", False),
        ("Korban penipuan tiket GRUP menangis", False),  # nobody reports anything
        ("Korban investasi bodong melapor ke polisi", False),  # another kind of case
    ],
)
def test_general_reports_by_victims_may_stand_behind_a_named_suspects_story(
    text: str, general: bool
) -> None:
    """Operator, 2026-12-27: such clips are background, as long as they show no other suspect."""
    card = ContextCard(
        people=[CardPerson(name="Budi Contoh", role="terduga pelaku")],
        event="Penipuan tiket GRUP",
        place="Istora",
    )
    assert background_report(text, card) is general
    assert context_reason(text, card) == (None if general else "story")


@pytest.mark.parametrize(
    ("text", "general"),
    [
        ("Ratusan orang mengaku korban penipuan jastip tiket GRUP, polisi terima laporan", True),
        ("Penipuan tiket konser GRUP, Polda terima 14 laporan", True),
        ("14 korban penipuan tiket konser BANDLAIN lapor polisi", False),  # another concert
        ("Korban investasi GRUP melapor ke polisi", False),  # another kind of case
        ("Tiket GRUP dibeli oleh warga yang melapor ke panitia", False),  # "oleh" says nothing
        ("Korban lapor polisi usai penipuan tiket konser GRUP oleh scammer ini", False),
        ("Seorang wanita diduga melakukan penipuan tiket konser GRUP, korban melapor", False),
        ("Seorang perempuan yang diduga terlibat penipuan tiket GRUP dilaporkan", False),
        ("Mereka diduga menjadi korban penipuan tiket konser GRUP dan melapor", True),
        # Another accused person, in the words of the second review (2026-12-28).
        ("Polisi membekuk Rina Putri usai laporan penipuan tiket konser GRUP", False),
        ("Polisi menciduk Rina Putri terkait laporan penipuan tiket konser GRUP", False),
        ("Polisi menggerebek rumah Rina usai laporan penipuan tiket konser GRUP", False),
        ("Rina Putri dilaporkan ke polisi kasus penipuan tiket konser GRUP", False),
        ("Korban penipuan tiket konser GRUP laporkan Rina Putri ke Polda", False),
        ("DPO Rina Putri dalam laporan penipuan tiket konser GRUP", False),
        ("Rina divonis 3 tahun penjara atas laporan penipuan tiket konser GRUP", False),
        ("Calo tiket konser GRUP menipu, korban penipuan lapor polisi", False),
        ("Rina diduga\nmelakukan penipuan tiket konser GRUP, korban melapor", False),
        ("Rina diduga tipu pembeli, korban lapor penipuan tiket konser GRUP", False),
        ("Korban penipuan tiket konser GRUP melapor #scammertiket", False),
        ("Korban penipuan tiket konser GRUP melaporkan kasus ini ke polisi", True),
        ("Ratusan orang dilaporkan menjadi korban penipuan tiket konser GRUP", True),
        ("Polisi dalami kasus yang dilaporkan: penipuan tiket konser GRUP", True),
        ("Korban scam penipuan tiket konser GRUP melapor ke Polda", True),  # the act
    ],
)
def test_a_plainly_written_event_still_has_background_clips(text: str, general: bool) -> None:
    """wf_2f1de844: only capitalised words counted, so this event kept one word and no clip of
    72 could ever match two."""
    card = ContextCard(
        people=[CardPerson(name="Budi Contoh", role="terduga")],
        event="Polemik penipuan tiket konser GRUP oleh Budi",
        place="Indonesia",
    )
    assert background_report(text, card) is general


@pytest.mark.parametrize(
    ("text", "listed"),
    [
        ("DAFTAR NAMA PENIPU TIKET GRUP\n1. PW\n2. Budi Contoh", True),
        ("Daftar penipu tiket konser", True),
        ("LIST SCAMMER TIKET", True),
        ("Kumpulan nama-nama terduga pelaku jastip", True),
        ("Deretan 5 tersangka penipuan tiket", True),
        ("Daftar lengkap nama-nama akun penipu tiket", True),
        ("Daftar nama/akun penipu tiket", True),
        ("List: penipu tiket", True),
        ("Nama-nama penipu tiket GRUP", True),
        ("Blacklist penipu tiket", True),
        ("Daftar akun penipuan tiket GRUP", True),
        ("Daftar nama DPO penipuan tiket", True),
        ('TOP 3 SCAMMER "TIKET GRUP" OF THE YEAR', True),
        ("Budi Contoh masuk dalam daftar buron polisi", False),
        ("Polisi masukkan Budi Contoh ke daftar buron", False),
        ("Budi Contoh masuk\ndaftar tersangka polisi", False),
        ("Deretan fakta kasus tersangka Budi Contoh", False),
        ("Daftar aset milik tersangka Budi Contoh", False),
        ("Korban daftar ulang laporan penipu tiket", False),
        ("Daftar korban penipuan Budi Contoh", False),  # victims, not the accused
        ("Budi Contoh, terduga penipu tiket GRUP, mengaku", False),
        ("Tersangka masuk daftar pencarian orang", False),
        ("Cara daftar jadi agen: pelaku usaha wajib tahu", False),
    ],
)
def test_a_list_of_accused_people_is_told_from_a_story(text: str, listed: bool) -> None:
    assert lists_accused(text) is listed


@pytest.mark.parametrize(
    ("text", "general"),
    [
        ("Puluhan korban penipuan tiket konser GRUP melapor ke polisi", True),
        ("Puluhan korban penipuan tiket konser BANDLAIN melapor ke polisi", False),
        ("Korban penipuan investasi di Jakarta melapor ke polisi", False),
    ],
)
def test_the_capital_that_opens_the_event_makes_no_word_its_own(text: str, general: bool) -> None:
    card = ContextCard(
        people=[CardPerson(name="Budi Contoh", role="terduga")],
        event="Penipuan tiket konser GRUP oleh Budi",
        place="Jakarta",
    )
    assert background_report(text, card) is general


@pytest.mark.parametrize(
    ("text", "general"),
    [
        ("Penipuan Jastip Tiket Konser GRUP 79 Penggemar Jadi Korban", True),
        ("Penipuan Tiket GRUP Istora: 56 Korban, Rp1,8 Miliar", True),
        ("118 orang diduga tertipu, penipuan tiket konser GRUP", True),
        ("Puluhan orang menjadi korban dugaan penipuan tiket konser GRUP", True),
        ("Korban penipuan tiket konser GRUP mencapai lebih dari 80 orang", True),
        ("Jadi korban penipuan tiket konser GRUP? Lakukan hal ini", False),  # counts nobody
        ("Rugi Rp500 juta, korban penipuan tiket konser GRUP menangis", False),  # counts money
        ("56 korban penipuan tiket konser BANDLAIN", False),  # another concert
        ("Puluhan korban penipuan tiket konser GRUP geruduk kantor polisi", True),
        ("80 orang diduga mengalami kerugian, 80 korban penipuan tiket konser GRUP", True),
        # Another accused party, in the words of wf_25aeecbf's captions.
        (
            "Pasangan suami istri yang diduga menawarkan tiket konser GRUP, 80 korban penipuan",
            False,
        ),
        ("40 Korban Dugaan Penipuan Tiket Konser GRUP Geruduk Kantor Biro Travel", False),
        ("Rumah Rina Digeledah, 118 korban penipuan tiket konser GRUP", False),
        ("56 korban penipuan tiket konser GRUP, seorang wanita diamankan", False),
        # From the review of this rule.
        ("Korban penipuan tiket konser GRUP mencapai 79 penggemar", True),
        ("Rugi Rp. 500.000 jadi korban penipuan tiket konser GRUP", False),  # money again
        ("Penipuan tiket konser GRUP, puluhan fans tertipu oleh Jastip Mawar", False),
        ("79 fans jadi korban penipuan tiket konser GRUP, Rina diduga menjadi otaknya", False),
        ("79 fans jadi korban penipuan tiket konser GRUP, Rina diduga jadi otaknya", False),
        ("79 fans korban penipuan tiket konser GRUP, Rina diduga kuat telah menawarkan", False),
        ("79 fans jadi korban penipuan tiket konser GRUP, Rina diduga jual tiket palsu", False),
        ("79 fans jadi korban penipuan tiket konser GRUP, sosok Rina jadi sorotan", False),
        ("79 fans jadi korban penipuan tiket konser GRUP milik Rina, pemilik jastip", False),
    ],
)
def test_a_count_of_victims_is_background_without_a_report(text: str, general: bool) -> None:
    """Operator, 2026-12-28: news that only counts the victims says nothing about a suspect."""
    card = ContextCard(
        people=[CardPerson(name="Budi Contoh", role="terduga")],
        event="Polemik penipuan tiket konser GRUP oleh Budi",
        place="Indonesia",
    )
    assert background_report(text, card) is general


def test_only_a_named_suspects_story_has_background_clips() -> None:
    text = "Puluhan korban penipuan tiket GRUP melapor ke polisi"
    event = ContextCard(event="Penipuan tiket GRUP")
    victim = event.model_copy(update={"people": [CardPerson(name="Budi Contoh", role="korban")]})
    named = event.model_copy(update={"people": [CardPerson(name="Budi Contoh", role="terduga")]})
    assert not background_report(text, event) and not background_report(text, victim)
    assert not background_report(f"{text}, Budi Contoh dicari", named)  # it is about them
    # A commentary has its own rule, so none of its clips is marked as background either.
    assert not background_report(text, named.model_copy(update={"main_kind": "commentary"}))


def _people(*names: str) -> ContextCard:
    return ContextCard(people=[CardPerson(name=name) for name in names])


def test_round_two_never_swaps_the_posts_subject() -> None:
    from adrie_control_plane.footage.context import keep_story

    card = _people("wanita di loket")

    def names(refined: ContextCard) -> list[str]:
        return [person.name for person in keep_story(refined, card).people]

    assert names(_people("Orang Lama")) == ["wanita di loket", "Orang Lama"]
    assert names(_people("Saksi", "Wanita di loket")) == ["Wanita di loket", "Saksi"]
    assert names(ContextCard()) == ["wanita di loket"]
    named = ContextCard(people=[CardPerson(name="Nama Asli", aliases=["wanita di loket"])])
    assert keep_story(named, card) == named  # the titles gave the subject a real name
    assert keep_story(named, ContextCard()) == named


@pytest.mark.parametrize(
    ("event", "place", "kept"),
    [
        ("Kasus penipuan tiket konser", "Indonesia", False),  # wf_9c80e563: vaguer than the post
        ("Penipuan tiket GRUP di Surabaya", "Surabaya", False),  # another case of the same artist
        ("Tiket konser GRUP ditukar dengan KTP palsu", "Istora", True),  # the same, more exact
    ],
)
def test_round_two_only_makes_the_event_more_exact(event: str, place: str, kept: bool) -> None:
    from adrie_control_plane.footage.context import keep_story

    card = ContextCard(event="tiket GRUP ditukar dengan KTP palsu", place="Jakarta")
    refined = ContextCard(event=event, place=place)
    story = keep_story(refined, card)
    assert (story.event, story.place) == ((event, place) if kept else (card.event, card.place))
    vague = ContextCard(event="Kasus penipuan", place="Indonesia")
    assert keep_story(refined, vague).event == event  # nothing to lose
    talk = card.model_copy(update={"main_kind": "commentary"})
    assert keep_story(refined, talk).event == event  # its events are the ones it discusses


def test_the_words_that_tell_the_event_apart_leave_out_names_and_filler() -> None:
    from adrie_control_plane.footage.context import event_words

    vague = ContextCard(event="Kasus penipuan jastip tiket konser", place="Indonesia")
    assert event_words(vague) == set()  # wf_9c80e563: every clip of the story was turned away
    clear = ContextCard(
        people=[CardPerson(name="Budi Contoh")],
        event="Budi Contoh menukar tiket dengan KTP palsu",
        place="Istora",
    )
    assert event_words(clear) == {"ktp", "istora"}


def test_the_prompts_hold_the_card_to_the_posts_own_story() -> None:
    assert "transcript" in CARD_PROMPT and "post_card_text" in CARD_PROMPT
    assert "never take a name" in CARD_PROMPT
    assert "same event" in REFINE_PROMPT


def _meeting(**overrides: object) -> ContextCard:
    """A streamer meets two singers: the shape of the first story with several people."""
    fields: dict[str, object] = {
        "people": [
            {"name": "Nadirspeed", "role": "streamer", "aliases": ["nadir"]},
            {"name": "Melati", "role": "penyanyi", "aliases": ["melati"]},
            {"name": "Kirana", "role": "penyanyi"},
        ],
        "event": "Pertemuan Nadirspeed dengan Melati dan Kirana dari Starlight saat Tur Asia",
        "place": "Korea Selatan",
        "queries": ["Nadirspeed Melati Kirana", "Nadirspeed Starlight"],
        "related": [
            {
                "kind": "moment",
                "event": "Nadirspeed berpidato dalam bahasa Indonesia",
                "query": "Nadirspeed pidato Indonesia",
                "link": "Ia sudah lama belajar bahasa Indonesia.",
            },
            {
                "kind": "person",
                "event": "Melati tampil di panggung bersama Starlight",
                "query": "Melati Starlight",
                "link": "Menunjukkan siapa yang ia temui.",
            },
            {
                "kind": "place",
                "event": "Nadirspeed keliling Korea dalam Tur Asia",
                "query": "Nadirspeed Tur Asia Korea",
                "link": "Pertemuan itu terjadi di tengah perjalanan ini.",
            },
        ],
    }
    return ContextCard.model_validate({**fields, **overrides})


def test_an_angle_reads_its_kind_and_link() -> None:  # spec 2026-12-29, 1
    read = ContextCard.model_validate(
        {"related": [{"event": "a", "query": "a"}, {"query": "b", "kind": "Crowd", "link": None}]}
    )
    assert [(r.kind, r.link) for r in read.related] == [("moment", ""), ("moment", "")]
    assert [r.kind for r in _meeting().related] == ["moment", "person", "place"]


def test_a_story_is_wide_when_nobody_on_it_is_accused() -> None:  # spec 2026-12-29, 2
    assert wide_story(_meeting())
    assert not wide_story(_meeting(main_kind="commentary"))
    people = [{"name": "Nadirspeed"}, {"name": "Seorang pria", "role": "terduga pelaku"}]
    assert not wide_story(_meeting(people=people))
    assert not wide_story(ContextCard())


def test_an_angle_is_searched_only_with_a_link_and_a_person_only_when_several() -> None:
    several = planned_angles(_meeting(), several=True)
    assert [r.kind for r in several.related] == ["moment", "person", "place"]
    alone = planned_angles(_meeting(), several=False)
    assert [r.kind for r in alone.related] == ["moment", "place"]
    bare = _meeting(related=[{"event": "a", "query": "Nadirspeed a"}])
    assert planned_angles(bare, several=True).related == []
    talk = bare.model_copy(update={"main_kind": "commentary"})
    assert planned_angles(talk, several=True) == talk


def test_round_two_keeps_the_first_angles_and_fills_up_to_six() -> None:
    first = _meeting()
    more = [{"query": f"Nadirspeed {i}", "link": "x"} for i in range(5)]
    refined = _meeting(related=[{"query": "melati starlight", "link": "lain"}, *more])
    kept = with_first_angles(refined, first).related
    assert kept[:3] == first.related
    assert [r.query for r in kept[3:]] == ["Nadirspeed 0", "Nadirspeed 1", "Nadirspeed 2"]


@pytest.mark.parametrize(
    ("caption", "query", "event"),
    [
        ("Nadirspeed ngobrol sama Melati!", "Nadirspeed pidato Indonesia", True),
        ("Nadir ketemu personel Starlight", "Nadirspeed pidato Indonesia", True),
        ("Nadirspeed pidato pakai bahasa Indonesia", "Nadirspeed pidato Indonesia", False),
        # The angle's own words and the place never make the event.
        ("Nadirspeed Tur Asia: hari kedua di Korea", "Nadirspeed Tur Asia Korea", False),
        ("Melati dan Kirana Starlight di panggung", "Melati Starlight", False),
        ("anything an event search finds", "Nadirspeed Starlight", True),
    ],
)
def test_a_caption_tells_the_event_or_another_moment(  # spec 2026-12-29, 4
    caption: str, query: str, event: bool
) -> None:
    assert tells_event(caption, _meeting(), query) is event


@pytest.mark.parametrize(
    ("caption", "query", "named"),
    [
        ("Melati Starlight fancam", "Melati Starlight", True),
        ("Melati cantik banget", "Melati Starlight", False),  # a first name alone
        ("Starlight di panggung", "Melati Starlight", False),
        ("Melati NCT fancam", "Melati NCT", True),  # a group of three letters
        ("Melati Starlight fancam", "Nadirspeed pidato Indonesia", False),  # another search
        ("Melati Starlight fancam", "Nadirspeed Starlight", False),
    ],
)
def test_another_person_passes_only_from_their_own_search(  # spec 2026-12-29, 5
    caption: str, query: str, named: bool
) -> None:
    angle = {"kind": "person", "query": "Melati NCT", "link": "x"}
    card = _meeting(related=[*_meeting().model_dump()["related"], angle])
    assert names_angle_person(caption, card, query) is named


def test_a_group_written_into_an_alias_still_says_who_is_meant() -> None:
    people = [{"name": "Nadirspeed"}, {"name": "Melati", "aliases": ["Melati Starlight"]}]
    card = _meeting(people=people)
    assert names_angle_person("Melati Starlight fancam", card, "Melati Starlight")
    assert not names_angle_person("Melati cantik banget", card, "Melati Starlight")


def test_the_word_that_opens_the_event_is_no_sign_of_it() -> None:
    card = _meeting(event="Pertemuan Nadirspeed dengan Melati di Seoul")
    assert not tells_event("Pertemuan Nadirspeed dengan fans", card, "Nadirspeed pidato Indonesia")


def test_a_clip_no_event_search_found_must_tell_the_event_itself() -> None:
    assert not tells_event("Nadirspeed makan siang", _meeting(), "ocr_trace", searched=False)
    assert tells_event("Nadirspeed dan Melati", _meeting(), "ocr_trace", searched=False)


def test_a_stored_event_with_nothing_distinctive_in_common_is_another_one() -> None:
    card = _meeting(event="Nadirspeed bertemu Melati di Seoul", place="Seoul")
    names = ["nadirspeed", "melati"]
    assert not another_event(card, card.event, names)  # one word is all this event has
    assert another_event(card, "Nadirspeed dan Melati di Busan 2026", names)


def test_a_card_that_is_not_wide_has_no_angles() -> None:
    accused = _meeting(people=[{"name": "Nadirspeed", "role": "tersangka"}, {"name": "Melati"}])
    assert angle_of(_meeting(), "melati  starlight") is not None
    assert angle_of(accused, "Melati Starlight") is None
    assert not names_angle_person("Melati Starlight fancam", accused, "Melati Starlight")


def test_the_prompts_ask_for_angles_with_a_link() -> None:
    for word in ('"kind"', '"link"', "moment", "person", "place", "after", "public figure"):
        assert word in CARD_PROMPT, word
    assert '"link"' in REFINE_PROMPT


TAXI = ContextCard(
    people=[
        CardPerson(
            name="supir taksi zz5570",
            role="terduga",
            aliases=["supirtaksizz5570", "pengemudi taksi"],
        )
    ],
    event="Insiden tabrakan dan pemukulan oleh pengemudi taksi ZZ5570 di Jalan Margonda, Depok",
    place="Jalan Margonda, Depok",
)


def test_a_job_does_not_name_an_accused_person() -> None:
    # wf_995f40ec: "pengemudi taksi" was an alias of the driver a post accused, so a quarrel with
    # another taxi elsewhere filled 30 of the draft's 62 seconds, also while the voice said
    # who threw the punch.
    other = "Aksi seorang pengemudi taksi di kawasan Gelora Bung Karno membahayakan pengguna jalan."
    assert context_reason(other, TAXI) == "story"
    assert not names_subject(norm(other), TAXI)


def test_an_accused_person_is_still_found_by_number_or_by_job_and_event() -> None:
    assert context_reason("Supir taksi ZZ5570 pukul warga", TAXI) is None
    told = "Pengemudi taksi diduga pukul warga di Margonda, Depok"
    assert context_reason(told, TAXI) is None and names_subject(norm(told), TAXI)


def test_an_incident_on_some_road_is_not_the_event() -> None:
    truck = "Truk menyerempet mobil di jalan raya. Insiden tersebut terjadi karena sopir mengantuk"
    assert context_reason(truck, TAXI) == "story"


def test_a_job_still_names_a_person_nobody_accuses() -> None:
    trader = ContextCard(
        people=[CardPerson(name="pedagang KRL", role="pedagang", aliases=["pedagang"])],
        event="Pedagang membawa barang dagangan di KRL",
    )
    assert names_subject(norm("Suasana KRL jadi pasar, pedagang menuju Jakarta"), trader)


def test_the_street_of_an_accused_story_is_not_its_event() -> None:
    # 2026-12-29: "Depok" and "Margonda" alone passed 33 clips of that street as the event, among
    # them another fight and another accident.
    for other in (
        "Pagi hari di Jalan Margonda, Depok. Lalu lintas mulai ramai",
        "Pemotor serobot trotoar di Margonda, Depok, lalu memprotes warga",
    ):
        assert context_reason(other, TAXI) == "story"
    assert context_reason("Tabrakan taksi di Margonda Depok, sopir pukul warga", TAXI) is None


def test_a_street_still_tells_a_story_that_accuses_nobody() -> None:
    flood = ContextCard(event="Banjir di Jalan Margonda, Depok", place="Jalan Margonda, Depok")
    assert context_reason("Jalan Margonda Depok tergenang", flood) is None


def test_a_clip_from_before_the_event_does_not_tell_it() -> None:
    card = TAXI.model_copy(update={"when": "Rabu, 28 Desember 2026, pukul 20.02"})
    assert before_event("2026-12-20T03:00:00Z", card)
    assert not before_event("2026-12-28T13:20:00Z", card)
    assert not before_event(None, card)
    # One moment is one day, however its zone is written: 28 December in Jakarta.
    assert not before_event("2026-12-27T20:00:00Z", card)
    assert not before_event("2026-12-27T12:00:00-08:00", card)
    assert not before_event("2026-12-20T03:00:00Z", TAXI)  # the card gives no day


ALIKE = TAXI.model_copy(
    update={
        "when": "Rabu, 28 Desember 2026, pukul 20.02",
        "related": [
            RelatedEvent(
                kind="alike",
                event="Insiden lain",
                query="taksi biru laut viral",
                shares="Biru Laut",
            )
        ],
    }
)


@pytest.mark.parametrize(
    ("caption", "label"),
    [
        ("Taksi Biru Laut tertabrak kereta di Bekasi Timur", "Bekasi Timur"),
        (
            "Aksi sopir taksi #birulaut ugal-ugalan di kawasan Gelora Bung Karno",
            "Gelora Bung Karno",
        ),
        ("Kecelakaan taksi Biru Laut pada 27 April 2026 jadi sorotan", "27 April 2026"),
        # The town behind an estate's name comes before a place the caption recalls.
        (
            "Taksi Biru Laut kecelakaan di kawasan Metland Cyber City, Tangerang, Banten. Mei lalu"
            " taksinya tertabrak kereta di Bekasi Timur",
            "Tangerang",
        ),
        ("Taksi Biru Laut kecelakaan di Rumah Tersangka, Korban Selamat", None),
        # An incident of no told kind may be another kind of case (operator, 2026-12-30).
        ("Insiden taksi Biru Laut pada 27 April 2026 jadi sorotan", None),
        # The same street on another day is another event; on no day at all nobody can tell.
        ("Taksi Biru Laut menabrak pagar di Margonda, 3 Mei 2026", "3 Mei 2026"),
        ("Taksi Biru Laut menabrak mobil di Margonda", None),
        ("Taksi Biru Laut menabrak mobil 28 Desember 2026", None),
        ("Taksi Biru Laut menabrak mobil, viral di media sosial", None),
        ("Promo taksi Biru Laut di Bekasi Timur", None),
        ("Taksi kuning tertabrak kereta di Bekasi Timur", None),
        ("Daftar nama penipu taksi Biru Laut, insiden di Bekasi", None),
        ("Sopir Taksi Biru Laut Mabuk Bikin Ribut Di Jalan. Viral", None),
    ],
)
def test_an_alike_event_is_context_only_when_it_says_where_or_when(
    caption: str, label: str | None
) -> None:
    assert separate_event(caption, ALIKE) == label


def test_a_card_without_an_alike_search_has_no_context() -> None:
    assert separate_event("Taksi Biru Laut tertabrak kereta di Bekasi Timur", TAXI) is None


def test_the_card_prompt_asks_for_an_alike_event() -> None:
    for word in ('"alike"', '"shares"'):
        assert word in CARD_PROMPT, word


def test_an_own_post_about_the_event_needs_no_name() -> None:
    # The poster's first post named neither taxi nor street, only what was done (2026-12-29).
    card = TAXI.model_copy(update={"spoken": ["taksi", "nabrak", "nonjok"]})
    main = "2026-12-29T04:54:00Z"
    words = "KELAKUAN SUPIR KAYAK PREMAN. DIA YG NABRAK, DIA YG NONJOK!"
    assert own_report(words, "2026-12-28T13:20:00Z", main, card)
    assert not own_report(words, "2026-12-20T13:20:00Z", main, card)  # too long before
    assert not own_report(words, None, main, card)
    assert not own_report("Survived the flight marathon", "2026-12-28T13:20:00Z", main, card)


@pytest.mark.parametrize(
    ("caption", "place"),
    [
        ("Sopir Taksi Biru Laut Ditabrak di Tomang Akhirnya Minta Maaf", "Tomang"),
        ("SOPIR TAKSI BIRU LAUT MENABRAK DI BEKASI TIMUR USAI VIRAL", "BEKASI TIMUR"),
        ("Taksi Biru Laut menabrak di Gelora Bung Karno", "Gelora Bung Karno"),
        ("Sopir taksi Biru Laut mabuk di sekitaran GBK. tapi ditegur", "GBK"),
        ("Taksi Biru Laut menabrak Anak di Bawah Umur, Sopir Jadi Tersangka", None),
    ],
)
def test_a_place_ends_where_the_rest_of_the_title_starts(caption: str, place: str | None) -> None:
    assert separate_event(caption, ALIKE) == place


# A card whose event itself holds the company's name refused every clip: the name stands in each
# of their captions, so each seemed to be at this event's place (blind test, 2026-12-29).
@pytest.mark.parametrize(
    ("event", "place", "shares", "caption", "label"),
    [
        (
            "Tabrakan oleh sopir taksi Biru Laut di Jalan Margonda, Depok",
            "Jalan Margonda, Depok",
            ["Biru Laut"],
            "Taksi Biru Laut tertabrak kereta di Bekasi Timur",
            "Bekasi Timur",
        ),
        (
            "Tabrakan oleh sopir taksi Biru Laut di Jalan Margonda, Depok",
            "Jalan Margonda, Depok",
            ["Biru Laut"],
            "Taksi #birulaut menabrak mobil di Margonda",
            None,
        ),
        # The town stays this event's place though it is also a word of the police's name.
        (
            "Pencurian diungkap polisi",
            "Pandu, Sukamaju",
            ["Polres Sukamaju"],
            "Polres Sukamaju ungkap pencurian di Sukamaju",
            None,
        ),
        (
            "Pencurian diungkap polisi",
            "Pandu, Sukamaju",
            ["Polres Sukamaju"],
            "Polres Sukamaju ungkap pencurian di Tebalo",
            "Tebalo",
        ),
        # The company is no place, and neither is the word after its name.
        (
            "Keributan di Kopi Senja",
            "Kopi Senja, Malang",
            ["Kopi Senja"],
            "Keributan di Kopi Senja Kata Pemilik",
            None,
        ),
        (
            "Keributan di Kopi Senja",
            "Kopi Senja, Malang",
            ["Kopi Senja"],
            "Keributan di Kopi Senja Bekasi",
            "Bekasi",
        ),
    ],
)
def test_the_company_name_is_no_place_of_the_event(
    event: str, place: str, shares: list[str], caption: str, label: str | None
) -> None:
    card = ContextCard(
        event=event,
        place=place,
        related=[{"kind": "alike", "event": "Insiden lain", "query": "viral", "shares": shares}],
    )
    assert separate_event(caption, card) == label


@pytest.mark.parametrize(
    "words",
    ["Dunia Hiburan", "Titik Kebakaran", "AppStore", "Venue", "Hadapan Polisi", "KPK", "H Mulai"],
)
def test_a_word_after_di_that_is_no_place(words: str) -> None:
    assert separate_event(f"Korban kecelakaan taksi Biru Laut bicara di {words}", ALIKE) is None


# The operator, 2026-12-30: another incident may only enter when it is the same kind of case, and
# for a fraud the same thing was sold.
@pytest.mark.parametrize(
    ("event", "caption", "label"),
    [
        (
            "Polemik penipuan tiket konser Bintang Tujuh oleh terduga pelaku",
            "Penipuan tiket konser Bintang Tujuh di Bandung, puluhan orang jadi korban",
            "Bandung",
        ),
        (
            "Polemik penipuan tiket konser Bintang Tujuh oleh terduga pelaku",
            "Penggemar Bintang Tujuh jadi korban kecelakaan di Bandung",
            None,
        ),
        (
            "Polemik penipuan tiket konser Bintang Tujuh oleh terduga pelaku",
            "Penipuan album Bintang Tujuh di Bandung, puluhan orang jadi korban",
            None,
        ),
        (
            "Pencurian motor penonton Bintang Tujuh",
            "Penipuan tiket konser Bintang Tujuh di Bandung, puluhan orang jadi korban",
            None,
        ),
        # An event of no known kind has nothing to be the same as.
        (
            "Pertemuan penggemar Bintang Tujuh",
            "Penipuan tiket konser Bintang Tujuh di Bandung, puluhan orang jadi korban",
            None,
        ),
    ],
)
def test_another_incident_is_the_same_kind_of_case(
    event: str, caption: str, label: str | None
) -> None:
    shares = ["Bintang Tujuh"]
    card = ContextCard(
        event=event,
        related=[{"kind": "alike", "event": "Insiden lain", "query": "viral", "shares": shares}],
    )
    assert separate_event(caption, card) == label


def test_a_brawl_is_the_same_kind_as_a_beating() -> None:
    caption = "Insiden adu jotos sopir taksi Biru Laut di Kalibata"
    assert separate_event(caption, ALIKE) == "Kalibata"


def test_a_statement_against_a_kind_of_case_tells_no_incident() -> None:
    card = ContextCard(
        event="Pelecehan dan kekerasan seksual mahasiswa Kampus Biru",
        related=[{"kind": "alike", "event": "Lain", "query": "viral", "shares": ["Kampus Biru"]}],
    )
    said = "Rektor Kampus Biru di Bandung: kita lawan {}"
    assert separate_event(said.format("kekerasan seksual"), card) is None
    assert separate_event(said.format("pelecehan"), card) == "Bandung"


# The second blind test (2026-12-30): each clip read wrong had a word after "di" that names no
# place, and two of them told the story itself.
@pytest.mark.parametrize(
    ("words", "place"),
    [
        ("di Rumah Tersangka Pengeroyokan Siswi", None),
        ("di FH, komisi panggil rektor", None),
        ("DI TAKSIR RATUSAN JUTA", None),
        ("di Kampus, ini kata mahasiswa", None),
        ("di Luar Negeri", None),
        ("di BEKASI TIMUR", "BEKASI TIMUR"),
        ("di Tomang Akhirnya Minta Maaf", "Tomang"),
        ("di Kampus lalu di Kalibata", "Kalibata"),
        ("di kawasan GBK", "GBK"),
    ],
)
def test_only_a_known_name_is_a_place(words: str, place: str | None) -> None:
    assert separate_event(f"Kecelakaan taksi Biru Laut {words}", ALIKE) == place


# Nine of twelve new stories had no known kind of case, so nothing could be the same as they are
# (third test, 2026-12-30).
@pytest.mark.parametrize(
    ("event", "caption"),
    [
        ("Bus Biru Laut bertabrakan di jalan layang", "Bus Biru Laut menabrak pagar"),
        ("Seorang pria menampar petugas Biru Laut", "Petugas Biru Laut dicekik"),
        ("Petugas Biru Laut memeras pengemis", "Petugas Biru Laut diduga lakukan pungli"),
        ("Robohnya gerai Biru Laut", "Atap gerai Biru Laut ambruk"),
        ("Pesawat Biru Laut jatuh", "Pesawat Biru Laut tergelincir"),
        ("Perampok menodong kasir Biru Laut", "Gerai Biru Laut dirampok"),
    ],
)
def test_common_kinds_of_case_are_known(event: str, caption: str) -> None:
    alike = {"kind": "alike", "event": "Lain", "query": "viral", "shares": ["Biru Laut"]}
    card = ContextCard(event=event, related=[alike])
    assert separate_event(f"{caption} di Bekasi", card) == "Bekasi"


# Two blind raters called a theft or a snatched phone beside a robbery another kind of case
# (fourth test, 2026-12-30).
@pytest.mark.parametrize("told", ["Pencurian di gerai", "Karyawan korban begal"])
def test_a_theft_or_a_snatching_is_no_robbery(told: str) -> None:
    alike = {"kind": "alike", "event": "Lain", "query": "viral", "shares": ["Biru Laut"]}
    card = ContextCard(event="Pria merampok gerai Biru Laut", related=[alike])
    assert separate_event(f"{told} Biru Laut di Bekasi", card) is None
    assert separate_event("Biru Laut dirampok di Bekasi", card) == "Bekasi"


def _shared(own: list[str], *others: dict[str, Any], **card: Any) -> ContextCard:
    alike = {"kind": "alike", "event": "Insiden serupa", "query": "supir taksi arogan"}
    return ContextCard.model_validate(
        {
            "event": "Tabrakan dan pemukulan oleh supir taksi ZZ5570 di Jalan Margonda, Depok",
            "place": "Jalan Margonda, Depok",
            "related": [{**alike, "shares": own}, *others],
            **card,
        }
    )


PROFILE = {
    "kind": "person",
    "event": "Profil layanan taksi Birulaut Indonesia",
    "query": "layanan taksi birulaut",
    "shares": ["birulaut", "birulautindonesia"],
}


def test_a_kind_of_thing_is_no_company_and_its_neighbour_names_it() -> None:
    # wf_8b4d1954: the alike search shared "armada taksi", the company stood one line below, and
    # ten clips of the company's other accidents were refused.
    alike = alike_event(_shared(["taksi", "armada taksi"], PROFILE))
    assert alike is not None and alike.shares == ["Birulaut"]
    assert alike.query == "Birulaut supir taksi arogan"  # a search without the name finds others


def test_an_alike_search_that_names_its_company_stays_as_it_is() -> None:
    card = _shared(["taksi", "Kopi Senja", "taksi biru"], PROFILE)
    alike = alike_event(card)
    assert alike is not None and alike.shares == ["Kopi Senja", "taksi biru"]
    assert alike.query == "Kopi Senja supir taksi arogan"
    assert ContextCard.model_validate(card.model_dump()) == card  # read back unchanged


@pytest.mark.parametrize(
    "other",
    [
        {**PROFILE, "shares": ["armada taksi listrik", "Taksi Listrik"]},
        {**PROFILE, "shares": ["supir"]},  # a plain word no text of the card writes as a name
        {**PROFILE, "shares": ["Polres Depok"]},  # stands in the news of any case
        {**PROFILE, "shares": ["Budi Santoso"]},  # one of the people
    ],
)
def test_a_neighbour_that_names_no_company_lends_nothing(other: dict[str, Any]) -> None:
    people = [{"name": "Budi Santoso", "role": "korban"}]
    card = _shared(["armada taksi"], other, people=people)
    assert alike_event(card) is None
    assert separate_event("Taksi Biru Laut tertabrak kereta di Bekasi Timur", card) is None


@pytest.mark.parametrize(
    "written", ["Biru Laut", "#birulaut", "BiruLaut", "biru_laut", "Biru-Laut"]
)
def test_a_company_is_found_however_its_name_is_spaced(written: str) -> None:
    for name in ("Biru Laut", "Birulaut"):
        card = _shared([name])
        assert separate_event(f"Taksi {written} tertabrak kereta di Tebet", card) == "Tebet"
        assert separate_event(f"Taksi tertabrak kereta di {written} Tebet", card) == "Tebet"
        assert separate_event("Taksi biru di laut tertabrak kereta di Tebet", card) is None


@pytest.mark.parametrize(
    ("material", "kept"),
    [
        ('{"caption": "Taksi ini ugal\\nBirulaut lagi"}', True),
        ('{"caption": "tolong @id.birulaut"}', True),
        ('{"caption": "Taksi ini ugal di jalan"}', False),
        ('{"caption": "Kampung Birulautan"}', False),
    ],
)
def test_a_company_the_post_never_names_is_searched_for_nothing(material: str, kept: bool) -> None:
    card = _shared(["Birulaut", "Biru Laut Taxi"], PROFILE)
    named = named_company(card, material)
    assert (alike_event(named) is not None) is kept
    assert [r for r in named.related if r.kind != "alike"] == [card.related[1]]
