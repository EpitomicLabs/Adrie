"""The cut preview: a style's cuts from the script's estimated timing, before any voice."""

from __future__ import annotations

from adrie_control_plane.assembly.people_pictures import TRACK
from adrie_control_plane.assembly.style_preview import estimated_words, preview_document
from adrie_control_plane.domain.edit_document_v2 import (
    TimelineAudioClip,
    TimelineCaptionClip,
    TimelineTrack,
    TimelineVideoClip,
)
from adrie_control_plane.domain.narration import NarrationPreset, NarrationScript
from adrie_control_plane.domain.style_templates import BUILT_IN_STYLES
from tests.assembly.test_narration_timeline import PRESET, ROLES, draft

SCRIPT = NarrationScript.model_validate(
    {
        "beats": [
            {"beat": "hook", "text": "Satu dua tiga. Empat lima?", "card_line": "Kok bisa ya?"},
            {"beat": "main", "text": "Enam tujuh delapan sembilan sepuluh. Sebelas dua belas."},
            {"beat": "reactions", "text": "Warganet malah tertawa."},
        ],
        "sfx_cues": [],
    }
)


def test_estimated_words_follow_the_preset_rate() -> None:
    script = NarrationScript.model_validate(
        {"beats": [{"beat": "hook", "text": "a b c d e f g h i."}], "sfx_cues": []}
    )
    words = estimated_words(script, NarrationPreset(words_per_second=3.0))
    assert len(words["hook"]) == 9
    assert words["hook"][-1].end_seconds == 3.0


def test_the_preview_is_cut_like_the_style() -> None:
    b = BUILT_IN_STYLES["style_b"]
    preview = preview_document(draft(), b, SCRIPT, PRESET, ROLES)
    shots = [
        c
        for c in preview.clips
        if isinstance(c, TimelineVideoClip) and c.clip_id.startswith("clip_style_")
    ]
    assert shots and all(c.duration_in_frames <= 90 + 30 for c in shots)
    assert {c.style_slot for c in preview.clips if isinstance(c, TimelineCaptionClip)} == {
        "kinetic"
    }
    # No voice is made for a preview: its stand-in voices never reach the document.
    assert not [
        c for c in preview.clips if isinstance(c, TimelineAudioClip) and "preview" in c.asset_id
    ]
    assert not [a for a in preview.asset_refs if "preview" in a.asset_id]


def test_the_people_of_the_last_voice_are_not_in_the_preview() -> None:
    a, plain = BUILT_IN_STYLES["style_a"], draft()
    clip = next(c for c in plain.clips if isinstance(c, TimelineVideoClip))
    person = clip.model_copy(update={"clip_id": "clip_person_main_0", "track_id": TRACK})
    track = TimelineTrack(track_id=TRACK, kind="b_roll", label="People", order=len(plain.tracks))
    shown = plain.model_copy(
        update={
            "clips": [*plain.clips, person],
            "tracks": [*plain.tracks, track.model_copy(update={"clip_ids": [person.clip_id]})],
        }
    )

    assert preview_document(shown, a, SCRIPT, PRESET, ROLES) == preview_document(
        plain, a, SCRIPT, PRESET, ROLES
    )


def test_the_preview_shows_the_card_lines() -> None:
    from adrie_control_plane.domain.edit_document_v2 import TimelineTextClip

    preview = preview_document(draft(), BUILT_IN_STYLES["style_b"], SCRIPT, PRESET, ROLES)
    cards = [c for c in preview.clips if isinstance(c, TimelineTextClip) and c.style_slot == "card"]
    assert [c.heading for c in cards] == ["Kok bisa ya?"]


def test_the_preview_skips_the_title_card_like_the_first_voice() -> None:
    # Deferred minor (2026-11-10): the first narration starts the main video after its title
    # card, so the preview does too.
    a = BUILT_IN_STYLES["style_a"]

    def main_starts(document) -> int:  # type: ignore[no-untyped-def]
        mains = {t.track_id for t in document.tracks if t.kind == "main_video"}
        return min(
            c.source_from_frame
            for c in document.clips
            if isinstance(c, TimelineVideoClip) and c.track_id in mains
        )

    assert main_starts(preview_document(draft(), a, SCRIPT, PRESET, ROLES)) < 30
    assert main_starts(preview_document(draft(), a, SCRIPT, PRESET, ROLES, intro_frames=30)) >= 30


def test_estimated_words_strips_audio_tags() -> None:
    """A tag is not spoken, so it is no preview caption and takes no time (spec 2026-11-24)."""
    script = NarrationScript.model_validate(
        {
            "beats": [{"beat": "hook", "text": "[curious] Kelihatannya sih [amused] Mutant suka."}],
            "sfx_cues": [],
        }
    )
    words = estimated_words(script, NarrationPreset(words_per_second=2.0))
    assert [word.text for word in words["hook"]] == ["Kelihatannya", "sih", "Mutant", "suka."]
    assert words["hook"][-1].end_seconds == 2.0


def test_cut_preview_delays_the_hook_card_until_after_the_spoken_title() -> None:
    script = SCRIPT.model_copy(update={"opening": "Satu dua tiga", "accent": "dua"})
    preview = preview_document(draft(), BUILT_IN_STYLES["style_b"], script, PRESET, ROLES)
    title = next(
        c
        for c in preview.clips
        if isinstance(c, TimelineCaptionClip) and c.style_slot == "title_build"
    )
    assert title.cues[0].words[1].accent
    card = next(c for c in preview.clips if c.clip_id.startswith("clip_style_hook_card_"))
    assert card.from_frame >= title.end_frame
    assert (
        card.end_frame
        <= next(c for c in preview.clips if c.clip_id == "clip_caption_narration_hook").end_frame
    )
