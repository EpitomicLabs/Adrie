"""The planner's deterministic assigner (spec 2026-11-13, 5.5 and 5.7). Pure.

A plan says which shots and card suit each phrase; this turns that into frames. The main video
keeps running underneath on the beats it plays under, a soundbite jump-cuts it, footage rides
over it on the b-roll with its credit, and a card sits on top. No shot is used twice in a draft.
Once the main video has run out, a photo of the post covers it and it starts again underneath: a
draft of an 8 s video stood still for 20 of its 62 seconds (edoc_b6dad6b9).
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from collections.abc import Set as AbstractSet
from dataclasses import dataclass, replace
from typing import Literal

from adrie_control_plane.domain.narration import BeatId
from adrie_control_plane.domain.planner import DraftPlan, PlanPhrase, PlanShot
from adrie_control_plane.domain.studio_imports import context_credit

#: A model pick must last at least this share of its phrase window (a soundbite need not).
MIN_SHARE_OF_WINDOW = 0.5
#: A held picture may run this far into a shot shown elsewhere before it counts as a repeat.
BLINK_SECONDS = 0.1
#: More than this of a moment already shown is a repeat, and the main video goes to unseen parts.
SEEN_SECONDS = 0.5


@dataclass(frozen=True)
class PlannedShot:
    from_frame: int
    duration: int
    asset_id: str
    source_from_frame: int
    layer: Literal["main", "broll"]
    #: Past the source's last frame, hold it.
    hold: bool
    #: The footage source's @account, shown over the shot.
    credit: str | None


@dataclass(frozen=True)
class PlannedCard:
    from_frame: int
    duration: int
    asset_id: str
    item_id: str
    #: No base under it: the card fills the screen instead of sitting on top.
    full: bool


@dataclass(frozen=True)
class BeatAssignment:
    beat: BeatId
    shots: list[PlannedShot]
    cards: list[PlannedCard]
    phrase_starts: list[int]


def pick_bases(
    phrases: Sequence[PlanPhrase],
    shots: Mapping[str, PlanShot],
    windows_seconds: Sequence[float],
    used: set[str],
    cap_seconds: float | None = None,
) -> list[str | None]:
    """Per phrase, the base shot to show, or None for the main-video fallback. A soundbite takes
    its first unused shot whatever its length; a model pick needs half its window, never more
    than `cap_seconds` when the style sets one. `used` is shared by the caller across the whole
    draft, so a shot never repeats."""
    picks: list[str | None] = []
    for phrase, window in zip(phrases, windows_seconds, strict=True):
        chosen = None
        for shot_id in phrase.base:
            shot = shots.get(shot_id)
            if shot is None or shot_id in used:
                continue
            needed = MIN_SHARE_OF_WINDOW * window
            if cap_seconds is not None:
                needed = min(needed, cap_seconds)
            long_enough = shot.end_seconds - shot.start_seconds >= needed
            if phrase.soundbite or long_enough:
                chosen = shot_id
                break
        if chosen is not None:
            used.add(chosen)
        picks.append(chosen)
    return picks


def _take(shot: PlanShot) -> tuple[float, float]:
    return shot.take or (shot.start_seconds, shot.end_seconds)


def _covered(asset_id: str, start: float, end: float, shots: Mapping[str, PlanShot]) -> set[str]:
    """The video's shots of which more than a blink shows between two source times."""
    return {
        shot_id
        for shot_id, s in shots.items()
        if s.asset_id == asset_id
        and min(end, s.end_seconds) - max(start, s.start_seconds) > BLINK_SECONDS
    }


