"""Planner stage 1: the deterministic assigner (spec 2026-11-13, 5.5 and 5.7)."""

from __future__ import annotations

import json
from pathlib import Path

from adrie_control_plane.domain.planner import (
    BeatPlan,
    DraftPlan,
    PlanCard,
    PlanPhrase,
    PlanShot,
    soundbite,
)
from adrie_control_plane.domain.planner_assign import assign_beat, pick_bases

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "planner"
FPS = 30.0


def shot(
    shot_id: str, asset: str, source: str, start: float, end: float, handle: str | None = None
):
    return PlanShot(
        shot_id=shot_id,
        asset_id=asset,
        source=source,  # type: ignore[arg-type]
        start_seconds=start,
        end_seconds=end,
        handle=handle,
    )


SHOT_LIST = [
    shot("S1", "main_asset", "main", 0.0, 3.0),
    shot("S2", "main_asset", "main", 3.0, 6.0),
    shot("S7", "main_asset", "main", 20.0, 21.0),
    shot("S8", "main_asset", "main", 21.0, 21.4),
    shot("S40", "f1", "footage", 2.0, 5.0, "@kompascomreport"),
    shot("S41", "f2", "footage", 0.0, 0.5, "@metropolitan.id"),
]
SHOTS = {s.shot_id: s for s in SHOT_LIST}
PLAN = DraftPlan(
    shots=SHOT_LIST,
    cards=[PlanCard(card_id="C2", asset_id="card2", item_id="comment_002", kind="comment_card")],
)
SRC = {"main_asset": 9000, "f1": 300, "f2": 20}


def ph(base: list[str] | None = None, overlay: str | None = None, soundbite: bool = False):
    return PlanPhrase(
        phrase_id="P1",
        first_word=0,
        last_word=1,
        text="",
        base=base or [],
        overlay=overlay,
        soundbite=soundbite,
    )


def test_no_shot_repeats_across_the_draft() -> None:
    used: set[str] = set()
    first = pick_bases([ph(base=["S1"])], SHOTS, [1.5], used)
    second = pick_bases([ph(base=["S1", "S2"])], SHOTS, [1.5], used)
    assert first == ["S1"] and second == ["S2"]


def test_a_shot_shorter_than_half_its_window_is_passed_over() -> None:
    assert pick_bases([ph(base=["S8", "S1"])], SHOTS, [2.0], set()) == ["S1"]


def test_a_soundbite_is_taken_even_when_shorter_than_half_its_window() -> None:
    assert pick_bases([ph(base=["S8"], soundbite=True)], SHOTS, [9.0], set()) == ["S8"]


def test_nothing_fits_falls_back_to_the_main_video() -> None:
    a = assign_beat("main", [ph()], [(0, 45)], PLAN, FPS, "main_asset", 300, True, set(), SRC)
    assert [(s.layer, s.asset_id, s.source_from_frame, s.duration) for s in a.shots] == [
        ("main", "main_asset", 300, 45)
    ]
    assert a.cards == [] and a.phrase_starts == [0]


def test_a_soundbite_jump_cuts_the_main_video() -> None:
    a = assign_beat(
        "main", [ph(base=["S2"], soundbite=True), ph()], [(0, 45), (45, 90)], PLAN, FPS,
        "main_asset", 300, True, set(), SRC,
    )  # fmt: skip
    assert [(s.layer, s.source_from_frame) for s in a.shots] == [("main", 90), ("main", 135)]


def test_footage_base_rides_over_the_running_main_video_with_a_credit() -> None:
    a = assign_beat(
        "main", [ph(base=["S40"])], [(0, 45)], PLAN, FPS, "main_asset", 300, True, set(), SRC
    )
    assert {s.layer for s in a.shots} == {"main", "broll"}
    broll = next(s for s in a.shots if s.layer == "broll")
    assert (broll.asset_id, broll.source_from_frame, broll.credit) == ("f1", 60, "@kompascomreport")
    main = next(s for s in a.shots if s.layer == "main")
    assert (main.source_from_frame, main.duration, main.credit) == (300, 45, None)


def test_a_short_footage_shot_ends_at_its_own_end_over_the_main_video() -> None:
    a = assign_beat(
        "main", [ph(base=["S41"], soundbite=True)], [(0, 90)], PLAN, FPS, "main_asset", 0, True,
        set(), SRC,
    )  # fmt: skip
    broll = next(s for s in a.shots if s.layer == "broll")
    assert broll.duration == 15 and not broll.hold


def test_a_short_footage_shot_holds_inside_its_source_on_the_footage_beat() -> None:  # Focus 5
    a = assign_beat(
        "footage", [ph(base=["S41"], soundbite=True)], [(0, 90)], PLAN, FPS, None, 0, False,
        set(), SRC,
    )  # fmt: skip
    broll = next(s for s in a.shots if s.layer == "broll")
    assert broll.hold and broll.source_from_frame < 20 and broll.duration == 90


def test_nothing_fits_on_the_footage_beat_leaves_the_window_to_the_rhythm() -> None:
    a = assign_beat("footage", [ph()], [(0, 45)], PLAN, FPS, None, 0, False, set(), SRC)
    assert a.shots == [] and a.phrase_starts == [0]


