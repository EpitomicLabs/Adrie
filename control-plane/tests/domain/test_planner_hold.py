"""Holding a picture while the sentence stays on the same thing (spec 2026-12-30)."""

from __future__ import annotations

from typing import Any

from adrie_control_plane.domain.planner import (
    BeatPlan,
    DraftPlan,
    PlanCard,
    PlanPhrase,
    PlanShot,
    reuse_picks,
)
from adrie_control_plane.domain.planner_assign import BeatAssignment, assign_beat
from adrie_control_plane.domain.style_templates import BUILT_IN_STYLES, CutRules
from adrie_control_plane.voice.ports import WordTiming

FPS = 30.0


def shot(
    shot_id: str, start: float, end: float, take: tuple[float, float] | None = None, **more: Any
):
    return PlanShot(
        **{
            "shot_id": shot_id, "asset_id": "f1", "source": "footage", "start_seconds": start,
            "end_seconds": end, "take": take, "handle": "@a", **more,
        }
    )  # fmt: skip


PLAN = DraftPlan(
    shots=[
        shot("S1", 0.0, 3.0, (0.0, 9.0)),
        shot("S5", 3.0, 6.0, (0.0, 9.0)),
        shot("S6", 6.0, 9.0, (0.0, 9.0)),
        shot("S2", 20.0, 23.0),
        shot("S3", 0.0, 10.0, asset_id="photo", source="photo"),
        shot("S4", 0.0, 3.0, (0.0, 9.0), asset_id="main", source="main", handle=None),
    ],
    cards=[
        PlanCard(card_id="C1", asset_id="card1", item_id="comment_001", kind="comment_card"),
        PlanCard(card_id="C2", asset_id="card2", item_id="comment_002", kind="comment_card"),
    ],
)


def ph(*base: str, hold: bool = False, overlay: str | None = None, soundbite: bool = False):
    return PlanPhrase(
        phrase_id="P1", first_word=0, last_word=1, text="", base=list(base), overlay=overlay,
        soundbite=soundbite, hold=hold,
    )  # fmt: skip


def cut(
    phrases: list[PlanPhrase],
    hold_seconds: float | None = 6.0,
    step: int = 60,
    plan: DraftPlan = PLAN,
    main_frames: int = 9000,
    background: bool = True,
) -> BeatAssignment:
    windows = [(i * step, (i + 1) * step) for i in range(len(phrases))]
    return assign_beat(
        "main", phrases, windows, plan, FPS, "main", 300 if main_frames > 300 else 0, background,
        set(), {"main": main_frames, "f1": 900}, hold_seconds=hold_seconds,
    )  # fmt: skip


def layer(result: BeatAssignment, name: str) -> list[tuple[str, int, int]]:
    return [(s.asset_id, s.from_frame, s.duration) for s in result.shots if s.layer == name]


def test_a_held_phrase_adds_its_time_to_the_picture_before() -> None:
    held = cut([ph("S1"), ph(hold=True), ph("S2")])
    assert layer(held, "broll") == [("f1", 0, 120), ("f1", 120, 60)]
    assert layer(held, "main") == [("main", 0, 120), ("main", 120, 60)]  # one zoom, not two


def test_a_style_without_a_limit_cuts_as_before() -> None:
    assert cut([ph("S1"), ph(hold=True)], None) == cut([ph("S1"), ph()], None)
    assert cut([ph("S1"), ph("S2", hold=True)], None) == cut([ph("S1"), ph("S2")], None)


def test_the_built_in_styles_hold_and_a_template_does_not_unless_it_asks() -> None:
    assert CutRules(max_shot_seconds=2.4).hold_seconds is None
    assert all(style.cuts.hold_seconds == 7.0 for style in BUILT_IN_STYLES.values())


def test_a_hold_ends_at_the_limit_and_the_phrase_takes_its_own_picture() -> None:
    held = cut([ph("S1"), ph(hold=True), ph("S2", hold=True)], 5.0)
    assert layer(held, "broll") == [("f1", 0, 120), ("f1", 120, 60)]