def hold_bases(
    phrases: Sequence[PlanPhrase],
    windows: Sequence[tuple[int, int]],
    shots: Mapping[str, PlanShot],
    fps: float,
    used: set[str],
    cap_seconds: float | None,
    hold_seconds: float | None,
    spoken_shots: set[str],
    cards: AbstractSet[str],
    main_seconds: float,
) -> tuple[list[int], list[str | None], dict[str, float]]:
    """Per phrase, the phrase whose picture it shows (itself unless held) and that picture; and
    where a held picture starts in its video. A held phrase stays on the picture before it, a
    shot or a card that fills the screen, while the style's limit and the take allow, starting it
    earlier in the take when that is what it needs, and never over a shot already shown or one a
    soundbite needs. After that it takes a picture of its own (spec 2026-12-30), and so it does when
    the planner found it one in another video, which a hold would hide. Where neither
    phrase has one, the main video running under them is the picture, if its `main_seconds` last."""
    leads: list[int] = []
    picks: list[str | None] = []
    begins: dict[str, float] = {}
    own: set[str] = set()  # what the picture on screen has shown so far
    for index, (phrase, (start, end)) in enumerate(zip(phrases, windows, strict=True)):
        # A photo asked for again, with no main video to go on under it, stays as if held.
        same = shots.get(picks[-1] or "") if index and main_seconds == 0 else None
        again = same is not None and same.source == "photo" and phrase.base[:1] == [same.shot_id]
        if hold_seconds is not None and (phrase.hold or again) and index and not phrase.soundbite:
            lead = leads[-1]
            shot = shots.get(picks[lead] or "")
            seconds = (end - windows[lead][0]) / fps
            full_card = not phrases[lead].base and phrases[lead].overlay in cards
            fits = seconds <= hold_seconds and (shot is not None or full_card)
            if shot is not None and fits:
                window = [(end - start) / fps]
                wanted = shots.get(
                    pick_bases([phrase], shots, window, set(used), cap_seconds)[0] or ""
                )
                fits = wanted is None or wanted.asset_id == shot.asset_id
            if shot is not None and fits:
                first, last = _take(shot)
                shown = (used | spoken_shots) - own
                # A soundbite starts on its words; any other picture may start earlier.
                earlier = [] if phrases[lead].soundbite else [last - seconds]
                for begin in (shot.start_seconds, *earlier):
                    covers = _covered(shot.asset_id, begin, begin + seconds, shots)
                    fits = begin >= first and begin + seconds <= last + 1e-6 and not covers & shown
                    if fits:
                        begins[shot.shot_id] = begin
                        own |= covers
                        used |= covers
                        break
            if fits:
                leads.append(lead)
                picks.append(picks[lead])
                continue
            if not phrase.base:
                phrase = phrase.model_copy(update={"base": phrases[lead].base})
        picks += pick_bases([phrase], shots, [(end - start) / fps], used, cap_seconds)
        if hold_seconds is not None and phrase.hold and index and picks[-2:] == [None, None]:
            seconds = (end - windows[leads[-1]][0]) / fps
            if seconds <= min(hold_seconds, main_seconds):
                leads.append(leads[-1])
                continue
        leads.append(index)
        own = {picks[-1] or ""}
    return leads, picks, begins


