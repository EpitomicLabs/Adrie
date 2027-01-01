"""A person appears when the voice says their name (spec 2026-12-31 person cut-outs)."""

from __future__ import annotations

from typing import Any

import pytest

from adrie_control_plane.assembly.narration_timeline import VoicedBeat
from adrie_control_plane.assembly.people_pictures import with_people, without_people
from adrie_control_plane.domain.edit_document_v2 import AssetRef, EditDocumentV2
from adrie_control_plane.domain.people import PersonPicture
from adrie_control_plane.domain.story_beats import clip_beats
from adrie_control_plane.domain.style_apply import beat_fingerprints
from adrie_control_plane.voice.ports import WordTiming

FPS = 30
WIDE, TALL, SQUARE = (1920, 1080), (1080, 1920), (1080, 1080)


def asset(asset_id: str, kind: str = "video", size: tuple[int, int] | None = WIDE) -> AssetRef:
    return AssetRef(
        asset_id=asset_id,
        project_id="project_001",
        kind=kind,  # type: ignore[arg-type]
        duration_in_frames=900 if kind != "image" else None,
        width=size[0] if size else None,
        height=size[1] if size else None,
        has_audio=kind == "audio",
        validation_state="ready",
    )


def shot(clip_id: str, start: int, end: int, asset_id: str = "asset_wide", **more: Any) -> dict:
    return {
        "kind": "video",
        "clip_id": clip_id,
        "track_id": "track_main",
        "from_frame": start,
        "duration_in_frames": end - start,
        "ownership": "ai_managed",
        "source_role": "main",
        "asset_id": asset_id,
        "fit": "contain",
        "background": "blur_fill",
        **more,
    }


def text(clip_id: str, start: int, end: int, slot: str) -> dict:
    return {
        "kind": "text",
        "clip_id": clip_id,
        "track_id": "track_overlay",
        "from_frame": start,
        "duration_in_frames": end - start,
        "ownership": "ai_managed",
        "heading": "Teks",
        "body": "",
        "style_slot": slot,
    }


def voice_clip(beat: str, start: int, end: int, asset_id: str) -> dict:
    return {
        "kind": "audio",
        "clip_id": f"clip_narration_{beat}",
        "track_id": "track_narration",
        "from_frame": start,
        "duration_in_frames": end - start,
        "ownership": "ai_managed",
        "asset_id": asset_id,
        "volume": 1.0,
    }


def draft(*clips: dict, total: int = 600, voices: tuple[str, str] = ("asset_v1", "asset_v2")):
    everything = [
        *clips,
        voice_clip("main", 10, 300, voices[0]),
        voice_clip("outro", 310, 600, voices[1]),
    ]
    kinds = {
        "track_main": "main_video",
        "track_b_roll": "b_roll",
        "track_overlay": "overlay",
        "track_narration": "narration",
    }
    return EditDocumentV2.model_validate(
        {
            "schema_version": 2,
            "document_id": "edoc_1",
            "project_id": "project_001",
            "revision": 1,
            "template": {"template_id": "vertical_text_story", "version": 1},
            "canvas": {"width": 1080, "height": 1920, "fps": FPS, "duration_in_frames": total},
            "asset_refs": [
                asset("asset_wide"),
                asset("asset_tall", size=TALL),
                asset("asset_square", size=SQUARE),
                asset("asset_card", "image", (900, 400)),
                *(asset(name, "audio", None) for name in dict.fromkeys(voices)),
            ],
            "scenes": [
                {
                    "scene_id": "scene_1",
                    "role": "source",
                    "start_frame": 0,
                    "duration_in_frames": total,
                    "clip_ids": [clips[0]["clip_id"]],
                }
            ],
            "tracks": [
                {
                    "track_id": track_id,
                    "kind": kind,
                    "label": kind,
                    "order": order,
                    "clip_ids": [c["clip_id"] for c in everything if c["track_id"] == track_id],
                }
                for order, (track_id, kind) in enumerate(kinds.items())
            ],
            "clips": everything,
        }
    )


