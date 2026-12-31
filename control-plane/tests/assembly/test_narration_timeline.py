"""The narrated draft: beats retimed to their voice, plus narration, captions, ducking and SFX.

Spec 2026-10-31 (auto-draft, the narrated draft), section 5. The draft is the shared Story case
document: a hook, the main video, reaction cards, footage, and two clips with no beat.
"""

from __future__ import annotations

import json
import math
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from adrie_control_plane.assembly.narration_timeline import (
    PlacedSfx,
    VoicedBeat,
    narrate_document,
)
from adrie_control_plane.domain.edit_document_v2 import (
    AssetRef,
    EditDocumentV2,
    TimelineAudioClip,
    TimelineCaptionClip,
    TimelineVideoClip,
    VolumeKeyframe,
)
from adrie_control_plane.domain.narration import NarrationPreset, SfxCue
from adrie_control_plane.domain.planner import PlanPhrase, split_phrases
from adrie_control_plane.domain.story_beats import beat_spans
from adrie_control_plane.domain.style_templates import BUILT_IN_STYLES
from adrie_control_plane.domain.timeline_operations import RemoveClip
from adrie_control_plane.voice.ports import WordTiming

FPS = 30
CASES = json.loads(
    (Path(__file__).parents[3] / "dashboard/src/features/studio/story_beat_cases.json").read_text(
        "utf-8"
    )
)
PRESET = NarrationPreset()
LEAD_IN = math.ceil(PRESET.lead_in_seconds * FPS)  # 48
#: Drafts made before Story mode name their beat through the inventory, as Studio reads them.
ROLES = CASES["cases"][0]["inventory_roles"]


def payload() -> dict[str, Any]:
    return deepcopy(CASES["cases"][0]["document"])


def draft(data: dict[str, Any] | None = None) -> EditDocumentV2:
    return EditDocumentV2.model_validate(data or payload())


def audio(asset_id: str, seconds: float) -> AssetRef:
    return AssetRef(
        asset_id=asset_id,
        project_id="project_001",
        kind="audio",
        duration_in_frames=math.ceil(seconds * FPS),
        has_audio=True,
        validation_state="ready",
    )


def words(text: str, seconds: float) -> list[WordTiming]:
    tokens = text.split()
    step = seconds / len(tokens)
    return [
        WordTiming(text=token, start_seconds=index * step, end_seconds=(index + 0.8) * step)
        for index, token in enumerate(tokens)
    ]


def voiced(beat: str, seconds: float, text: str = "satu dua tiga empat lima enam") -> VoicedBeat:
    return VoicedBeat(
        beat=beat,  # type: ignore[arg-type]
        asset=audio(f"asset_voice_{beat}", seconds),
        duration_seconds=seconds,
        words=words(text, seconds),
    )


VOICES = [voiced("hook", 2.0), voiced("main", 5.0), voiced("reactions", 4.0)]


def clip(document: EditDocumentV2, clip_id: str) -> Any:
    return next(item for item in document.clips if item.clip_id == clip_id)


def narration_clips(document: EditDocumentV2) -> dict[str, TimelineAudioClip]:
    narration = {track.track_id for track in document.tracks if track.kind == "narration"}
    return {
        item.clip_id: item
        for item in document.clips
        if isinstance(item, TimelineAudioClip) and item.track_id in narration
    }


# Windows in story order: hook ceil((2.0 + 1.6) * 30) = 108, main 150, reactions 120, and
# footage (no voice) keeps its 200 frames: 0-108, 108-258, 258-378, 378-578.


def test_beats_play_in_story_order_each_as_long_as_its_voice() -> None:
    document = narrate_document(draft(), VOICES, [], PRESET, ROLES)

    assert document.canvas.duration_in_frames == 578
    voices = narration_clips(document)
    assert (
        voices["clip_narration_hook"].from_frame,
        voices["clip_narration_hook"].duration_in_frames,
    ) == (LEAD_IN, 60)
    assert (
        voices["clip_narration_main"].from_frame,
        voices["clip_narration_main"].duration_in_frames,
    ) == (108, 150)
    assert (
        voices["clip_narration_reactions"].from_frame,
        voices["clip_narration_reactions"].duration_in_frames,
    ) == (258, 120)
    footage = clip(document, "clip_footage_000")
    assert (footage.from_frame, footage.duration_in_frames) == (378, 200)


def test_a_beats_clips_keep_their_order_inside_the_new_window() -> None:
    document = narrate_document(draft(), VOICES, [], PRESET, ROLES)

    first, second = clip(document, "clip_comment_card_000"), clip(document, "clip_comment_card_001")
    assert 258 <= first.from_frame < second.from_frame < 378
    assert first.end_frame <= 378 and second.end_frame <= 378
    hook = clip(document, "clip_hook")
    assert (hook.from_frame, hook.end_frame) == (0, 108)


def test_a_beats_cards_share_its_whole_window_end_to_end() -> None:
    # An imported draft layers its cards over the main video with gaps between them; mapping that
    # gappy span linearly left 0.4 s flashes of card and seconds of nothing (stage1, 2026-11-01).
    document = narrate_document(draft(), VOICES, [], PRESET, ROLES)

    first, second = clip(document, "clip_comment_card_000"), clip(document, "clip_comment_card_001")
    assert (first.from_frame, first.end_frame) == (258, 318)  # 60 and 60 frames share 120
    assert (second.from_frame, second.end_frame) == (318, 378)
    title = clip(document, "clip_001")  # the beat's only overlay fills it
    assert (title.from_frame, title.end_frame) == (258, 378)


def test_the_main_video_plays_under_the_hook_main_and_reaction_beats() -> None:
    document = narrate_document(draft(), VOICES, [], PRESET, ROLES)

    main = clip(document, "clip_main")
    assert (main.from_frame, main.duration_in_frames, main.source_from_frame) == (0, 378, 0)
    assert main.hold_after_source is False


def test_the_first_narration_runs_the_main_video_to_the_end_of_its_beats() -> None:
    # Cards reaching past the main clip once left it mapped short: 13.6 s of a 25.5 s window, then
    # black behind the cards (rev 18, rev 19; stage1, 2026-11-02).
    data = payload()
    next(item for item in data["clips"] if item["clip_id"] == "clip_main")["duration_in_frames"] = (
        150
    )

    main = clip(narrate_document(draft(data), VOICES, [], PRESET, ROLES), "clip_main")

    assert (main.from_frame, main.end_frame, main.source_from_frame) == (0, 378, 0)


def test_a_narrated_drafts_main_video_keeps_the_operators_layout() -> None:
    once = narrate_document(draft(), VOICES, [], PRESET, ROLES).model_dump(mode="python")
    main = next(item for item in once["clips"] if item["clip_id"] == "clip_main")
    main.update(duration_in_frames=189, volume_keyframes=[])  # the operator cut it to half

    again = narrate_document(EditDocumentV2.model_validate(once), VOICES, [], PRESET, ROLES)

    assert clip(again, "clip_main").end_frame == 189


def test_the_first_narration_starts_the_main_video_after_its_title_card() -> None:
    # Operator, 2026-11-08: the narrated draft's first frame showed the heading over the source's
    # own title card ("ROCKY GERUNG", 0.4 s); the draft now starts on the scene after it.
    main = clip(narrate_document(draft(), VOICES, [], PRESET, ROLES, intro_frames=13), "clip_main")

    assert (main.from_frame, main.source_from_frame) == (0, 13)


def test_a_title_card_inside_an_existing_trim_changes_nothing() -> None:
    data = payload()
    next(item for item in data["clips"] if item["clip_id"] == "clip_main")["source_from_frame"] = 30

    narrated = narrate_document(draft(data), VOICES, [], PRESET, ROLES, intro_frames=13)
    main = clip(narrated, "clip_main")

    assert main.source_from_frame == 30


def test_a_re_voice_keeps_where_the_operator_left_the_main_video() -> None:
    once = narrate_document(draft(), VOICES, [], PRESET, ROLES).model_dump(mode="python")

    again = narrate_document(
        EditDocumentV2.model_validate(once), VOICES, [], PRESET, ROLES, intro_frames=13
    )

    assert clip(again, "clip_main").source_from_frame == 0


def test_a_main_video_shorter_than_its_beats_holds_its_last_frame() -> None:
    data = payload()
    next(item for item in data["clips"] if item["clip_id"] == "clip_main")["source_from_frame"] = (
        600
    )

    main = clip(narrate_document(draft(data), VOICES, [], PRESET, ROLES), "clip_main")

    assert main.duration_in_frames == 378 and main.hold_after_source is True


def test_clips_with_no_beat_scale_with_the_whole_timeline() -> None:
    document = narrate_document(draft(), VOICES, [], PRESET, ROLES)

    title = clip(document, "clip_002")  # 150-300 of 300 frames
    assert title.from_frame == 289 and title.end_frame <= 578


def test_the_narrated_draft_has_one_scene_over_the_whole_canvas() -> None:
    document = narrate_document(draft(), VOICES, [], PRESET, ROLES)

    assert [
        (scene.scene_id, scene.start_frame, scene.duration_in_frames) for scene in document.scenes
    ] == [("scene_001", 0, 578)]
    assert {item.scene_id for item in document.clips if item.clip_id != "clip_001"} == {None}


def test_captions_are_word_pages_timed_by_the_voice() -> None:
    document = narrate_document(draft(), VOICES, [], PRESET, ROLES)

    caption = clip(document, "clip_caption_narration_main")
    assert isinstance(caption, TimelineCaptionClip)
    assert caption.style_slot == "word_highlight"
    assert (caption.from_frame, caption.duration_in_frames) == (108, 150)
    assert all(1 <= len(cue.words) <= 4 for cue in caption.cues)
    assert [word.text for cue in caption.cues for word in cue.words] == [
        "satu",
        "dua",
        "tiga",
        "empat",
        "lima",
        "enam",
    ]
    assert all(cue.text == " ".join(word.text for word in cue.words) for cue in caption.cues)


