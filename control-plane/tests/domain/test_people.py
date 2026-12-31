"""Who a story may show, and when the voice says their name (spec 2026-12-31 person cut-outs)."""

from __future__ import annotations

import pytest

from adrie_control_plane.domain.narration import NarrationScript, ScriptBeat
from adrie_control_plane.domain.people import may_be_shown, mentions, said_names


def _script(*lines: str) -> NarrationScript:
    beats = ("main", "footage", "outro")
    return NarrationScript(
        beats=[ScriptBeat(beat=b, text=t) for b, t in zip(beats, lines, strict=False)]
    )


@pytest.mark.parametrize(
    ("role", "description"),
    [
        ("suspect", "A welder arrested for burglary."),
        ("Alleged mistress and espionage suspect", ""),
        ("warga", "Terduga pelaku pencurian di toko."),
        ("tersangka", ""),
        ("victim in a child abuse case", "A child whose case sparked protests."),
        ("korban kekerasan", "Seorang siswi yang tewas."),
        ("victim of bullying", "A student whose case is a warning."),
        ("pelajar yang meninggal", ""),
        ("warga", "Remaja 16 tahun yang viral."),
        ("resident", "A 15-year-old who went viral."),
        ("korban", "Korban perundungan di sekolah, seorang siswa SMP."),
        ("warga", "Warga Bekasi berusia 15 tahun yang viral."),
        ("Victim", "Bullied for a year at the school where he is a student."),
        ("korban di bawah umur", ""),
        ("underage victim", ""),
        ("warga", "Pelakunya ternyata sudah lama dicari."),
        ("warga", "Terseret dugaan penipuan."),
        ("resident", "Allegedly involved in the fraud."),
        ("warga", "Diamankan polisi di rumahnya."),
    ],
)
def test_nobody_accused_and_no_child_is_shown(role: str, description: str) -> None:
    assert not may_be_shown(role, description)


@pytest.mark.parametrize(
    ("role", "description"),
    [
        ("Governor", "The governor who made a statement while schoolchildren struggle to breathe."),
        ("Indonesian presenter", "Intervened to protect a toddler during an argument."),
        ("24-year-old school principal", "A 24-year-old appointed principal of a school."),
        ("member of a group", "One of the K-pop group members."),
        ("streamer", ""),
    ],
)
def test_a_child_in_the_story_does_not_hide_an_adult(role: str, description: str) -> None:
    assert may_be_shown(role, description)


def test_only_people_the_script_says_are_asked_about_in_spoken_order() -> None:
    script = _script("Speed ketemu Mira di jalan.", "Lalu Tara ikut tertawa.")

    names = said_names(script, ["Tara Wijaya", "IShowSpeed", "Mira", "Bagas"], [])

    assert names == ["IShowSpeed", "Mira", "Tara Wijaya"]


def test_an_everyday_word_is_not_a_name() -> None:
    assert said_names(_script("Malam itu bintang terlihat jelas."), ["Bintang Pratama"], []) == []


def test_a_word_two_people_share_shows_nobody() -> None:
    script = _script("Keluarga Santoso datang.", "Rina bicara duluan.")

    assert said_names(script, ["Rina Santoso"], ["Dimas Santoso"]) == ["Rina Santoso"]
    assert (
        said_names(_script("Keluarga Santoso datang."), ["Rina Santoso"], ["Dimas Santoso"]) == []
    )


def test_a_name_told_as_accused_is_not_asked_about() -> None:
    assert said_names(_script("Bagas jadi terduga pelaku. Mira kaget."), ["Bagas", "Mira"], []) == [
        "Mira"
    ]


def test_a_name_that_ends_like_another_belongs_to_the_other() -> None:
    script = _script("Herman ditemui di rumahnya.")

    assert said_names(script, ["Suherman"], ["Herman"]) == []
    assert mentions("Suherman", ["Suherman", "Mulherman"], ["Herman"]) == []
    assert mentions("IShowSpeed", ["IShowSpeed", "Mira"], ["Speed", "hadir."]) == [0]


@pytest.mark.parametrize(
    "line", ["Bagas, bocah 10 tahun itu, selamat.", "Seorang siswa bernama Bagas selamat."]
)
def test_a_name_told_as_a_child_is_not_asked_about(line: str) -> None:
    assert said_names(_script(line), ["Bagas", "Mira"], []) == []


def test_a_child_told_about_beside_an_adult_hides_no_adult() -> None:
    line = "Mira datang ke rumah itu buat nolongin seorang bocah."

    assert said_names(_script(line), ["Mira"], []) == ["Mira"]


def test_a_title_is_not_part_of_a_name() -> None:
    assert said_names(_script("Gubernur lain ikut datang."), ["Gubernur Seto"], []) == []


def test_at_most_four_people_are_asked_about() -> None:
    names = ["Andra", "Bagas", "Citra", "Dimas", "Endah"]

    assert said_names(_script(", ".join(names) + " datang."), names, []) == names[:4]


def test_a_mention_starts_on_the_first_word_of_the_name() -> None:
    words = ["Siapa", "ini?", "Tara", "Wijaya,", "kata", "orang.", "Tara-nya", "senyum,", "wijaya"]

    assert mentions("Tara Wijaya", ["Mira"], words) == [2, 6]