def voiced(beat: str, line: str, asset_id: str, step: float = 1.0) -> VoicedBeat:
    """One word every `step` seconds."""
    return VoicedBeat(
        beat=beat,  # type: ignore[arg-type]
        asset=asset(asset_id, "audio", None),
        duration_seconds=9.6,
        words=[
            WordTiming(text=word, start_seconds=i * step, end_seconds=(i + 0.8) * step)
            for i, word in enumerate(line.split())
        ],
    )


PICTURES = [
    PersonPicture(name=name, asset=asset(f"asset_{name.lower()}", "image", (1080, 1920)))
    for name in ("Mira", "Tara", "Bagas")
]


def placed(document: EditDocumentV2, *voices: VoicedBeat, others: tuple[str, ...] = ()) -> list:
    result = with_people(
        document,
        document,
        PICTURES,
        [*(p.name for p in PICTURES), *others],
        voices,
        placing=True,
    )
    EditDocumentV2.model_validate(result.model_dump(mode="json"))
    return [c for c in result.clips if c.clip_id.startswith("clip_person_")]


CUTS = (shot("clip_a", 0, 120), shot("clip_b", 120, 300), shot("clip_c", 300, 600))


def test_a_person_enters_on_their_name_and_leaves_with_the_shot() -> None:
    [clip] = placed(draft(*CUTS), voiced("main", "Lalu Mira datang", "asset_v1"))

    # The voice starts on frame 10 and says the name one second later.
    assert (clip.from_frame, clip.end_frame, clip.asset_id) == (40, 120, "asset_mira")
    assert [move.scale for move in clip.moves] == [0.85, 1.01, 1.03, 0.9, 0.94, 0.98, 1.0, 1.02]
    assert clip.moves[-1].frame == clip.duration_in_frames - 1
    # The foot stands 28 px over the top edge of the wide picture: 656 + 28 = 684.
    assert clip.position.scale == 1.0 and clip.position.x == 0.0
    assert clip.position.y == pytest.approx((684 - 295) / 1920 - 0.5)


def test_a_name_just_before_a_cut_stays_into_the_next_shot() -> None:
    [clip] = placed(draft(*CUTS), voiced("main", "a b c Mira", "asset_v1"))

    assert (clip.from_frame, clip.end_frame) == (100, 300)


def test_the_new_track_lies_over_the_pictures_and_under_the_words() -> None:
    document = draft(*CUTS)

    result = with_people(
        document,
        document,
        PICTURES,
        ["Mira"],
        [voiced("main", "Mira datang", "asset_v1")],
        placing=True,
    )

    order = [t.track_id for t in sorted(result.tracks, key=lambda t: t.order)]
    assert order == [
        "track_main",
        "track_b_roll",
        "track_people",
        "track_overlay",
        "track_narration",
    ]
    assert [t.order for t in result.tracks] == list(range(5))
    assert any(a.asset_id == "asset_mira" for a in result.asset_refs)
    assert not any(a.asset_id == "asset_tara" for a in result.asset_refs)


def test_a_person_shows_once_in_a_part_and_again_in_another() -> None:
    clips = placed(
        draft(*CUTS),
        voiced("main", "Mira datang lagi a b c Mira", "asset_v1"),
        voiced("outro", "Terus Mira pulang", "asset_v2"),
    )

    assert [clip.from_frame for clip in clips] == [10, 340]
    assert [clip.clip_id for clip in clips] == ["clip_person_main_0", "clip_person_outro_0"]


def test_two_people_in_one_shot_stand_side_by_side() -> None:
    clips = placed(draft(*CUTS), voiced("main", "Mira dan Tara lalu Bagas", "asset_v1", 0.5))

    assert [(c.asset_id, c.position.x) for c in clips] == [
        ("asset_mira", 0.22),
        ("asset_tara", -0.2),
    ]