def test_a_hold_never_runs_past_the_end_of_the_take() -> None:
    held = cut([ph("S2", "S1"), ph(hold=True)])  # S2 is a take of 3 s; two phrases are 4 s
    assert layer(held, "broll") == [("f1", 0, 60), ("f1", 60, 60)]
    assert [s.source_from_frame for s in held.shots if s.layer == "broll"] == [600, 0]


def test_a_picture_from_another_video_ends_the_hold() -> None:
    """The operator liked holds over one video and not one that hid another (2026-12-30)."""
    held = cut([ph("S1"), ph("S3", hold=True), ph(hold=True)])
    assert layer(held, "broll") == [("f1", 0, 60), ("photo", 60, 120)]
    # The same video, or a picture the viewer has already seen, does not end it.
    assert layer(cut([ph("S1"), ph("S2", hold=True)]), "broll") == [("f1", 0, 120)]
    again = cut([ph("S3"), ph("S1"), ph("S3", hold=True)])
    assert layer(again, "broll") == [("photo", 0, 60), ("f1", 60, 120)]


def test_a_photo_stays_for_several_phrases() -> None:
    held = cut([ph("S3"), ph(hold=True), ph(hold=True)], 6.0)
    assert layer(held, "broll") == [("photo", 0, 180)]


def test_a_shot_of_the_main_video_is_held_as_one_picture() -> None:
    assert layer(cut([ph("S4"), ph(hold=True)]), "main") == [("main", 0, 120)]


def test_where_no_picture_was_found_there_is_nothing_to_hold() -> None:
    """The next phrase keeps its own picture."""
    assert cut([ph(), ph("S2", hold=True)]) == cut([ph(), ph("S2")])
    assert cut([ph("gone"), ph("S2", hold=True)]) == cut([ph("gone"), ph("S2")])


def test_the_running_main_video_is_one_picture_while_it_lasts() -> None:
    assert layer(cut([ph(), ph(hold=True)]), "main") == [("main", 0, 120)]  # one zoom, not two
    assert layer(cut([ph(), ph("gone", hold=True)]), "main") == [("main", 0, 120)]
    # A main video of 3 s would stand still in a window of 4 s; without one there is nothing.
    for more in ({"main_frames": 90}, {"background": False}):
        assert cut([ph(), ph(hold=True)], **more) == cut([ph(), ph()], **more)
    # The style's limit counts for it too.
    long = cut([ph(), *[ph(hold=True)] * 3])
    assert layer(long, "main") == [("main", 0, 180), ("main", 180, 60)]
    # A card whose own picture is gone enters over it for its own phrase.
    carded = cut([ph("gone", overlay="C1"), ph(hold=True)])
    assert layer(carded, "main") == [("main", 0, 120)]
    assert [(c.from_frame, c.duration, c.full) for c in carded.cards] == [(0, 60, False)]


def test_the_first_phrase_and_a_soundbite_are_never_held() -> None:
    held = cut([ph("S1", hold=True), ph("S4", hold=True, soundbite=True)])
    assert layer(held, "broll") == [("f1", 0, 60)]
    assert layer(held, "main") == [("main", 0, 60), ("main", 60, 60)]


def test_a_card_enters_over_the_held_picture_for_its_own_phrase() -> None:
    held = cut([ph("S1"), ph(hold=True, overlay="C1"), ph(hold=True)])
    assert layer(held, "broll") == [("f1", 0, 180)]
    assert [(c.from_frame, c.duration, c.full) for c in held.cards] == [(60, 60, False)]


def test_a_full_card_stays_also_over_a_phrase_with_a_picture_of_its_own() -> None:
    held = cut([ph(overlay="C1"), ph("S1", hold=True)])
    assert layer(held, "broll") == []
    assert [(c.asset_id, c.from_frame, c.duration, c.full) for c in held.cards] == [
        ("card1", 0, 120, True)
    ]


def test_a_card_that_fills_the_screen_is_the_picture_that_stays() -> None:
    held = cut([ph(overlay="C1"), ph(hold=True), ph("S1")])
    assert [(c.asset_id, c.from_frame, c.duration, c.full) for c in held.cards] == [
        ("card1", 0, 120, True)
    ]
    swapped = cut([ph(overlay="C1"), ph(hold=True, overlay="C2")])
    assert [(c.asset_id, c.from_frame, c.duration, c.full) for c in swapped.cards] == [
        ("card1", 0, 60, True),
        ("card2", 60, 60, True),
    ]