def assign_beat(
    beat: BeatId,
    phrases: Sequence[PlanPhrase],
    windows: Sequence[tuple[int, int]],
    plan: DraftPlan,
    fps: float,
    main_asset: str | None,
    main_from_frame: int,
    background: bool,
    used: set[str],
    source_frames: Mapping[str, int],
    cap_seconds: float | None = None,
    context_assets: set[str] | frozenset[str] = frozenset(),
    language: str = "id",
    hold_seconds: float | None = None,
    shown: list[tuple[str, int, int]] | None = None,
) -> BeatAssignment:
    """The beat's shots and cards in timeline frames. `main_from_frame` is the main video's
    source frame at the beat's start; `background` says the main video plays under this beat.
    `shown` is what the viewer has seen of the main video, in its own frames, shared by the caller
    across the draft as `used` is: the main video goes on with an unseen shot, while there is one,
    rather than over a moment already shown (2026-12-30)."""
    shown = shown if shown is not None else []
    shots = {
        shot.shot_id: shot
        for shot in plan.shots
        if shot.asset_id not in context_assets or (beat == "footage" and shot.source == "footage")
    }
    cards = {card.card_id: card for card in plan.cards}

    def frames_of(asset_id: str) -> float:
        return source_frames.get(asset_id, math.inf)

    spoken, starts = phrases, [start for start, _ in windows]
    said = {s for b in plan.beats for p in b.phrases if p.soundbite for s in p.base[:1]}
    said |= {s for p in phrases if p.soundbite for s in p.base[:1]}
    leads, picks, begins = hold_bases(
        phrases,
        windows,
        shots,
        fps,
        used,
        cap_seconds,
        hold_seconds,
        said,
        cards.keys(),
        frames_of(main_asset) / fps if main_asset is not None else 0.0,
    )
    # From here on a picture and the phrases it is held over are one window.
    ends = {lead: end for lead, (_, end) in zip(leads, windows, strict=True)}
    phrases = [phrases[lead] for lead in ends]
    picks = [picks[lead] for lead in ends]
    phrase_windows = windows
    windows = [(windows[lead][0], end) for lead, end in ends.items()]
    placed: list[PlannedShot] = []
    placed_cards: list[PlannedCard] = []
    main_at, ran_out = main_from_frame, False
    chosen = {shot_id for phrase in phrases for shot_id in phrase.base}
    chosen |= {s for b in plan.beats for phrase in b.phrases for s in phrase.base}
    spare = [s for s in shots.values() if s.source == "photo" and s.shot_id not in used | chosen]

    def fitted(asset_id: str, source_from: int, length: int) -> int:
        """The latest start that still fills the window, when the source is long enough to."""
        latest = frames_of(asset_id) - length
        return source_from if latest < 0 else int(min(source_from, latest))

    def main(start: int, length: int, source_from: int, asset_id: str) -> None:
        placed.append(
            PlannedShot(
                from_frame=start,
                duration=length,
                asset_id=asset_id,
                source_from_frame=source_from,
                layer="main",
                hold=source_from + length > frames_of(asset_id),
                credit=None,
            )
        )

    def unseen(asset_id: str, start: int, end: int) -> bool:
        seen = (min(end, b) - max(start, a) for asset, a, b in shown if asset == asset_id)
        return sum(max(0, frames) for frames in seen) <= SEEN_SECONDS * fps

    def fresh(asset_id: str, length: int) -> int | None:
        """The first shot of the main video to run on with: unseen, and asked for by no phrase."""
        own = [s for s in shots.values() if s.source == "main" and s.asset_id == asset_id]
        last = min(frames_of(asset_id), max((s.end_seconds for s in own), default=0.0) * fps)
        for shot in sorted(own, key=lambda s: s.start_seconds):
            begin = round(shot.start_seconds * fps)
            covers = _covered(asset_id, begin / fps, (begin + length) / fps, shots)
            if (
                begin + length <= last
                and not covers & chosen
                and unseen(asset_id, begin, begin + length)
            ):
                return begin
        return None

    # The planner leaves out what the main video skips: the source's own title.
    opens = round(
        fps * min((s.start_seconds for s in shots.values() if s.source == "main"), default=0.0)
    )
    # Where the main video starts under each phrase, and the phrases it only repeats itself for.
    under: list[int] = []
    repeats: list[int] = []
    for index, (pick, (start, end)) in enumerate(zip(picks, windows, strict=True)):
        length = end - start
        shot = shots.get(pick) if pick is not None else None
        if shot is not None and shot.source == "main":
            begin = begins.get(shot.shot_id, shot.start_seconds)
            main_at = fitted(shot.asset_id, round(begin * fps), length)
        elif main_asset is not None:
            over = main_at + length > frames_of(main_asset)
            again = over or not unseen(main_asset, main_at, main_at + length)
            onward = fresh(main_asset, length) if again else None
            if onward is not None:
                main_at = onward
            elif over and frames_of(main_asset) >= length:
                main_at = fitted(main_asset, opens, length)
                ran_out = True
            if ran_out and shot is None and not phrases[index].overlay:
                repeats.append(index)
        under.append(main_at)
        if shot is not None and shot.source == "main":
            shown.append((shot.asset_id, main_at, main_at + length))
        elif main_asset is not None and background:
            # Footage hides the main video for as long as it lasts.
            hidden = 0
            if shot is not None:
                hidden = round((_take(shot)[1] if pick in begins else shot.end_seconds) * fps)
                hidden -= round(begins.get(shot.shot_id, shot.start_seconds) * fps)
            if hidden < length:
                shown.append((main_asset, main_at + hidden, main_at + length))
        main_at += length
    # What it ran over is spent, except for a soundbite, which plays on its words.
    used |= {
        s.shot_id
        for s in shots.values()
        if s.source == "main"
        and s.shot_id not in said
        and 2
        * sum(
            max(0, min(b, s.end_seconds * fps) - max(a, s.start_seconds * fps))
            for asset, a, b in shown
            if asset == s.asset_id
        )
        > (s.end_seconds - s.start_seconds) * fps
    }
    longest = sorted(repeats, key=lambda i: windows[i][0] - windows[i][1])[: len(spare)]
    for index, photo in zip(sorted(longest) if background else [], spare, strict=False):
        picks[index] = photo.shot_id
        used.add(photo.shot_id)

    for pick, (start, end), main_at in zip(picks, windows, under, strict=True):
        length = end - start
        shot = shots.get(pick) if pick is not None else None
        if shot is not None and shot.source == "main":
            main(start, length, main_at, shot.asset_id)
        else:
            if background and main_asset is not None:
                main(start, length, main_at, main_asset)
            if shot is not None:
                begin = begins.get(shot.shot_id, shot.start_seconds)
                # Only a picture held past its shot runs on through the take.
                last = _take(shot)[1] if shot.shot_id in begins else shot.end_seconds
                own = max(1, round((last - begin) * fps))
                # Over the main video a short shot ends at its own end; alone it plays on.
                duration = min(length, own) if background and main_asset is not None else length
                source_from = fitted(shot.asset_id, round(begin * fps), duration)
                placed.append(
                    PlannedShot(
                        from_frame=start,
                        duration=duration,
                        asset_id=shot.asset_id,
                        source_from_frame=source_from,
                        layer="broll",
                        hold=source_from + duration > frames_of(shot.asset_id),
                        credit=context_credit(shot.handle, language)
                        if shot.asset_id in context_assets
                        else shot.handle,
                    )
                )
    for index, (phrase, lead, (start, end)) in enumerate(
        zip(spoken, leads, phrase_windows, strict=True)
    ):
        # A card with no base under it is the picture: a held phrase keeps it on screen.
        held, first = lead != index, spoken[lead]
        full = not first.base and (not held or first.overlay in cards)
        card = cards.get(phrase.overlay) if phrase.overlay else None
        if card is not None:
            placed_cards.append(
                PlannedCard(
                    from_frame=start,
                    duration=end - start,
                    asset_id=card.asset_id,
                    item_id=card.item_id,
                    full=full,
                )
            )
        elif held and full:
            last = placed_cards[-1]
            placed_cards[-1] = replace(last, duration=end - last.from_frame)
    return BeatAssignment(
        beat=beat,
        shots=placed,
        cards=placed_cards,
        phrase_starts=starts,
    )