@pytest.mark.parametrize(
    "blocked",
    [
        shot("clip_a", 0, 120, "asset_tall"),
        shot("clip_a", 0, 120, fit="cover"),
        shot("clip_a", 0, 120, hidden=True),
        shot("clip_a", 0, 120, background="none"),
        shot("clip_a", 0, 120, position={"x": 0.1, "y": 0.0, "scale": 1.0}),
    ],
)
def test_a_picture_without_free_place_shows_nobody(blocked: dict) -> None:
    assert placed(draft(blocked, *CUTS[1:]), voiced("main", "Lalu Mira datang", "asset_v1")) == []


@pytest.mark.parametrize("slot", ["title_top", "card", "title_build"])
def test_words_in_the_same_place_come_first(slot: str) -> None:
    document = draft(*CUTS, text("clip_title", 0, 60, slot))

    [clip] = placed(document, voiced("main", "Mira datang. Lalu a Mira", "asset_v1"))

    assert clip.from_frame == 130  # the next time the name is said


def test_a_card_over_the_picture_comes_first() -> None:
    card = shot(
        "clip_card",
        20,
        110,
        "asset_card",
        track_id="track_b_roll",
        background="none",
        position={"x": 0.0, "y": -0.2, "scale": 0.8},
    )

    assert placed(draft(*CUTS, card), voiced("main", "Lalu Mira datang", "asset_v1")) == []


def test_a_credit_takes_no_place() -> None:
    document = draft(*CUTS, text("clip_credit", 0, 120, "credit"))

    assert len(placed(document, voiced("main", "Mira datang", "asset_v1"))) == 1


def test_a_square_picture_leaves_room_for_a_smaller_person() -> None:
    document = draft(shot("clip_a", 0, 120, "asset_square"), *CUTS[1:])

    [clip] = placed(document, voiced("main", "Mira datang", "asset_v1"))

    assert clip.position.scale == pytest.approx(388 / 590, abs=0.01)


def test_a_shot_of_another_shape_ends_the_picture() -> None:
    document = draft(CUTS[0], shot("clip_b", 120, 300, "asset_tall"), CUTS[2])

    assert placed(document, voiced("main", "a b c Mira", "asset_v1")) == []
    [clip] = placed(document, voiced("main", "a b Mira", "asset_v1"))
    assert (clip.from_frame, clip.end_frame) == (70, 120)


def test_a_word_shared_with_somebody_else_shows_nobody() -> None:
    line = voiced("main", "Lalu Mira datang", "asset_v1")

    assert placed(draft(*CUTS), line, others=("Mira Lain",)) == []


def _with(document: EditDocumentV2, *voices: VoicedBeat, before=None, placing: bool = True):
    result = with_people(
        document,
        before or document,
        PICTURES,
        [p.name for p in PICTURES],
        voices,
        placing=placing,
    )
    EditDocumentV2.model_validate(result.model_dump(mode="json"))
    return result


def test_a_new_voice_for_one_part_leaves_the_others_as_the_operator_set_them() -> None:
    main, outro = (
        voiced("main", "Mira datang", "asset_v1"),
        voiced("outro", "Mira pulang", "asset_v2"),
    )
    before = _with(draft(*CUTS), main, outro)
    moved = before.model_copy(
        update={
            "clips": [
                c.model_copy(
                    update={"from_frame": 15, "duration_in_frames": 33, "moves": c.moves[:-1]}
                )
                if c.clip_id == "clip_person_main_0"
                else c
                for c in before.clips
            ]
        }
    )
    # Main keeps its voice and now starts 5 frames later; the outro has a new one.
    after = draft(*CUTS, voices=("asset_v1", "asset_v3"))
    after = after.model_copy(
        update={
            "clips": [
                c.model_copy(update={"from_frame": 15}) if c.clip_id == "clip_narration_main" else c
                for c in after.clips
            ]
        }
    )
    new_outro = voiced("outro", "a b Mira", "asset_v3")

    result = _with(after, main, new_outro, before=moved, placing=False)

    people = {c.clip_id: c for c in result.clips if c.clip_id.startswith("clip_person_")}
    assert (people["clip_person_main_0"].from_frame, people["clip_person_main_0"].end_frame) == (
        20,
        53,
    )
    assert people["clip_person_outro_0"].from_frame == 370