def test_the_main_video_ducks_under_speech_and_leaks_in_pauses() -> None:
    paused = VoicedBeat(
        beat="main",
        asset=audio("asset_voice_main", 5.0),
        duration_seconds=5.0,
        words=[
            WordTiming(text="sebelum", start_seconds=0.0, end_seconds=1.0),
            WordTiming(text="jeda", start_seconds=2.0, end_seconds=3.0),  # a 1 s pause
        ],
    )
    document = narrate_document(draft(), [VOICES[0], paused, VOICES[2]], [], PRESET, ROLES)

    keyframes = [(key.frame, key.volume) for key in clip(document, "clip_main").volume_keyframes]
    assert keyframes[0] == (0, 1.0)
    assert (LEAD_IN, PRESET.duck_volume) in keyframes or any(
        frame >= LEAD_IN and volume == PRESET.duck_volume for frame, volume in keyframes[:4]
    )
    assert PRESET.leak_volume in {volume for _, volume in keyframes}
    assert keyframes[-1][1] == 1.0


def test_footage_on_the_b_roll_ducks_under_its_voice() -> None:
    # A footage movie's own sound played at full level over its narration (stage1, 2026-11-12).
    document = narrate_document(draft(), [*VOICES, voiced("footage", 4.0)], [], PRESET, ROLES)

    footage = clip(document, "clip_footage_000")
    assert PRESET.duck_volume in {key.volume for key in footage.volume_keyframes}
    # A still card has no sound to duck.
    assert clip(document, "clip_comment_card_000").volume_keyframes == []


def test_sfx_land_on_their_word_and_voices_fade_at_their_edges() -> None:
    cue = SfxCue(sfx_id="impact", beat="main", moment="emphasis_word", word_index=2)
    sfx = PlacedSfx(cue=cue, asset=audio("asset_sfx_impact", 1.0), duration_seconds=1.0)

    document = narrate_document(draft(), VOICES, [sfx], PRESET, ROLES)

    placed = clip(document, "clip_sfx_0")
    third_word = VOICES[1].words[2].start_seconds
    assert placed.from_frame == 108 + round(third_word * FPS)
    assert (placed.fade_in_frames, placed.fade_out_frames) == (2, 2)
    assert narration_clips(document)["clip_narration_main"].fade_in_frames == 2


def test_imported_subtitles_blur_once_narration_covers_the_speech() -> None:
    data = payload()
    main = next(item for item in data["clips"] if item["clip_id"] == "clip_main")
    main["blur_regions"] = [{"x": 0.1, "y": 0.8, "w": 0.8, "h": 0.1}]

    narrated = clip(narrate_document(draft(data), VOICES, [], PRESET, ROLES), "clip_main")

    assert isinstance(narrated, TimelineVideoClip) and narrated.blur_enabled is True


def test_narrating_a_narrated_draft_again_changes_nothing() -> None:
    once = narrate_document(draft(), VOICES, [], PRESET, ROLES)

    assert narrate_document(once, VOICES, [], PRESET, ROLES) == once


def test_re_voicing_one_beat_moves_only_the_beats_after_it() -> None:
    once = narrate_document(draft(), VOICES, [], PRESET, ROLES)
    longer = [VOICES[0], voiced("main", 6.0), VOICES[2]]

    again = narrate_document(once, longer, [], PRESET, ROLES)

    voices = narration_clips(again)
    assert voices["clip_narration_hook"].from_frame == LEAD_IN
    assert (
        voices["clip_narration_main"].from_frame,
        voices["clip_narration_main"].duration_in_frames,
    ) == (108, 180)
    assert voices["clip_narration_reactions"].from_frame == 288
    assert again.canvas.duration_in_frames == 608


def test_an_edited_draft_follows_its_current_beats() -> None:
    data = payload()
    data["clips"] = [
        item
        for item in data["clips"]
        if item["clip_id"] not in {"clip_hook", "clip_comment_card_001"}
    ]
    for track in data["tracks"]:
        track["clip_ids"] = [
            cid for cid in track["clip_ids"] if cid not in {"clip_hook", "clip_comment_card_001"}
        ]

    document = narrate_document(
        draft(data), [voiced("main", 5.0), voiced("reactions", 4.0)], [], PRESET, ROLES
    )

    voices = narration_clips(document)
    assert voices["clip_narration_main"].from_frame == LEAD_IN
    assert "clip_hook" not in {item.clip_id for item in document.clips}


def test_a_voiced_beat_without_material_still_gets_its_window() -> None:
    document = narrate_document(draft(), [*VOICES, voiced("outro", 2.0)], [], PRESET, ROLES)

    outro = narration_clips(document)["clip_narration_outro"]
    assert outro.from_frame == 578 and document.canvas.duration_in_frames == 638


@pytest.mark.parametrize("hidden", ["clip_footage_000", "clip_comment_card_000"])
def test_hidden_clips_stay_valid_and_hidden(hidden: str) -> None:
    data = payload()
    next(item for item in data["clips"] if item["clip_id"] == hidden)["hidden"] = True

    document = narrate_document(draft(data), VOICES, [], PRESET, ROLES)

    assert clip(document, hidden).hidden is True
    assert EditDocumentV2.model_validate(document.model_dump(mode="json")) == document


# --- Final review fixes (I5, I6) ---


def with_music(seconds_of_asset: int = 4) -> dict[str, Any]:
    """An operator added a music clip under the reactions cards, as long as its asset."""
    data = payload()
    frames = seconds_of_asset * FPS
    data["asset_refs"].append(
        {
            "asset_id": "asset_music",
            "project_id": "project_001",
            "kind": "audio",
            "duration_in_frames": frames,
            "has_audio": True,
            "validation_state": "ready",
        }
    )
    data["clips"].append(
        {
            "kind": "audio",
            "clip_id": "clip_music_op",
            "track_id": "track_music",
            "scene_id": None,
            "from_frame": 60,
            "duration_in_frames": frames,
            "ownership": "user_edited",
            "hidden": False,
            "locked": False,
            "source_role": "comment_card",
            "asset_id": "asset_music",
            "source_from_frame": 0,
            "volume": 0.5,
            "fade_in_frames": 0,
            "fade_out_frames": 0,
        }
    )
    for track in data["tracks"]:
        if track["track_id"] == "track_music":
            track["clip_ids"].append("clip_music_op")
    return data


def test_an_operator_audio_clip_never_outgrows_its_asset() -> None:
    longer = [VOICES[0], VOICES[1], voiced("reactions", 9.0)]

    document = narrate_document(draft(with_music()), longer, [], PRESET, ROLES)

    music = clip(document, "clip_music_op")
    assert music.duration_in_frames <= 4 * FPS


def test_re_voicing_keeps_the_operators_narration_layer_edits() -> None:
    once = narrate_document(draft(), VOICES, [], PRESET, ROLES)
    edited = once.model_dump(mode="python")
    for item in edited["clips"]:
        if item["clip_id"] == "clip_narration_hook":
            item["volume"] = 0.7
        if item["clip_id"] == "clip_caption_narration_hook":
            item["style_slot"] = "caption_default"
            item["cues"][0]["text"] = "Teks diperbaiki"
    again = narrate_document(
        EditDocumentV2.model_validate(edited),
        [VOICES[0], voiced("main", 6.0), VOICES[2]],
        [],
        PRESET,
        ROLES,
    )

    assert clip(again, "clip_narration_hook").volume == 0.7
    caption = clip(again, "clip_caption_narration_hook")
    assert caption.style_slot == "caption_default" and caption.cues[0].text == "Teks diperbaiki"


def test_re_voicing_keeps_a_deleted_sfx_deleted_and_blur_switched_off() -> None:
    cue = SfxCue(sfx_id="impact", beat="main", moment="emphasis_word", word_index=2)
    sfx = [PlacedSfx(cue=cue, asset=audio("asset_sfx_impact", 1.0), duration_seconds=1.0)]
    data = payload()
    next(item for item in data["clips"] if item["clip_id"] == "clip_main")["blur_regions"] = [
        {"x": 0.1, "y": 0.8, "w": 0.8, "h": 0.1}
    ]
    once = narrate_document(draft(data), VOICES, sfx, PRESET, ROLES).model_dump(mode="python")
    once["clips"] = [item for item in once["clips"] if item["clip_id"] != "clip_sfx_0"]
    for track in once["tracks"]:
        track["clip_ids"] = [cid for cid in track["clip_ids"] if cid != "clip_sfx_0"]
    next(item for item in once["clips"] if item["clip_id"] == "clip_main")["blur_enabled"] = False

    # A re-voice keeps the operator's SFX as they left them.
    again = narrate_document(
        EditDocumentV2.model_validate(once), VOICES, sfx, PRESET, ROLES, place_sfx=False
    )

    assert "clip_sfx_0" not in {item.clip_id for item in again.clips}
    assert clip(again, "clip_main").blur_enabled is False


def test_a_clip_whose_beat_came_from_its_scene_keeps_that_beat_after_narration() -> None:
    from adrie_control_plane.domain.story_beats import clip_beats

    once = narrate_document(draft(), VOICES, [], PRESET, ROLES)

    assert clip_beats(once, ROLES).get("clip_001") == "reactions"
    again = narrate_document(once, [VOICES[0], voiced("main", 6.0), VOICES[2]], [], PRESET, ROLES)
    title = clip(again, "clip_001")
    assert 288 <= title.from_frame < 408  # still inside the reactions window after the shift


def test_a_recreated_narration_places_the_new_scripts_sfx() -> None:
    """Narration restarted (operator, 2026-10-31): the SFX shown at approval are the ones placed."""
    old = SfxCue(sfx_id="impact", beat="main", moment="emphasis_word", word_index=2)
    new = SfxCue(sfx_id="ding", beat="reactions", moment="comment_appear")
    once = narrate_document(
        draft(),
        VOICES,
        [PlacedSfx(cue=old, asset=audio("asset_sfx_impact", 1.0), duration_seconds=1.0)],
        PRESET,
        ROLES,
    )

    again = narrate_document(
        once,
        VOICES,
        [PlacedSfx(cue=new, asset=audio("asset_sfx_ding", 1.0), duration_seconds=1.0)],
        PRESET,
        ROLES,
        place_sfx=True,
    )

    sfx_clips = [item for item in again.clips if item.clip_id.startswith("clip_sfx_")]
    assert [item.asset_id for item in sfx_clips] == ["asset_sfx_ding"]
    assert sfx_clips[0].from_frame == 258