def test_every_phrase_start_stays_known() -> None:
    assert cut([ph("S1"), ph(hold=True), ph("S2")]).phrase_starts == [0, 60, 120]


def test_a_revoice_with_the_same_words_keeps_the_hold() -> None:
    words = [WordTiming(text=t, start_seconds=i, end_seconds=i + 1) for i, t in enumerate("abcd")]
    first, second = ph("S1"), ph(hold=True).model_copy(update={"first_word": 2, "last_word": 3})
    stored = BeatPlan(beat="main", words_key="k", phrases=[first, second])
    assert [p.hold for p in reuse_picks(stored, [(0, 1), (2, 3)], words)] == [False, True]


def test_a_plan_and_a_style_that_hold_nothing_are_stored_as_before() -> None:
    """The models refuse unknown fields: an older image must still read what this one wrote."""
    assert "take" not in shot("S9", 0.0, 3.0).model_dump(mode="json")
    assert "hold" not in ph("S1").model_dump(mode="json")
    assert "hold_seconds" not in CutRules(max_shot_seconds=2.4).model_dump(mode="json")
    held = ph(hold=True)
    assert PlanPhrase.model_validate(held.model_dump(mode="json")) == held


def froms(result: BeatAssignment) -> list[tuple[int, int]]:
    return [(s.source_from_frame, s.duration) for s in result.shots if s.layer == "broll"]


def test_a_picture_near_the_end_of_its_take_starts_earlier_to_be_held() -> None:
    assert froms(cut([ph("S6"), ph(hold=True)])) == [(150, 120)]  # 5 to 9 s, not 6 to 10


def test_what_a_hold_has_shown_is_not_shown_again() -> None:
    held = cut([ph("S1"), ph(hold=True, overlay="C1"), ph("S5", "S2")], step=75)
    assert froms(held) == [(0, 150), (600, 75)]  # S5 (3 to 6 s) was mostly shown: S2 instead


def test_a_hold_does_not_run_over_what_was_already_shown() -> None:
    held = cut([ph("S5"), ph("S1"), ph(hold=True)], step=75)
    assert froms(held) == [(90, 75), (0, 75)]  # S1 may not run on into S5


def test_a_hold_shows_no_moment_twice() -> None:
    held = cut([ph("S5"), ph("S1"), ph(hold=True)])  # 4 s from S1 would show 1 s of S5 again
    assert froms(held) == [(90, 60), (0, 60)]


def test_a_plan_that_knows_its_takes_cuts_as_before_without_holds() -> None:
    known, plain = (
        PLAN,
        PLAN.model_copy(
            update={"shots": [s.model_copy(update={"take": None}) for s in PLAN.shots]}
        ),
    )
    phrases = [ph("S1"), ph("S5")]
    for limit in (None, 9.0):  # 4 s windows over shots of 3 s
        a, b = (cut(phrases, limit, step=120, plan=plan) for plan in (known, plain))
        assert a == b


def test_a_soundbite_that_is_held_still_starts_on_its_words() -> None:
    said = ph("S6", soundbite=True)
    assert froms(cut([said, ph(hold=True)])) == [(180, 60)]  # not a second earlier


def test_a_hold_leaves_a_soundbite_its_words() -> None:
    said = ph("S5", soundbite=True)
    assert froms(cut([ph("S1"), ph(hold=True), said], step=75)) == [(0, 75), (90, 75)]


def test_a_main_video_that_starts_over_starts_at_its_first_shot() -> None:
    """What comes before it was left out: the source's own title (2026-12-30)."""
    first = shot("S4", 2.0, 3.0, asset_id="main", source="main", handle=None)
    plan = PLAN.model_copy(update={"shots": [first]})
    again = cut([ph(), ph(), ph()], plan=plan, main_frames=150)  # 6 s of a video of 5 s
    assert [s.source_from_frame for s in again.shots] == [0, 60, 60]
