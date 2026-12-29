"""A style's cut rhythm: where a beat's shots fall and what each shows (spec 2026-11-10, 4)."""

from __future__ import annotations

from adrie_control_plane.domain.style_cuts import ShotSource, least_shown, plan_shots
from adrie_control_plane.domain.style_templates import CutRules

FPS = 30
IMAGE = ShotSource(asset_id="asset_photo", kind="image", source_from_frame=0, source_frames=None)
LONG = ShotSource(asset_id="asset_long", kind="video", source_from_frame=0, source_frames=3000)


def rules(max_seconds: float, **changes: object) -> CutRules:
    return CutRules(max_shot_seconds=max_seconds, **changes)  # type: ignore[arg-type]


def test_shots_never_exceed_max() -> None:
    shots = plan_shots(0, 330, [LONG], rules(5.0), FPS)
    assert all(shot.duration <= 150 for shot in shots)
    assert sum(shot.duration for shot in shots) == 330


def test_cuts_snap_to_sentence_ends() -> None:
    shots = plan_shots(0, 260, [LONG], rules(5.0), FPS, sentence_ends=[100, 200])
    assert [shot.from_frame for shot in shots] == [0, 100, 200]


def test_a_beat_shorter_than_one_shot_gets_one_shot() -> None:
    shots = plan_shots(0, 20, [LONG], rules(5.0), FPS)
    assert [(shot.from_frame, shot.duration) for shot in shots] == [(0, 20)]


def test_a_short_tail_merges() -> None:
    shots = plan_shots(0, 155, [LONG], rules(5.0), FPS)
    assert [(shot.from_frame, shot.duration) for shot in shots] == [(0, 155)]


def test_materials_cycle_and_a_short_movie_hands_over() -> None:
    short = ShotSource(asset_id="asset_short", kind="video", source_from_frame=0, source_frames=40)
    shots = plan_shots(0, 200, [short, IMAGE], rules(3.0), FPS)
    assert all(shot.source is not None for shot in shots)
    for shot in shots:
        if shot.source == short:
            assert shot.source_from_frame + shot.duration <= 40
    assert sum(shot.duration for shot in shots) == 200


def test_materials_take_turns() -> None:
    shots = plan_shots(0, 360, [LONG, IMAGE], rules(3.0), FPS)
    assert [shot.source for shot in shots[:4]] == [LONG, IMAGE, LONG, IMAGE]


def test_a_movie_resumes_where_its_last_shot_stopped() -> None:
    shots = plan_shots(0, 180, [LONG], rules(3.0), FPS)
    assert [shot.source_from_frame for shot in shots] == [0, 90]


def test_cards_sit_between_facts() -> None:
    shots = plan_shots(
        0,
        600,
        [LONG, IMAGE],
        rules(3.0, card_between_facts=True),
        FPS,
        card_slots=2,
        card_frames=60,
    )
    sources = [shot.source for shot in shots]
    assert sources[2] is None and sources[5] is None
    assert sources.count(None) == 2
    assert sum(shot.duration for shot in shots) == 600


def test_no_sources_gives_no_shots() -> None:
    assert plan_shots(0, 100, [], rules(3.0), FPS) == []


def test_a_single_movie_that_runs_out_starts_again() -> None:
    # Operator, 2026-12-29: 20 of a draft's 62 seconds stood still on a last frame.
    movie = ShotSource(
        asset_id="asset_m", kind="video", source_from_frame=150, source_frames=240, restart_from=10
    )
    shots = plan_shots(0, 270, [movie], rules(3.0), FPS)
    assert sum(shot.duration for shot in shots) == 270
    assert not any(s.hold for s in shots) and 10 in [s.source_from_frame for s in shots]
    assert all(s.source_from_frame + s.duration <= 240 for s in shots)


def test_a_single_movie_shorter_than_a_shot_holds_its_last_frame() -> None:
    # Started again within every shot it would flicker (2026-11-10, narrowed 2026-12-29).
    short = ShotSource(asset_id="asset_short", kind="video", source_from_frame=0, source_frames=40)
    shots = plan_shots(0, 200, [short], rules(3.0), FPS)
    assert sum(shot.duration for shot in shots) == 200
    # The first shot plays the movie out and holds; later shots hold its last frame.
    assert [s.source_from_frame for s in shots] == [0] + [39] * (len(shots) - 1)
    assert all(s.hold for s in shots)


def _from(need: int, *shown: tuple[int, int], own: int = 0) -> int:
    movie = ShotSource("asset_m", "video", own, 600)
    return least_shown(movie, need, [("asset_m", a, b) for a, b in shown]).source_from_frame


def test_a_movie_starts_where_it_repeats_least() -> None:
    assert _from(100) == 0
    assert _from(100, (0, 90)) == 90
    # Only its middle was shown: from the start it repeats 40 frames, from after it 173.
    assert _from(573, (360, 400)) == 0
    # Overlapping parts count once, and a part of another movie not at all.
    assert _from(100, (0, 90), (0, 90), (80, 200)) == 200
    other = [("asset_other", 0, 90)]
    assert least_shown(LONG, 100, other).source_from_frame == 0


def test_a_movie_never_starts_before_its_own_start() -> None:
    assert _from(100, (10, 90), own=60) == 90
    assert _from(500, (300, 420), own=260) == 260
    assert _from(300, (0, 50), (260, 600), own=260) == 260


def test_a_movie_moved_on_starts_again_from_its_own_start() -> None:
    movie = least_shown(ShotSource("asset_m", "video", 10, 600), 100, [("asset_m", 10, 400)])
    assert (movie.source_from_frame, movie.restart_from) == (400, 10)
    shots = plan_shots(0, 300, [movie], rules(5.0), FPS)
    assert [s.source_from_frame for s in shots] == [400, 10]
    two = [movie, ShotSource("asset_n", "video", 0, 20)]
    shots = plan_shots(0, 450, two, rules(5.0), FPS)
    assert 400 not in [s.source_from_frame for s in shots[1:]]


def test_a_photo_has_no_start_to_move() -> None:
    assert least_shown(IMAGE, 100, [("asset_photo", 0, 90)]) == IMAGE