def test_a_person_the_operator_deleted_stays_away_while_the_voice_stays() -> None:
    document = draft(*CUTS)

    result = _with(document, voiced("main", "Mira datang", "asset_v1"), placing=False)

    assert not any(c.clip_id.startswith("clip_person_") for c in result.clips)


def test_a_track_the_operator_emptied_is_used_again() -> None:
    line = voiced("main", "Mira datang", "asset_v1")
    full = _with(draft(*CUTS), line)
    emptied = without_people(full)
    track = next(t for t in full.tracks if t.track_id == "track_people")
    emptied = emptied.model_copy(
        update={
            "tracks": [
                *emptied.tracks,
                track.model_copy(update={"clip_ids": [], "order": len(emptied.tracks)}),
            ]
        }
    )

    assert "track_people" not in {t.track_id for t in without_people(emptied).tracks}
    again = _with(emptied, line)

    assert [t.track_id for t in again.tracks].count("track_people") == 1


def test_a_person_moved_between_the_shots_does_not_stand_in_their_way_later() -> None:
    line = voiced("main", "Mira datang", "asset_v1")
    full = _with(draft(*CUTS), line)
    moved = full.model_copy(
        update={
            "clips": [
                c.model_copy(update={"track_id": "track_main"})
                if c.clip_id == "clip_person_main_0"
                else c
                for c in full.clips
            ]
        }
    )

    result = _with(draft(*CUTS), line, before=moved, placing=False)

    [clip] = [c for c in result.clips if c.clip_id.startswith("clip_person_")]
    assert clip.track_id == "track_people"


def test_a_third_person_takes_the_side_that_is_free() -> None:
    document = draft(shot("clip_a", 0, 120), shot("clip_b", 120, 240), shot("clip_c", 240, 600))

    people = placed(document, voiced("main", "Mira x y Tara Bagas", "asset_v1"))

    assert [(c.from_frame, c.end_frame, c.position.x) for c in people] == [
        (10, 120, 0.22),
        (100, 240, -0.2),
        (130, 240, 0.22),
    ]


def test_taking_the_people_out_gives_back_the_draft_without_them() -> None:
    document = draft(*CUTS)

    result = without_people(_with(document, voiced("main", "Mira datang", "asset_v1")))

    assert result.model_dump() == document.model_dump()


def test_a_picture_the_operator_uses_elsewhere_keeps_its_file() -> None:
    result = _with(draft(*CUTS), voiced("main", "Mira datang", "asset_v1"))
    person = next(c for c in result.clips if c.clip_id.startswith("clip_person_"))
    copy = person.model_copy(update={"clip_id": "clip_copy", "from_frame": 400})
    tracks = [
        t.model_copy(update={"clip_ids": [*t.clip_ids, "clip_copy"]})
        if t.track_id == "track_people"
        else t
        for t in result.tracks
    ]
    result = result.model_copy(update={"clips": [*result.clips, copy], "tracks": tracks})

    # The people's track is still there for the copy, and is used again.
    line = voiced("main", "Mira datang", "asset_v1")
    again = _with(without_people(result), line, before=result)
    [track] = [t for t in again.tracks if t.track_id == "track_people"]
    assert track.clip_ids == ["clip_copy", "clip_person_main_0"]
    assert person.asset_id in {a.asset_id for a in without_people(result).asset_refs}


def test_the_people_belong_to_no_beat() -> None:
    document = draft(*CUTS)

    result = _with(document, voiced("main", "Mira datang", "asset_v1"))

    assert "clip_person_main_0" not in clip_beats(result)
    assert beat_fingerprints(result) == beat_fingerprints(document)