def test_a_faded_video_clip_that_narration_shortens_keeps_its_fades_inside() -> None:
    # Final review 2026-11-08: video clips have fades since Tier 2, and a re-voice that shortens a
    # faded card must not fail validation after the voices are paid for.
    data = payload()
    card = next(item for item in data["clips"] if item["clip_id"] == "clip_comment_card_000")
    before = card["duration_in_frames"]
    card.update(fade_in_frames=before // 2, fade_out_frames=before // 2)

    shorter = [VOICES[0], VOICES[1], voiced("reactions", 2.0)]
    document = narrate_document(draft(data), shorter, [], PRESET, ROLES)

    shortened = clip(document, "clip_comment_card_000")
    assert shortened.duration_in_frames < before
    assert shortened.fade_in_frames + shortened.fade_out_frames <= shortened.duration_in_frames


def test_a_retimed_3x_clip_holds_where_its_source_ends() -> None:
    # Tier 3a: a sped-up clip spends its source faster, so the re-voice must hold the last frame
    # instead of failing validation after the voices are paid for.
    data = payload()
    next(item for item in data["clips"] if item["clip_id"] == "clip_main")["speed"] = 3.0

    main = clip(narrate_document(draft(data), VOICES, [], PRESET, ROLES), "clip_main")

    assert main.duration_in_frames == 378 and main.hold_after_source is True


def test_a_revoice_that_shortens_the_draft_keeps_its_markers_inside() -> None:
    # Tier 3a: a marker past the new end would fail validation after the voices are paid for.
    data = payload()
    # A long draft, so the voice-over makes it shorter.
    data["canvas"]["duration_in_frames"] = 2000
    data["markers"] = [{"marker_id": "marker_late", "frame": 1999}]

    document = narrate_document(draft(data), VOICES, [], PRESET, ROLES)

    assert document.canvas.duration_in_frames < 2000
    assert [m.frame for m in document.markers] == [document.canvas.duration_in_frames - 1]


def test_retime_stretches_moves() -> None:
    data = payload()
    main = next(c for c in data["clips"] if c["clip_id"] == "clip_main")
    old = main["duration_in_frames"]
    main["moves"] = [{"frame": 0, "scale": 1.0}, {"frame": old - 1, "scale": 1.2}]
    document = narrate_document(draft(data), VOICES, [], PRESET, ROLES)
    retimed = clip(document, "clip_main")
    new = retimed.duration_in_frames
    assert [move.frame for move in retimed.moves] == [0, min((old - 1) * new // old, new - 1)]


# Style templates (spec 2026-11-10): the narration writes captions and cuts in the draft's style.
def test_sentence_ends_come_from_the_voice() -> None:
    from adrie_control_plane.assembly.narration_timeline import sentence_ends

    timed = [
        WordTiming(text="Satu", start_seconds=0.0, end_seconds=0.4),
        WordTiming(text="dua.", start_seconds=0.5, end_seconds=1.0),
        WordTiming(text="Tiga", start_seconds=1.2, end_seconds=1.5),
        WordTiming(text="empat?", start_seconds=1.6, end_seconds=2.0),
    ]
    assert sentence_ends(timed, 100, 30) == [130, 160]


def test_a_styled_narration_uses_the_style_caption_and_cuts() -> None:
    from adrie_control_plane.domain.style_templates import BUILT_IN_STYLES

    b = BUILT_IN_STYLES["style_b"]
    styled = narrate_document(draft(), VOICES, [], PRESET, ROLES, style=b)
    captions = [c for c in styled.clips if isinstance(c, TimelineCaptionClip)]
    assert captions and {c.style_slot for c in captions} == {"kinetic"}
    assert styled.style is not None and styled.style.template_id == "style_b"
    shots = [
        c
        for c in styled.clips
        if isinstance(c, TimelineVideoClip) and c.clip_id.startswith("clip_style_")
    ]
    assert shots and all(c.duration_in_frames <= 120 for c in shots)


def test_a_styled_narration_cuts_on_real_sentence_ends() -> None:
    from adrie_control_plane.assembly.narration_timeline import sentence_ends
    from adrie_control_plane.domain.style_templates import BUILT_IN_STYLES

    text = "satu dua tiga. empat lima enam."
    two = [voiced("hook", 2.0), voiced("main", 6.0, text), voiced("reactions", 4.0)]
    a = BUILT_IN_STYLES["style_a"]  # an unplanned style cuts on sentence ends (spec 2026-11-17)
    unplanned = a.model_copy(update={"cuts": a.cuts.model_copy(update={"planned": False})})
    styled = narrate_document(draft(), two, [], PRESET, ROLES, style=unplanned)
    main_voice = clip(styled, "clip_narration_main")
    ends = sentence_ends(words(text, 6.0), main_voice.from_frame, FPS)
    starts = {
        c.from_frame
        for c in styled.clips
        if isinstance(c, TimelineVideoClip) and c.clip_id.startswith("clip_style_main")
    }
    # A cut falls on the latest sentence end a shot can reach (spec 2026-11-10, 4).
    assert set(ends) & starts


def test_a_styled_narration_places_the_card_lines() -> None:
    from adrie_control_plane.domain.edit_document_v2 import TimelineTextClip
    from adrie_control_plane.domain.style_templates import BUILT_IN_STYLES

    styled = narrate_document(
        draft(),
        VOICES,
        [],
        PRESET,
        ROLES,
        style=BUILT_IN_STYLES["style_b"],
        card_lines={"hook": "Kok bisa ya?"},
    )
    cards = [c for c in styled.clips if isinstance(c, TimelineTextClip) and c.style_slot == "card"]
    assert [c.heading for c in cards] == ["Kok bisa ya?"]


def _timed(*spans: tuple[str, float, float]) -> list[WordTiming]:
    return [WordTiming(text=t, start_seconds=a, end_seconds=b) for t, a, b in spans]


def test_a_card_shows_when_the_voice_says_its_line() -> None:
    # Stage1, 2026-11-12: the card came at the beat's start while the voice said something else.
    from adrie_control_plane.domain.edit_document_v2 import TimelineTextClip
    from adrie_control_plane.domain.style_templates import BUILT_IN_STYLES

    main = VoicedBeat(
        beat="main",
        asset=audio("asset_voice_main", 5.0),
        duration_seconds=5.0,
        words=_timed(
            ("Ternyata", 0.0, 0.4),
            ("ini", 0.5, 0.7),
            ("gara-gara", 0.8, 1.4),
            ("kabar.", 1.5, 2.0),
            ("Waduh,", 2.6, 3.0),
            ("beneran", 3.1, 3.5),
            ("mau", 3.6, 3.8),
            ("mundur?", 3.9, 4.6),
        ),
    )
    styled = narrate_document(
        draft(),
        [VOICES[0], main, VOICES[2]],
        [],
        PRESET,
        ROLES,
        style=BUILT_IN_STYLES["style_b"],
        card_lines={"main": "Beneran mau mundur?", "reactions": "Tidak ada yang cocok"},
    )
    cards = {
        c.heading: c.from_frame
        for c in styled.clips
        if isinstance(c, TimelineTextClip) and c.style_slot == "card"
    }
    voice = next(c for c in styled.clips if c.clip_id == "clip_narration_main")
    # "beneran", the first word of the line the voice says.
    assert cards["Beneran mau mundur?"] == voice.from_frame + round(3.1 * FPS)
    # A line the voice never says keeps the old place.
    assert "Tidak ada yang cocok" in cards


def test_a_card_lands_on_its_closest_sentence_at_the_first_word_it_repeats() -> None:
    # The stored draft of 2026-11-12: a long sentence shared as many words as the short reaction.
    from adrie_control_plane.assembly.narration_timeline import spoken_at

    words = _timed(
        ("pakai", 0.0, 0.3),
        ("dokumen", 0.4, 0.8),
        ("dari", 0.9, 1.0),
        ("SD", 1.1, 1.3),
        ("sampai", 1.4, 1.7),
        ("S1.", 1.8, 2.2),
        ("Hah,", 2.5, 2.7),
        ("sampai", 2.8, 3.1),
        ("SD", 3.2, 3.4),
        ("juga", 3.5, 3.6),
        ("dibawa?", 3.7, 4.2),
        ("karena", 4.5, 4.8),
        ("menentukan", 4.9, 5.4),
        ("siapa", 5.5, 5.8),
        ("yang", 5.9, 6.0),
        ("bakal", 6.1, 6.3),
        ("bertahan.", 6.4, 7.0),
    )
    assert spoken_at("Sampai dokumen SD dibawa?", words, 100, FPS) == 100 + round(2.8 * FPS)
    assert spoken_at("Siapa yang bakal bertahan?", words, 100, FPS) == 100 + round(5.5 * FPS)
    assert spoken_at("Netizen kok curiga?", words, 100, FPS) is None


def _mutant_reactions() -> list[WordTiming]:
    # Stage1 draft edoc_bfd96c34 (2026-11-14): the script's card lines paraphrase the voice.
    return _timed(
        ("jelas", 0.0, 0.3),
        ("banget", 0.4, 0.7),
        ("kalau", 0.8, 1.0),
        ("Mutant", 1.1, 1.5),
        ("mengincar", 1.6, 2.1),
        ("undangan", 2.2, 2.6),
        ("dari", 2.7, 2.8),
        ("Densu.", 2.9, 3.4),
        ("Kok", 3.6, 3.8),
        ("bisa", 3.9, 4.1),
        ("ya", 4.2, 4.3),
        ("strateginya", 4.4, 5.0),
        ("begini?", 5.1, 5.6),
        ("Netizen", 5.9, 6.3),
        ("pun", 6.4, 6.5),
        ("heboh.", 6.6, 7.1),
        ("Terus", 7.4, 7.6),
        ("ada", 7.7, 7.8),
        ("yang", 7.9, 8.0),
        ("mengira", 8.1, 8.5),
        ("dia", 8.6, 8.7),
        ("disuruh", 8.8, 9.2),
        ("Aldi", 9.3, 9.5),
        ("Taher.", 9.6, 10.1),
    )


def test_a_loose_card_lands_on_the_sentence_naming_its_word() -> None:
    # Style B, 2026-11-14: a paraphrased line went to the third phrase, over another sentence.
    from adrie_control_plane.assembly.narration_timeline import spoken_at

    words = _mutant_reactions()
    assert spoken_at("Strateginya unik banget!", words, 100, FPS) is None
    assert spoken_at("Strateginya unik banget!", words, 100, FPS, loose=True) == 100 + round(
        4.4 * FPS
    )
    assert spoken_at("Netizen makin kepo!", words, 100, FPS, loose=True) == 100 + round(5.9 * FPS)
    # Nothing named: still no place of its own.
    assert spoken_at("Kok bisa gitu?", words[:8], 100, FPS, loose=True) is None


def test_a_planned_card_shows_over_the_sentence_naming_its_word() -> None:
    from adrie_control_plane.domain.edit_document_v2 import TimelineTextClip
    from adrie_control_plane.domain.style_templates import BUILT_IN_STYLES

    reactions = VoicedBeat(
        beat="reactions",
        asset=audio("asset_voice_reactions", 10.5),
        duration_seconds=10.5,
        words=_mutant_reactions(),
    )
    styled = narrate_document(
        draft(),
        [VOICES[0], VOICES[1], reactions],
        [],
        PRESET,
        ROLES,
        style=BUILT_IN_STYLES["style_b"],
        card_lines={"reactions": "Netizen makin kepo!"},
    )
    card = next(
        c for c in styled.clips if isinstance(c, TimelineTextClip) and c.style_slot == "card"
    )
    voice = next(c for c in styled.clips if c.clip_id == "clip_narration_reactions")
    assert card.from_frame == voice.from_frame + round(5.9 * FPS)


def test_a_revoice_of_a_styled_draft_keeps_the_hand_edits() -> None:
    # Final review (operator, 2026-11-10): the style cuts once, from its first voice; a re-voice
    # only retimes, so shots the operator changed afterwards stay as they left them.
    from adrie_control_plane.domain.edit_document_operations import apply_edit_operations
    from adrie_control_plane.domain.style_templates import BUILT_IN_STYLES
    from tests.domain.test_timeline_operations import op

    a = BUILT_IN_STYLES["style_a"]
    first = narrate_document(draft(), VOICES, [], PRESET, ROLES, style=a)
    shot = next(c for c in first.clips if c.clip_id.startswith("clip_style_main"))
    edited = apply_edit_operations(first, [op("set_clip_dim", clip_id=shot.clip_id, dim=0.3)])
    again = narrate_document(edited, VOICES, [], PRESET, ROLES, style=a)
    kept = next((c for c in again.clips if c.clip_id == shot.clip_id), None)
    assert kept is not None and kept.dim == 0.3


def test_captions_page_by_the_styles_words_per_caption() -> None:
    # Deferred minor (2026-11-10): Style B pages its captions three words at a time.
    from adrie_control_plane.domain.style_templates import BUILT_IN_STYLES

    fast = [voiced("main", 2.0, "satu dua tiga empat lima enam tujuh delapan")]
    plain = clip(narrate_document(draft(), fast, [], PRESET, ROLES), "clip_caption_narration_main")
    styled = clip(
        narrate_document(draft(), fast, [], PRESET, ROLES, style=BUILT_IN_STYLES["style_b"]),
        "clip_caption_narration_main",
    )
    assert isinstance(plain, TimelineCaptionClip) and isinstance(styled, TimelineCaptionClip)
    assert max(len(cue.words) for cue in plain.cues) == 4
    assert max(len(cue.words) for cue in styled.cues) == 3


# Operator, 2026-11-10: a re-voice re-cuts a beat by the style when its voice changed and none
# of its shots were touched by hand; a beat with hand edits only stretches, and says so.
def _longer_main() -> VoicedBeat:
    return VoicedBeat(
        beat="main",
        asset=audio("asset_voice_main_v2", 12.0),
        duration_seconds=12.0,
        words=words("satu dua tiga. empat lima enam.", 12.0),
    )


def _main_beat_shots(document: EditDocumentV2) -> list[TimelineVideoClip]:
    from adrie_control_plane.domain.story_beats import clip_beats

    beats = clip_beats(document, ROLES)
    return [
        c
        for c in document.clips
        if isinstance(c, TimelineVideoClip)
        and beats.get(c.clip_id) == "main"
        and c.position is None
        and not c.hidden
    ]


def test_a_revoice_recuts_an_untouched_beat_by_the_style() -> None:
    from adrie_control_plane.domain.style_templates import BUILT_IN_STYLES

    b = BUILT_IN_STYLES["style_b"]
    first = narrate_document(draft(), VOICES, [], PRESET, ROLES, style=b)
    again = narrate_document(
        first, [VOICES[0], _longer_main(), VOICES[2]], [], PRESET, ROLES, style=b
    )
    shots = _main_beat_shots(again)
    assert shots and all(c.duration_in_frames <= 90 + 30 for c in shots)
    assert again.style is not None and again.style.kept == []


def test_a_revoice_stretches_a_hand_edited_beat_and_says_so() -> None:
    from adrie_control_plane.domain.edit_document_operations import apply_edit_operations
    from adrie_control_plane.domain.style_templates import BUILT_IN_STYLES
    from tests.domain.test_timeline_operations import op

    b = BUILT_IN_STYLES["style_b"]
    first = narrate_document(draft(), VOICES, [], PRESET, ROLES, style=b)
    shot = _main_beat_shots(first)[0]
    edited = apply_edit_operations(first, [op("set_clip_dim", clip_id=shot.clip_id, dim=0.3)])
    again = narrate_document(
        edited, [VOICES[0], _longer_main(), VOICES[2]], [], PRESET, ROLES, style=b
    )
    kept = next((c for c in again.clips if c.clip_id == shot.clip_id), None)
    assert kept is not None and kept.dim == 0.3
    assert again.style is not None and again.style.kept == ["main"]


def test_the_scripts_headline_becomes_the_main_title_unless_a_person_wrote_one() -> None:
    # Operator, 2026-11-12: the raw caption ran past the two lines the top of the video holds.
    def titled(ownership: str) -> dict[str, Any]:
        data = payload()
        # An imported draft's title carries the main role (studio_imports.build_studio_draft).
        title = next(c for c in data["clips"] if c["clip_id"] == "clip_001")
        title.update(source_role="main", ownership=ownership)
        return data

    narrated = narrate_document(
        draft(titled("ai_managed")), VOICES, [], PRESET, ROLES, headline="Judul pendek"
    )
    assert clip(narrated, "clip_001").heading == "Judul pendek"
    assert clip(narrated, "clip_hook").heading == clip(draft(), "clip_hook").heading

    kept = narrate_document(
        draft(titled("user_edited")), VOICES, [], PRESET, ROLES, headline="Judul pendek"
    )
    assert clip(kept, "clip_001").heading == clip(draft(), "clip_001").heading


# Planner stage 1 (spec 2026-11-13): Style B cuts on phrase starts, and a plan picks the pictures.
PHRASED = "satu dua, tiga empat, lima enam"


def _style_b_main_starts(document: EditDocumentV2, window: tuple[int, int]) -> list[int]:
    main_tracks = {t.track_id for t in document.tracks if t.kind == "main_video"}
    return sorted(
        c.from_frame
        for c in document.clips
        if c.track_id in main_tracks and window[0] <= c.from_frame < window[1]
    )


def _main_window(document: EditDocumentV2) -> tuple[int, int]:
    voice = clip(document, "clip_narration_main")
    return voice.from_frame, voice.from_frame + voice.duration_in_frames


def test_planned_style_cuts_on_phrase_starts_without_a_plan() -> None:
    from adrie_control_plane.domain.style_templates import BUILT_IN_STYLES

    voices = [voiced("hook", 2.0), voiced("main", 5.0, PHRASED), voiced("reactions", 4.0)]
    document = narrate_document(
        draft(), voices, [], PRESET, ROLES, style=BUILT_IN_STYLES["style_b"]
    )
    start, end = _main_window(document)
    assert _style_b_main_starts(document, (start, end)) == [start, start + 50, start + 100]


def test_a_plan_places_a_soundbite_on_the_main_track() -> None:
    from adrie_control_plane.domain.planner import (
        BeatPlan,
        DraftPlan,
        PlanPhrase,
        PlanShot,
        words_key,
    )
    from adrie_control_plane.domain.style_templates import BUILT_IN_STYLES

    voices = [voiced("hook", 2.0), voiced("main", 5.0, PHRASED), voiced("reactions", 4.0)]
    main_words = voices[1].words
    plan = DraftPlan(
        shots=[
            PlanShot(
                shot_id="S9",
                asset_id="asset_main",
                source="main",
                start_seconds=10.0,
                end_seconds=12.0,
            )
        ],
        beats=[
            BeatPlan(
                beat="main",
                words_key=words_key(main_words),
                phrases=[
                    PlanPhrase(phrase_id="P1", first_word=0, last_word=1, text="satu dua,",
                               base=["S9"], soundbite=True),
                    PlanPhrase(phrase_id="P2", first_word=2, last_word=3, text="tiga empat,"),
                    PlanPhrase(phrase_id="P3", first_word=4, last_word=5, text="lima enam"),
                ],
            )
        ],
    )  # fmt: skip
    document = narrate_document(
        draft(), voices, [], PRESET, ROLES, style=BUILT_IN_STYLES["style_b"], plan=plan
    )
    start, _ = _main_window(document)
    main_tracks = {t.track_id for t in document.tracks if t.kind == "main_video"}
    first = next(c for c in document.clips if c.track_id in main_tracks and c.from_frame == start)
    assert first.source_from_frame == 300 and first.duration_in_frames == 50


def test_a_planned_credit_follows_its_shot_on_a_revoice() -> None:
    from adrie_control_plane.domain.planner import (
        BeatPlan,
        DraftPlan,
        PlanPhrase,
        PlanShot,
        words_key,
    )
    from adrie_control_plane.domain.style_templates import BUILT_IN_STYLES

    style = BUILT_IN_STYLES["style_b"]
    voices = [voiced("hook", 2.0), voiced("main", 5.0, PHRASED), voiced("reactions", 4.0)]
    footage = PlanShot(
        shot_id="S2",
        asset_id="asset_vid_long",
        source="footage",
        start_seconds=1.0,
        end_seconds=4.0,
        handle="@kompascomreport",
    )
    words = voices[2].words
    plan = DraftPlan(
        shots=[footage],
        beats=[
            BeatPlan(
                beat="reactions",
                words_key=words_key(words),
                phrases=[
                    PlanPhrase(phrase_id="P1", first_word=0, last_word=2, text="", base=["S2"]),
                    PlanPhrase(phrase_id="P2", first_word=3, last_word=5, text=""),
                ],
            )
        ],
    )
    first = narrate_document(draft(), voices, [], PRESET, ROLES, style=style, plan=plan)
    longer = [voiced("hook", 3.0), voices[1], voices[2]]
    longer[0] = VoicedBeat(
        beat="hook", asset=audio("asset_voice_hook_2", 3.0), duration_seconds=3.0,
        words=longer[0].words,
    )  # fmt: skip
    second = narrate_document(first, longer, [], PRESET, ROLES, style=style, plan=plan)
    credit = next(c for c in second.clips if c.clip_id.startswith("clip_style_reactions_credit_"))
    shot = next(
        c
        for c in second.clips
        if getattr(c, "asset_id", None) == "asset_vid_long"
        and c.clip_id.startswith("clip_style_reactions_plan_")
    )
    assert (credit.from_frame, credit.duration_in_frames) == (
        shot.from_frame,
        shot.duration_in_frames,
    )


# Spec 2026-11-26, 4.3 (Option A): a footage cutaway over the running main video is pictures only.
MUTED = [VolumeKeyframe(frame=0, volume=0.0)]


def _cutaway_plan(voices: list[VoicedBeat]) -> Any:
    from adrie_control_plane.domain.planner import (
        BeatPlan,
        DraftPlan,
        PlanPhrase,
        PlanShot,
        words_key,
    )

    footage = PlanShot(
        shot_id="S2",
        asset_id="asset_vid_long",
        source="footage",
        start_seconds=1.0,
        end_seconds=4.0,
        handle="@kompascomreport",
    )
    return DraftPlan(
        shots=[footage],
        beats=[
            BeatPlan(
                beat="main",
                words_key=words_key(voices[1].words),
                phrases=[
                    PlanPhrase(phrase_id="P1", first_word=0, last_word=1, text=""),
                    PlanPhrase(phrase_id="P2", first_word=2, last_word=3, text="", base=["S2"]),
                    PlanPhrase(phrase_id="P3", first_word=4, last_word=5, text=""),
                ],
            )
        ],
    )


def _cutaway(document: EditDocumentV2) -> TimelineVideoClip:
    return next(
        c
        for c in document.clips
        if isinstance(c, TimelineVideoClip)
        and c.asset_id == "asset_vid_long"
        and c.clip_id.startswith("clip_style_main_plan_")
    )


def _narrated_cutaway() -> tuple[EditDocumentV2, list[VoicedBeat], Any, Any]:
    from adrie_control_plane.domain.style_templates import BUILT_IN_STYLES

    style = BUILT_IN_STYLES["style_b"]
    voices = [voiced("hook", 2.0), voiced("main", 5.0, PHRASED), voiced("reactions", 4.0)]
    plan = _cutaway_plan(voices)
    return (
        narrate_document(draft(), voices, [], PRESET, ROLES, style=style, plan=plan),
        voices,
        style,
        plan,
    )


def test_a_footage_cutaway_over_the_main_video_is_muted() -> None:
    document, *_ = _narrated_cutaway()
    cutaway = _cutaway(document)
    b_roll = {t.track_id for t in document.tracks if t.kind == "b_roll"}
    mains = [
        c
        for c in document.clips
        if c.track_id in {t.track_id for t in document.tracks if t.kind == "main_video"}
        and not c.hidden
        and c.from_frame < cutaway.end_frame
        and cutaway.from_frame < c.end_frame
    ]
    assert cutaway.track_id in b_roll and mains  # it covers the running main video
    assert cutaway.volume_keyframes == MUTED
    # A still card has no sound: nothing to mute or duck.
    cards = [c for c in document.clips if getattr(c, "asset_id", None) == "asset_card_a"]
    assert cards and all(c.volume_keyframes == [] for c in cards)


def test_a_muted_cutaway_stays_muted_on_every_narration_again() -> None:
    once, voices, style, plan = _narrated_cutaway()
    # The same voices return before any re-cut; every clip is unchanged (the list order of a
    # styled draft's clips already moves on a narration again, before this change).
    same = narrate_document(once, voices, [], PRESET, ROLES, style=style, plan=plan)
    assert {c.clip_id: c for c in same.clips} == {c.clip_id: c for c in once.clips}
    assert _cutaway(same).volume_keyframes == MUTED
    # A new hook voice re-cuts by the style: the cutaway is muted again.
    hook = VoicedBeat(
        beat="hook", asset=audio("asset_voice_hook_2", 3.0), duration_seconds=3.0,
        words=words("satu dua tiga empat lima enam", 3.0),
    )  # fmt: skip
    again = narrate_document(once, [hook, *voices[1:]], [], PRESET, ROLES, style=style, plan=plan)
    assert _cutaway(again).volume_keyframes == MUTED


def test_footage_with_no_main_video_under_it_still_ducks() -> None:
    document = narrate_document(draft(), [*VOICES, voiced("footage", 4.0)], [], PRESET, ROLES)
    footage = clip(document, "clip_footage_000")
    assert footage.volume_keyframes != MUTED
    assert PRESET.duck_volume in {key.volume for key in footage.volume_keyframes}


def test_spoken_title_takes_only_the_opening_words() -> None:
    voice = voiced("hook", 4, "“Naik 1.200… naik!” Lalu")
    result = narrate_document(
        draft(), [voice], [], PRESET, ROLES, opening="[curious] naik 1.200 naik", accent="NAIK"
    )
    title = clip(result, "clip_title_narration_hook")
    assert (title.from_frame, title.end_frame, title.style_slot) == (6, 96, "title_build")
    assert (title.ownership, title.source_role) == ("ai_managed", "hook")
    (cue,) = title.cues
    assert (cue.from_frame, cue.duration_in_frames) == (0, 90)
    assert [(word.from_frame, word.text, word.accent) for word in cue.words] == [
        (0, "“Naik", True),
        (30, "1.200…", False),
        (60, "naik!”", False),
    ]
    captions = clip(result, "clip_caption_narration_hook")
    assert captions.track_id == title.track_id
    assert captions.from_frame + captions.cues[0].from_frame == title.end_frame
    assert captions.cues[0].text == "Lalu"


def test_opening_alone_and_unchanged_voice_keep_the_title_correction() -> None:
    voice = voiced("main", 2, "Satu dua.")
    preset = NarrationPreset(lead_in_seconds=0.1)
    result = narrate_document(draft(), [voice], [], preset, ROLES, opening="Satu dua")
    title = clip(result, "clip_title_narration_main")
    assert title.end_frame == clip(result, "clip_narration_main").end_frame
    assert title.from_frame == clip(result, "clip_hook").end_frame + 3
    assert all(c.clip_id != "clip_caption_narration_main" for c in result.clips)
    # A title carries no full stop; the voice still reads one.
    assert (title.cues[0].text, title.cues[0].words[-1].text) == ("Satu dua", "dua")
    title.cues[0].text = "Corrected"
    again = narrate_document(result, [voice], [], preset, ROLES, opening="Satu dua")
    assert clip(again, title.clip_id).cues == title.cues


def test_title_transitions_use_the_previous_lead_and_repage_the_same_voice() -> None:
    data = payload()
    next(c for c in data["clips"] if c["clip_id"] == "clip_001").update(source_role="main")
    result = draft(data)
    for opening in (None, "satu dua", "satu dua", None, None):
        result = narrate_document(
            result, VOICES, [], PRESET, ROLES, headline="News", opening=opening
        )
        lead = 6 if opening else LEAD_IN
        hook = clip(result, "clip_hook")
        assert (hook.from_frame, hook.end_frame) == (0, lead + 60)
        main = clip(result, "clip_001")
        assert (main.heading, main.hidden) == ("News", bool(opening))
        assert (
            clip(result, "clip_caption_narration_hook")
            .cues[0]
            .text.startswith("tiga" if opening else "satu")
        )
        assert sum(c.clip_id.startswith("clip_title_narration_") for c in result.clips) == int(
            bool(opening)
        )


@pytest.mark.parametrize(
    "case", ["mismatch", "edited", "hook", "too_many", "too_long", "no_time", "hidden", "truncated"]
)
def test_spoken_title_falls_back_to_the_original_cut(case: str) -> None:
    data = payload()
    main = next(c for c in data["clips"] if c["clip_id"] == "clip_001")
    main.update(source_role="main", hidden=case == "hidden")
    if case == "edited":
        main.update(ownership="user_edited")
    if case == "hook":
        next(c for c in data["clips"] if c["clip_id"] == "clip_hook").update(
            ownership="user_edited"
        )
    text = {"too_many": "a " * 41, "too_long": "a" + "!" * 300}.get(case, "satu dua")
    voice = voiced("hook", 2, text)
    if case == "no_time":
        voice.words[1].start_seconds = 0
    if case == "truncated":
        voice.words[1].start_seconds = voice.duration_seconds
    opening = {"mismatch": "dua", "too_long": "a", "no_time": "satu", "truncated": "satu"}.get(
        case, text
    )
    normal = narrate_document(draft(data), [voice], [], PRESET, ROLES, headline="News")
    assert (
        narrate_document(draft(data), [voice], [], PRESET, ROLES, headline="News", opening=opening)
        == normal
    )
    assert clip(normal, "clip_001").hidden == (case == "hidden")


def _titled() -> EditDocumentV2:
    data = payload()
    next(c for c in data["clips"] if c["clip_id"] == "clip_001").update(source_role="main")
    return narrate_document(
        draft(data), VOICES, [], PRESET, ROLES, headline="News", opening="satu dua"
    )


def _voice_reactions_again(document: EditDocumentV2) -> EditDocumentV2:
    voices = [*VOICES[:2], voiced("reactions", 4.5)]
    return narrate_document(
        document, voices, [], PRESET, ROLES, headline="News", opening="satu dua"
    )


def test_a_removed_spoken_title_stays_removed_and_moves_nothing() -> None:
    titled = _titled()
    edited = titled.model_copy(
        update={"clips": [c for c in titled.clips if c.clip_id != "clip_title_narration_hook"]}
    )
    again = _voice_reactions_again(edited)
    assert all(c.clip_id != "clip_title_narration_hook" for c in again.clips)
    for name in ("clip_hook", "clip_001", "clip_narration_hook", "clip_caption_narration_hook"):
        assert clip(again, name) == clip(edited, name)
    # A new voice for that beat brings no title back either, and leaves no gap at the start.
    asset = VOICES[0].asset.model_copy(update={"asset_id": "asset_new"})
    voices = [replace(VOICES[0], asset=asset), *VOICES[1:]]
    back = narrate_document(edited, voices, [], PRESET, ROLES, headline="News", opening="satu dua")
    assert all(c.clip_id != "clip_title_narration_hook" for c in back.clips)
    assert clip(back, "clip_hook").from_frame == 0


def test_a_new_voice_elsewhere_keeps_what_a_person_did_to_the_title() -> None:
    titled = _titled()
    title = clip(titled, "clip_title_narration_hook")
    title.from_frame += 5
    title.locked = True
    title.hidden = True
    clip(titled, "clip_001").hidden = False  # back to the still title
    clip(titled, "clip_caption_narration_hook").cues[0].text = "Corrected"
    again = _voice_reactions_again(titled)
    assert clip(again, "clip_title_narration_hook") == title
    assert not clip(again, "clip_001").hidden
    assert clip(again, "clip_caption_narration_hook").cues[0].text == "Corrected"


def test_a_locked_main_title_is_not_replaced() -> None:
    data = payload()
    next(c for c in data["clips"] if c["clip_id"] == "clip_001").update(
        source_role="main", locked=True
    )
    result = narrate_document(draft(data), VOICES, [], PRESET, ROLES, opening="satu dua")
    assert not clip(result, "clip_001").hidden
    assert all(not c.clip_id.startswith("clip_title_narration_") for c in result.clips)


def test_a_locked_card_stays_where_it_is() -> None:
    style = BUILT_IN_STYLES["style_b"]
    lines = {"hook": "Apa?"}
    first = narrate_document(
        draft(), VOICES, [], PRESET, ROLES, style=style, card_lines=lines, opening="satu dua"
    )
    card = next(c for c in first.clips if c.clip_id.startswith("clip_style_hook_card"))
    card.locked = True
    card.from_frame = 10
    again = narrate_document(first, VOICES, [], PRESET, ROLES, opening="satu dua")
    assert clip(again, card.clip_id).from_frame == 10


def test_a_voice_moved_by_hand_is_no_sign_of_a_removed_title() -> None:
    moved = narrate_document(draft(), VOICES, [], PRESET, ROLES)
    clip(moved, "clip_narration_hook").from_frame = 20
    again = narrate_document(moved, VOICES, [], PRESET, ROLES, opening="satu dua")
    assert clip(again, "clip_title_narration_hook").from_frame == 6


def test_context_switch_removes_old_cutaways_even_without_a_recut() -> None:
    once, voices, style, plan = _narrated_cutaway()
    assert _cutaway(once).asset_id == "asset_vid_long"
    again = narrate_document(
        once, voices, [], PRESET, ROLES, style=style, plan=plan, context_assets={"asset_vid_long"}
    )
    assert not any(
        c.clip_id.startswith(("clip_style_main_plan_", "clip_style_main_credit_"))
        and getattr(c, "asset_id", "asset_vid_long") == "asset_vid_long"
        for c in again.clips
    )


@pytest.mark.parametrize(
    ("language", "handle", "expected"),
    [("en", None, "Another incident"), ("id", "@" + "a" * 299, "Kejadian lain · @" + "a" * 283)],
)
def test_context_credit_on_planned_footage(language, handle, expected) -> None:
    voices = [*VOICES, voiced("footage", 5.0, PHRASED)]
    plan = _cutaway_plan(voices)
    plan.beats[0].beat = "footage"
    plan.shots[0].handle = handle
    result = narrate_document(
        draft(),
        voices,
        [],
        NarrationPreset(language=language),
        ROLES,
        style=BUILT_IN_STYLES["style_b"],
        plan=plan,
        context_assets={"asset_vid_long"},
    )
    assert any(
        c.clip_id.startswith("clip_style_footage_credit_") and c.heading == expected
        for c in result.clips
    )


def test_every_context_window_keeps_a_label_including_cursor_gaps() -> None:
    voices = [*VOICES, voiced("footage", 5.0, PHRASED)]
    plan = _cutaway_plan(voices)
    plan.beats[0].beat = "footage"
    plan.shots[0].handle = None
    result = narrate_document(
        draft(),
        voices,
        [],
        PRESET,
        ROLES,
        style=BUILT_IN_STYLES["style_b"],
        plan=plan,
        context_assets={"asset_vid_long"},
    )

    def frames(c):
        return set(range(c.from_frame, c.end_frame))

    shown = set().union(
        *(
            frames(c)
            for c in result.clips
            if getattr(c, "asset_id", None) == "asset_vid_long" and not c.hidden
        )
    )
    labelled = set().union(
        *(frames(c) for c in result.clips if getattr(c, "heading", None) == "Kejadian lain")
    )
    assert shown and shown == labelled


def test_a_later_beat_does_not_run_over_what_an_earlier_beat_showed() -> None:
    from adrie_control_plane.domain.planner import PlanPhrase, PlanShot, words_key

    voices = [voiced("hook", 2.0), voiced("main", 5.0, PHRASED), voiced("reactions", 5.0, PHRASED)]
    plan = _cutaway_plan(voices)
    plan.shots = [
        PlanShot(
            shot_id=f"S{i}", asset_id="asset_main", source="main",
            start_seconds=i * 2.0, end_seconds=i * 2.0 + 2.0,
        )
        for i in range(10)
    ]  # fmt: skip
    main = plan.beats[0]
    main.beat, main.words_key = "main", words_key(voices[1].words)
    main.phrases = [
        PlanPhrase(phrase_id=f"P{i}", first_word=2 * i, last_word=2 * i + 1, text="", base=base)
        for i, base in enumerate((["S4"], ["S5"], ["S6"]))
    ]
    later = main.model_copy(deep=True, update={"beat": "reactions"})
    later.words_key = words_key(voices[2].words)
    for phrase in later.phrases:
        phrase.base = []
    plan.beats.append(later)
    document = narrate_document(
        draft(), voices, [], PRESET, ROLES, style=BUILT_IN_STYLES["style_b"], plan=plan
    )
    mains = {t.track_id for t in document.tracks if t.kind == "main_video"}
    seen: list[int] = []
    for shot in document.clips:
        if isinstance(shot, TimelineVideoClip) and shot.track_id in mains and not shot.hidden:
            seen += range(shot.source_from_frame, shot.source_from_frame + shot.duration_in_frames)
    # Three phrases of 50 frames each: they run at most half a second into a seen moment.
    assert len(seen) - len(set(seen)) <= 3 * 15

    # With nothing picked anywhere the main video simply runs on: its own beats are not "shown".
    for phrase in main.phrases:
        phrase.base = []
    plain = narrate_document(
        draft(), voices, [], PRESET, ROLES, style=BUILT_IN_STYLES["style_b"], plan=plan
    )
    runs = [c for c in plain.clips if isinstance(c, TimelineVideoClip) and c.track_id in mains]
    assert runs and all(c.source_from_frame == c.from_frame for c in runs if not c.hidden)


def test_a_shorter_new_plan_leaves_no_blank_screen() -> None:
    """A beat without the main video under it was filled only as far as the old cut's own clips
    reached: three of nine stored drafts ended in or held 1 to 5 s of nothing (2026-12-30)."""

    def written(document: EditDocumentV2, planned: set[int], voice: str) -> Any:
        spoken = replace(voiced("footage", 5.0, PHRASED), asset=audio(voice, 5.0))
        voices = [*VOICES, spoken]
        plan = _cutaway_plan(voices)
        plan.beats[0].beat = "footage"
        base = plan.shots[0]
        plan.shots = [
            base.model_copy(update={"shot_id": f"S{i}", "start_seconds": a, "end_seconds": b})
            for i, (a, b) in enumerate(full)
        ]
        for i, phrase in enumerate(plan.beats[0].phrases):
            phrase.base = [f"S{i}"] if i in planned else []
        style = BUILT_IN_STYLES["style_a"]
        return narrate_document(document, voices, [], PRESET, ROLES, style=style, plan=plan)

    def blank(document: EditDocumentV2) -> int:
        span = next(s for s in beat_spans(document, ROLES) if s.beat == "footage")
        frames = set(range(span.start_frame, span.start_frame + span.duration_in_frames))
        for clip in document.clips:
            if isinstance(clip, TimelineVideoClip) and not clip.hidden:
                frames -= set(range(clip.from_frame, clip.end_frame))
        return len(frames)

    full = [(i * 2.0, i * 2.0 + 2.0) for i in range(6)]
    # A first cut that plans every phrase, and two that leave a clip at one end only.
    for before in ({0, 1, 2}, {0, 1}, {1, 2}):
        for after in ({0}, {2}, {0, 1}, {1, 2}, set()):
            first = written(draft(), before, "asset_voice_one")
            assert blank(first) == 0
            assert blank(written(first, after, "asset_voice_two")) == 0, (before, after)


def _without_footage(photo_for: set[int]) -> tuple[EditDocumentV2, Any]:
    """A part whose footage was left out in the import and whose words are pictured by a photo
    of the post for the phrases in `photo_for`: what is written, and that photo."""
    from adrie_control_plane.domain.edit_document_operations import apply_edit_operations
    from adrie_control_plane.domain.planner import split_phrases

    left_out = {"kind": "remove_clip", "operation_id": "op_1", "clip_id": "clip_footage_000"}
    document = apply_edit_operations(draft(), [RemoveClip.model_validate(left_out)])
    voices = [*VOICES, voiced("footage", 12.0, " ".join([PHRASED] * 3))]
    plan = _cutaway_plan(voices)
    plan.beats[0].beat = "footage"
    photo = AssetRef(
        asset_id="asset_slide",
        project_id="project_001",
        kind="image",
        width=1440,
        height=1800,
        has_audio=False,
        validation_state="ready",
    )
    slide = {"shot_id": "P", "asset_id": photo.asset_id, "source": "photo", "handle": None}
    slide |= {"start_seconds": 0.0, "end_seconds": 10.0}
    plan.shots, plan.assets = [plan.shots[0].model_copy(update=slide)], [photo]
    style = BUILT_IN_STYLES["style_a"]
    phrase = plan.beats[0].phrases[0]
    ranges = split_phrases(voices[-1].words, *style.cuts.band())
    assert len(ranges) > 3
    plan.beats[0].phrases = [
        phrase.model_copy(
            update={
                "phrase_id": f"P{i}",
                "first_word": first,
                "last_word": last,
                "base": ["P"] if i in photo_for else [],
            }
        )
        for i, (first, last) in enumerate(ranges)
    ]
    return narrate_document(document, voices, [], PRESET, ROLES, style=style, plan=plan), photo


@pytest.mark.parametrize("photo_for", [set(), {0}, {0, 1, 2}, {2}])
def test_a_part_without_footage_of_its_own_shows_the_main_video(photo_for: set[int]) -> None:
    """14 of 47 seconds were black: the wrong clip was left out of the import, the post's photo
    stood for one phrase, and nothing else was there to fill the part (2026-12-30)."""
    written, photo = _without_footage(photo_for)
    span = next(s for s in beat_spans(written, ROLES) if s.beat == "footage")
    pictures = [c for c in written.clips if isinstance(c, TimelineVideoClip) and not c.hidden]
    blank = set(range(span.start_frame, span.start_frame + span.duration_in_frames))
    for c in pictures:
        blank -= set(range(c.from_frame, c.end_frame))
    assert not blank
    inside = [c for c in pictures if c.from_frame >= span.start_frame]
    main_tracks = {t.track_id for t in written.tracks if t.kind == "main_video"}
    main = next(c.asset_id for c in pictures if c.track_id in main_tracks)
    assert {c.asset_id for c in inside} == {main} | ({photo.asset_id} if photo_for else set())


def test_a_photo_asked_for_again_with_nothing_under_it_stays_within_the_limit() -> None:
    limit = BUILT_IN_STYLES["style_a"].cuts.hold_seconds
    once, photo = _without_footage({0})
    again, _ = _without_footage(set(range(20)))

    def seconds(document: EditDocumentV2) -> float:
        clips = [c for c in document.clips if getattr(c, "asset_id", None) == photo.asset_id]
        assert len(clips) == 1
        return clips[0].duration_in_frames / FPS

    assert seconds(once) < seconds(again) <= limit


def test_a_photo_of_another_shape_is_shown_whole() -> None:
    """The planner's photos join the draft with its cut: their size was unknown to the style, so
    a post's text was cut off at both sides (2026-12-30)."""
    written, photo = _without_footage({0})
    shown = next(c for c in written.clips if getattr(c, "asset_id", None) == photo.asset_id)
    assert (shown.fit, shown.background) == ("contain", "blur_fill")


def test_only_a_bare_beat_is_filled_and_only_with_its_own_shots() -> None:
    from adrie_control_plane.domain.planner import words_key

    voices = [VOICES[0], voiced("main", 5.0, PHRASED), VOICES[2], voiced("footage", 5.0, PHRASED)]

    def written(document: EditDocumentV2, *, planned: bool, voice: str) -> EditDocumentV2:
        plan = _cutaway_plan(voices)
        base = plan.shots[0]
        photo = {"shot_id": "P", "asset_id": "asset_card_a", "source": "photo"}
        plan.shots = [base.model_copy(update=photo)] + [
            base.model_copy(
                update={"shot_id": f"S{i}", "start_seconds": i * 2.0, "end_seconds": i * 2.0 + 2}
            )
            for i in range(3)
        ]
        main = plan.beats[0]
        footage = main.model_copy(
            deep=True, update={"beat": "footage", "words_key": words_key(voices[3].words)}
        )
        plan.beats.append(footage)
        main.phrases[1].base = ["P"] if planned else []
        for i, phrase in enumerate(footage.phrases):
            phrase.base = [f"S{i}"] if planned else []
        said = [replace(v, asset=audio(f"{voice}_{v.beat}", v.duration_seconds)) for v in voices]
        style = BUILT_IN_STYLES["style_a"]
        return narrate_document(document, said, [], PRESET, ROLES, style=style, plan=plan)

    def shown(document: EditDocumentV2, beat: str) -> set[str]:
        main_tracks = {t.track_id for t in document.tracks if t.kind == "main_video"}
        return {
            c.asset_id
            for c in document.clips
            if isinstance(c, TimelineVideoClip)
            and c.clip_id.startswith(f"clip_style_{beat}_")
            and c.track_id not in main_tracks
        }

    first = written(draft(), planned=True, voice="asset_one")
    assert shown(first, "main") == {"asset_card_a"} and shown(first, "footage") == {
        "asset_vid_long"
    }
    again = written(first, planned=False, voice="asset_two")
    # The main video runs under its own beat, so nothing is laid over it there.
    assert shown(again, "main") == set() and shown(again, "footage") == {"asset_vid_long"}


def test_context_without_a_credit_gets_a_label_even_without_a_planner() -> None:
    result = narrate_document(
        draft(),
        VOICES,
        [],
        NarrationPreset(language="en"),
        ROLES,
        context_assets={"asset_vid_long"},
    )
    footage = clip(result, "clip_footage_000")
    assert any(
        getattr(c, "heading", None) == "Another incident"
        and (c.from_frame, c.end_frame) == (footage.from_frame, footage.end_frame)
        for c in result.clips
    )


def test_context_label_follows_a_language_change_and_a_return_to_story() -> None:
    voices = [*VOICES, voiced("footage", 5.0, PHRASED)]
    plan = _cutaway_plan(voices)
    plan.beats[0].beat = "footage"
    plan.shots[0].handle = "@example"
    first = narrate_document(
        draft(),
        voices,
        [],
        PRESET,
        ROLES,
        style=BUILT_IN_STYLES["style_b"],
        plan=plan,
        context_assets={"asset_vid_long"},
    )
    second = narrate_document(
        first, voices, [], NarrationPreset(language="en"), ROLES, context_assets={"asset_vid_long"}
    )
    third = narrate_document(second, voices, [], PRESET, ROLES)
    for doc, title in [
        (first, "Kejadian lain · @example"),
        (second, "Another incident · @example"),
        (third, "@example"),
    ]:
        assert {
            c.heading for c in doc.clips if c.clip_id.startswith("clip_style_footage_credit_")
        } == {title}


def test_a_context_clip_trimmed_by_hand_keeps_one_label_that_follows_it() -> None:
    kept = {"context_assets": {"asset_vid_long"}}
    first = narrate_document(draft(), VOICES, [], PRESET, ROLES, **kept)
    footage = clip(first, "clip_footage_000")
    footage.duration_in_frames -= 40
    again = narrate_document(first, VOICES, [], PRESET, ROLES, **kept)
    footage = clip(again, "clip_footage_000")
    labels = [c for c in again.clips if getattr(c, "heading", None) == "Kejadian lain"]
    assert [(c.from_frame, c.end_frame) for c in labels] == [
        (footage.from_frame, footage.end_frame)
    ]


def test_a_second_context_clip_after_a_deleted_one_gets_its_own_label() -> None:
    kept = {"context_assets": {"asset_vid_long"}}
    first = narrate_document(draft(), VOICES, [], PRESET, ROLES, **kept)
    footage = clip(first, "clip_footage_000")
    footage.duration_in_frames = 100
    label = next(c for c in first.clips if getattr(c, "heading", None) == "Kejadian lain")
    label.duration_in_frames = 100
    second = footage.model_copy(update={"clip_id": "clip_second", "from_frame": footage.end_frame})
    at = first.clips.index(footage)
    gone = next(c for c in first.clips[:at] if c.clip_id != "clip_main_000")
    first.clips.insert(at + 1, second)
    first.clips.remove(gone)
    again = narrate_document(first, VOICES, [], PRESET, ROLES, **kept)
    shown = [c for c in again.clips if getattr(c, "asset_id", None) == "asset_vid_long"]
    labels = [c for c in again.clips if getattr(c, "heading", None) == "Kejadian lain"]
    assert len(shown) == 2
    assert [(c.from_frame, c.end_frame) for c in labels] == [
        (c.from_frame, c.end_frame) for c in shown
    ]
    assert len({c.clip_id for c in again.clips}) == len(again.clips)


@pytest.mark.parametrize("style_key", [None, "style_b", "replan"])
@pytest.mark.parametrize("protected", ["", "locked", "user_edited", "footage"])
def test_imported_credit_on_revoice(style_key, protected) -> None:
    doc, voices, _, plan = _narrated_cutaway()
    shot = _cutaway(doc)
    label = next(c for c in doc.clips if c.clip_id.startswith("clip_style_main_credit_"))
    heading = "@source"
    imported = label.model_copy(
        update={
            "clip_id": "clip_credit",
            "ownership": "user_edited" if protected == "user_edited" else "ai_managed",
            "locked": protected == "locked",
            "source_role": "creator_footage" if protected == "footage" else "main",
            "heading": heading,
        }
    )
    doc.clips.append(imported)
    next(t for t in doc.tracks if t.track_id == label.track_id).clip_ids.append(imported.clip_id)
    if style_key == "replan":
        doc = doc.model_copy(update={"style": None})
        style_key = "style_b"
    result = narrate_document(
        doc, voices, [], PRESET, ROLES, style=BUILT_IN_STYLES.get(style_key), plan=plan
    )
    if protected == "footage":
        assert all(c.clip_id != imported.clip_id for c in result.clips)
        return
    main = clip(result, imported.clip_id)
    assert main.heading == heading
    assert clip(result, label.clip_id) == label
    if protected:
        assert (main.from_frame, main.end_frame) == (shot.from_frame, shot.end_frame)
    else:
        start, end = _main_window(result)
        assert start <= main.from_frame < main.end_frame <= end
        assert main.duration_in_frames >= FPS
        assert main.end_frame <= shot.from_frame or main.from_frame >= shot.end_frame


def test_a_style_that_holds_keeps_the_cutaway_and_its_credit_over_the_next_phrase() -> None:
    """Spec 2026-12-30: one picture, one credit, one main clip under them."""
    from adrie_control_plane.domain.style_templates import BUILT_IN_STYLES

    style = BUILT_IN_STYLES["style_b"]
    voices = [voiced("hook", 2.0), voiced("main", 5.0, PHRASED), voiced("reactions", 4.0)]
    plan = _cutaway_plan(voices)
    plan.shots[0].take = (1.0, 9.0)
    plan.beats[0].phrases[2].hold = True
    plain = style.model_copy(update={"cuts": style.cuts.model_copy(update={"hold_seconds": None})})
    lengths = {}
    for name, chosen in (("cut", plain), ("held", style)):
        document = narrate_document(draft(), voices, [], PRESET, ROLES, style=chosen, plan=plan)
        shot = _cutaway(document)
        credit = next(c for c in document.clips if c.clip_id.startswith("clip_style_main_credit_"))
        assert credit.duration_in_frames == shot.duration_in_frames
        lengths[name] = shot.duration_in_frames
        _, end = _main_window(document)
        assert (shot.end_frame == end) is (name == "held")
    assert lengths["held"] > lengths["cut"]


OWNERS = {
    "asset_vid_long": "@satu",
    "asset_vid_two": "YouTube/dua",
    "asset_main": "YouTube/asal",
}


def _two_owners() -> EditDocumentV2:
    """The draft with a second footage clip of another account, and the import's label on each."""
    data = payload()
    footage = next(c for c in data["clips"] if c["clip_id"] == "clip_footage_000")
    ref = next(a for a in data["asset_refs"] if a["asset_id"] == "asset_vid_long")
    end = footage["from_frame"] + footage["duration_in_frames"]
    second = {**footage, "clip_id": "clip_footage_001", "asset_id": "asset_vid_two"}
    second["scene_id"] = None
    data["clips"].append({**second, "from_frame": end})
    data["asset_refs"].append({**ref, "asset_id": "asset_vid_two"})
    data["canvas"]["duration_in_frames"] = end + footage["duration_in_frames"]
    text = next(c for c in data["clips"] if c["kind"] == "text")
    labels = [
        {
            **text,
            "clip_id": f"clip_label_{n}",
            "from_frame": start,
            "duration_in_frames": footage["duration_in_frames"],
            "heading": heading,
            "body": "",
            "style_slot": "credit",
            "source_role": "footage",
            "ownership": "ai_managed",
            "scene_id": None,
        }
        for n, (start, heading) in enumerate([(footage["from_frame"], "@satu"), (end, "@dua")])
    ]
    data["clips"] += labels
    for track in data["tracks"]:
        if track["track_id"] == footage["track_id"]:
            track["clip_ids"].append("clip_footage_001")
        if track["track_id"] == text["track_id"]:
            track["clip_ids"] += [label["clip_id"] for label in labels]
    return EditDocumentV2.model_validate(data)


def _credited(document: EditDocumentV2) -> list[tuple[str, set[str]]]:
    """Every frame of the footage part: the video on top and the credits shown over it."""
    span = next(s for s in beat_spans(document, ROLES) if s.beat == "footage")
    videos = [c for c in document.clips if isinstance(c, TimelineVideoClip) and not c.hidden]
    credits = [c for c in document.clips if getattr(c, "style_slot", None) == "credit"]
    out = []
    for frame in range(span.start_frame, span.start_frame + span.duration_in_frames):
        on = [c for c in videos if c.from_frame <= frame < c.end_frame]
        assert len(on) == 1
        out.append(
            (on[0].asset_id, {c.heading for c in credits if c.from_frame <= frame < c.end_frame})
        )
    return out


@pytest.mark.parametrize("planned", [False, True])
def test_every_cut_of_the_footage_part_names_the_account_it_shows(planned: bool) -> None:
    """The style cuts the clips in turn while the import's labels lay end to end: 335 of 504
    frames named another account, and with a plan none was named (2026-12-31)."""
    voices = [*VOICES, voiced("footage", 9.0, " ".join([PHRASED] * 2))]
    plan = _cutaway_plan(voices)
    plan.beats[0].beat = "footage"
    ranges = split_phrases(voices[-1].words, *BUILT_IN_STYLES["style_a"].cuts.band())
    plan.beats[0].phrases = [
        PlanPhrase(phrase_id=f"P{i}", first_word=a, last_word=b, text="")
        for i, (a, b) in enumerate(ranges)
    ]
    written = narrate_document(
        _two_owners(),
        voices,
        [],
        PRESET,
        ROLES,
        style=BUILT_IN_STYLES["style_a"],
        plan=plan if planned else None,
        owner_credits=OWNERS,
    )
    shown = _credited(written)
    assert {asset for asset, _ in shown} == {"asset_vid_long", "asset_vid_two"}
    assert all(names == {OWNERS[asset]} for asset, names in shown)


def test_a_main_video_moment_chosen_for_the_footage_part_is_shown_there() -> None:
    """The footage part has no main video under it, so a moment of the main video the planner
    chose for it was lost: all 20 of them in 10 of 18 stored plans (2026-12-31)."""
    voices = [*VOICES, voiced("footage", 9.0, " ".join([PHRASED] * 2))]
    plan = _cutaway_plan(voices)
    plan.beats[0].beat = "footage"
    moment = {"shot_id": "S1", "asset_id": "asset_main", "source": "main", "handle": None}
    moment |= {"start_seconds": 20.0, "end_seconds": 25.0}
    plan.shots = [plan.shots[0].model_copy(update=moment)]
    ranges = split_phrases(voices[-1].words, *BUILT_IN_STYLES["style_a"].cuts.band())
    plan.beats[0].phrases = [
        PlanPhrase(
            phrase_id=f"P{i}", first_word=a, last_word=b, text="", base=["S1"] if i == 1 else []
        )
        for i, (a, b) in enumerate(ranges)
    ]
    written = narrate_document(
        _two_owners(),
        voices,
        [],
        PRESET,
        ROLES,
        style=BUILT_IN_STYLES["style_a"],
        plan=plan,
        owner_credits=OWNERS,
    )
    span = next(s for s in beat_spans(written, ROLES) if s.beat == "footage")
    (shot,) = [
        c
        for c in written.clips
        if getattr(c, "asset_id", None) == "asset_main" and c.from_frame >= span.start_frame
    ]
    assert shot.source_from_frame == 600
    shown = _credited(written)
    assert all(names == {OWNERS[asset]} for asset, names in shown)
    assert {asset for asset, _ in shown} == set(OWNERS)


def test_the_main_videos_credit_keeps_its_time_on_screen() -> None:
    """Laid end to end with the title it shrank with a long video: under 2 s in 19 of 28 stored
    drafts, and 3 frames in the draft of a 13-minute video (2026-12-31)."""
    data = payload()
    title = next(c for c in data["clips"] if c["clip_id"] == "clip_001")
    title.update(source_role="main", duration_in_frames=300, scene_id=None)
    credit = {**title, "clip_id": "clip_credit", "heading": "@asal", "style_slot": "credit"}
    credit |= {"body": "", "duration_in_frames": 90}
    data["clips"].append(credit)
    next(t for t in data["tracks"] if t["track_id"] == title["track_id"])["clip_ids"].append(
        "clip_credit"
    )
    voices = [voiced("hook", 2.0), voiced("main", 5.0), voiced("reactions", 4.0)]
    first = narrate_document(draft(data), voices, [], PRESET, ROLES)
    voice, shown = clip(first, "clip_narration_main"), clip(first, "clip_credit")
    assert (shown.from_frame, shown.duration_in_frames) == (voice.from_frame, 90)
    assert clip(first, "clip_001").duration_in_frames == voice.duration_in_frames


def _main_credit(name: str | None, *, before: bool = True, by: str = "ai_managed") -> str | None:
    data = payload()
    title = next(c for c in data["clips"] if c["clip_id"] == "clip_001")
    title.update(source_role="main", scene_id=None)
    if before:
        credit = {**title, "clip_id": "clip_credit", "heading": "@klipku", "style_slot": "credit"}
        data["clips"].append({**credit, "body": "", "ownership": by})
        next(t for t in data["tracks"] if t["track_id"] == title["track_id"])["clip_ids"].append(
            "clip_credit"
        )
    written = narrate_document(draft(data), VOICES, [], PRESET, ROLES, main_credit=name)
    return next((c.heading for c in written.clips if c.clip_id == "clip_credit"), None)


def test_the_main_videos_credit_names_the_account_the_materials_do() -> None:
    assert _main_credit("YouTube/asal") == "YouTube/asal"
    assert _main_credit("YouTube/asal", before=False) == "YouTube/asal"
    assert _main_credit("") is None  # a repost whose source is unknown
    assert _main_credit(None) == "@klipku"  # materials that could not be read change nothing
    assert _main_credit("YouTube/asal", by="user_edited") == "@klipku"  # a person's own words