def test_card_with_no_base_fills_the_screen() -> None:
    a = assign_beat(
        "reactions", [ph(overlay="C2")], [(0, 45)], PLAN, FPS, "main_asset", 0, True, set(), SRC
    )
    assert [(c.asset_id, c.item_id, c.full, c.from_frame, c.duration) for c in a.cards] == [
        ("card2", "comment_002", True, 0, 45)
    ]
    assert {s.layer for s in a.shots} == {"main"}


def test_card_over_a_base_is_an_overlay() -> None:
    a = assign_beat(
        "reactions", [ph(base=["S1"], overlay="C2")], [(0, 45)], PLAN, FPS, "main_asset", 0, True,
        set(), SRC,
    )  # fmt: skip
    assert [c.full for c in a.cards] == [False]


def fixture_blind_first_shot_score() -> float:
    """The middle counting (spec 4): blind picks only, the first base shot, a main-video fallback
    counted fine where the operator picked no shot."""
    right = total = 0
    for path in sorted(FIXTURES.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        shots = {
            s["shot"]: PlanShot(
                shot_id=s["shot"],
                asset_id=s["asset_id"],
                source=s["source"],
                start_seconds=s["start"],
                end_seconds=s["end"],
                said=s["said"],
            )
            for s in data["shots"]
        }
        mains = [s for s in shots.values() if s.source == "main"]
        phrases, windows = [], []
        for p in data["phrases"]:
            heard = soundbite(p["text"], mains)
            answer = data["answer_v3"].get(p["id"], {"base": []})
            phrases.append(
                PlanPhrase(
                    phrase_id=p["id"],
                    first_word=0,
                    last_word=0,
                    text=p["text"],
                    base=heard or answer["base"],
                    soundbite=bool(heard),
                )
            )
            windows.append(p["end"] - p["start"])
        picks = pick_bases(phrases, shots, windows, set())
        for p, pick in zip(data["phrases"], picks, strict=True):
            own = {x for x in data["blind"][p["id"]]["own"] if not x.startswith("C")}
            total += 1
            right += (pick in own) if own else (pick is None or shots[pick].source == "main")
    return right / total


def test_the_trial_answers_keep_the_blind_first_shot_score() -> None:
    score = fixture_blind_first_shot_score()
    print(f"blind first-shot score on the trial fixtures: {score:.2f}")
    assert score >= 0.60, score


def test_a_style_cap_lets_a_shorter_shot_cover_a_long_phrase() -> None:
    # Operator, 2026-11-17 (item 86): a 1.6 s podcast shot under a 4 s Style A phrase needs no
    # 2 s; the style caps the half rule at its shortest shot (1.5 s). Style B has no cap.
    podcast = {"S9": shot("S9", "f3", "footage", 0.0, 1.6, "@curhatbang")}
    assert pick_bases([ph(base=["S9"])], podcast, [4.0], set()) == [None]
    assert pick_bases([ph(base=["S9"])], podcast, [4.0], set(), cap_seconds=1.5) == ["S9"]
    short = {"S10": shot("S10", "f3", "footage", 0.0, 1.2, "@curhatbang")}
    assert pick_bases([ph(base=["S10"])], short, [4.0], set(), cap_seconds=1.5) == [None]


PHOTO = PlanShot(
    shot_id="S50", asset_id="photo", source="photo", start_seconds=0.0, end_seconds=10.0
)  # fmt: skip
WITH_PHOTO = PLAN.model_copy(update={"shots": [*SHOT_LIST, PHOTO]})


def _photo_run(phrases: list[PlanPhrase], used: set[str], main_frames: int = 60):  # type: ignore[no-untyped-def]
    windows = [(i * 45, (i + 1) * 45) for i in range(len(phrases))]
    beat = assign_beat(
        "main", phrases, windows, WITH_PHOTO, FPS, "main_asset", 0, True, used,
        {"main_asset": main_frames},
    )  # fmt: skip
    return [s.from_frame for s in beat.shots if s.asset_id == "photo"]


def test_a_photo_of_the_post_covers_the_main_video_once_it_has_run_out() -> None:
    # edoc_b6dad6b9: an 8 s video under 37 s of voice held one frame while the photo sat unused.
    assert _photo_run([ph(), ph(), ph(), ph()], set()) == [45]


def test_a_photo_never_covers_a_main_video_that_still_plays() -> None:
    assert _photo_run([ph(), ph()], set(), main_frames=9000) == []


def test_a_photo_the_planner_chose_waits_for_its_phrase() -> None:
    assert _photo_run([ph(), ph(), ph(), ph(base=["S50"])], set()) == [135]


def test_a_photo_shown_in_an_earlier_beat_does_not_return() -> None:
    assert _photo_run([ph(), ph(), ph()], {"S50"}) == []


def test_a_main_video_that_has_run_out_starts_again_instead_of_standing_still() -> None:
    windows = [(i * 45, (i + 1) * 45) for i in range(4)]
    beat = assign_beat(
        "main", [ph(), ph(), ph(), ph(base=["S2"])], windows, PLAN, FPS, "main_asset", 0, True,
        set(), {"main_asset": 100},
    )  # fmt: skip
    # S2 starts at frame 90 of 100: it moves up until the phrase is filled.
    assert [(s.source_from_frame, s.hold) for s in beat.shots] == [
        (0, False), (45, False), (0, False), (55, False),
    ]  # fmt: skip


def test_a_photo_takes_the_longest_phrase_after_the_main_video_ran_out() -> None:
    # Its first free phrase lasted 1.07 s on edoc_b6dad6b9: too short to read a photo.
    windows = [(0, 90), (90, 122), (122, 210), (210, 250)]
    beat = assign_beat(
        "main", [ph(), ph(), ph(), ph()], windows, WITH_PHOTO, FPS, "main_asset", 0, True, set(),
        {"main_asset": 100},
    )  # fmt: skip
    assert [s.from_frame for s in beat.shots if s.asset_id == "photo"] == [122]


def test_a_photo_is_not_spent_under_a_card() -> None:
    assert _photo_run([ph(), ph(overlay="C2"), ph()], set()) == [90]


# The same moment twice (2026-12-30): 9 of 9 cuts showed one again while other shots were unseen.
def _main_run(phrases: list[PlanPhrase], at: int, **more: object) -> list[int]:
    """Where in its source the main video starts under each 1.4 s phrase."""
    windows = [(n * 42, n * 42 + 42) for n in range(len(phrases))]
    given = {"used": set(), "shown": [], **more}
    a = assign_beat(
        "main", phrases, windows, PLAN, FPS, "main_asset", at, True,
        given["used"], SRC, shown=given["shown"],
    )  # fmt: skip
    return [s.source_from_frame for s in a.shots if s.layer == "main"]


def test_the_main_video_does_not_run_over_a_moment_it_has_shown() -> None:
    # S2 (90-180) is spoken over first; back at 0 the video would run into it again.
    shown: list[tuple[str, int, int]] = [("main_asset", 0, 90)]
    assert _main_run([ph()], 30, shown=shown) == [90]  # S1 was seen, S2 was not
    assert shown[-1] == ("main_asset", 90, 132)
    assert _main_run([ph()], 300, shown=[("main_asset", 0, 90)]) == [300]  # new: it runs on


def test_a_glimpse_of_a_shown_moment_does_not_move_the_main_video() -> None:
    assert _main_run([ph()], 80, shown=[("main_asset", 0, 95)]) == [80]
    assert _main_run([ph()], 79, shown=[("main_asset", 0, 95)]) == [90]


def test_the_main_video_leaves_a_later_phrase_its_shot() -> None:
    # S2 is asked for by the second phrase, so the first may not spend it.
    shown = [("main_asset", 0, 90)]
    assert _main_run([ph(), ph(base=["S2"])], 30, shown=shown) == [600, 90]


def test_a_main_video_with_nothing_unseen_runs_as_before() -> None:
    assert _main_run([ph()], 30, shown=[("main_asset", 0, 9000)]) == [30]


def test_what_footage_hides_of_the_main_video_was_not_shown() -> None:
    shown: list[tuple[str, int, int]] = []
    _main_run([ph(base=["S40"])], 300, shown=shown)
    assert shown == []
    _main_run([ph(base=["S41"], soundbite=True)], 300, shown=shown)  # half a second of it
    assert shown == [("main_asset", 315, 342)]


def test_a_shot_the_main_video_ran_over_is_not_picked_again() -> None:
    used: set[str] = set()
    _main_run([ph(), ph()], 0, used=used)
    assert "S1" in used and "S2" not in used
    # A soundbite plays on its words, seen or not.
    said: set[str] = set()
    shown: list[tuple[str, int, int]] = []
    windows = [(0, 90)]
    spoken = [ph(base=["S1"], soundbite=True)]
    plan = PLAN.model_copy(
        update={"beats": [BeatPlan(beat="reactions", words_key="k", phrases=spoken)]}
    )
    assign_beat("main", [ph()], windows, plan, FPS, "main_asset", 0, True, said, SRC, shown=shown)
    assert "S1" not in said


def test_another_movie_seen_says_nothing_about_the_main_video() -> None:
    assert _main_run([ph()], 30, shown=[("f1", 0, 90)]) == [30]


def test_a_main_shot_a_phrase_asked_for_was_shown() -> None:
    shown: list[tuple[str, int, int]] = []
    _main_run([ph(base=["S2"])], 300, shown=shown)
    assert shown == [("main_asset", 90, 132)]


def test_a_main_video_at_its_end_goes_to_an_unseen_shot_before_starting_over() -> None:
    shown = [("main_asset", 0, 90)]
    windows = [(0, 42)]
    a = assign_beat(
        "main", [ph()], windows, PLAN, FPS, "main_asset", 610, True, set(),
        {"main_asset": 640}, shown=shown,
    )  # fmt: skip
    assert [s.source_from_frame for s in a.shots] == [90]
