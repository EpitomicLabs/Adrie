"""Pictures of the people a story names, on a track of their own (spec 2026-12-31 person
cut-outs). A person enters on the frame their name starts and leaves with the shot. The clips
belong to no beat, so the cut, the style and the edited-beat check do not see them."""

from __future__ import annotations

import logging
import re
from collections.abc import Sequence
from typing import Any

from adrie_control_plane.assembly.narration_timeline import NARRATION_PREFIX, VoicedBeat
from adrie_control_plane.domain.edit_document_v2 import (
    AssetRef,
    EditDocumentV2,
    MoveKeyframe,
    Position,
    TimelineCaptionClip,
    TimelineTextClip,
    TimelineTrack,
    TimelineVideoClip,
)
from adrie_control_plane.domain.people import PersonPicture, mentions

logger = logging.getLogger(__name__)
PERSON_CLIP = re.compile(r"clip_person_([a-z]+)_\d+")
TRACK = "track_people"
#: Measured on the reference frame by frame, then a slow push until the shot ends.
POP = (0.85, 1.01, 1.03, 0.90, 0.94, 0.98, 1.00)
PUSH = 1.02
#: A person seen for less than this is a flash.
LEAST_FRAMES = 30
#: The person's height in their 1080x1920 picture, whose middle is the person's middle.
HEIGHT = 590
LEAST_HEIGHT = 380
#: The foot lies over the upper edge of the video, which moves while the video zooms.
OVERLAP = 28
#: Where a person may start: nearer the edge the platform's own header covers them.
TOP = 60
#: The first and the second person of a shot.
SIDES = (0.22, -0.2)
#: Words that lie in the lower part of the picture.
_LOW_TEXT = frozenset({"credit", "source", "title_lower"})


def without_people(document: EditDocumentV2) -> EditDocumentV2:
    """The draft as it was before anybody was added."""
    gone = {c.clip_id for c in document.clips if PERSON_CLIP.fullmatch(c.clip_id)}
    # The operator may have deleted every person, which leaves their track.
    if not gone and all(t.track_id != TRACK or t.clip_ids for t in document.tracks):
        return document
    clips = [c for c in document.clips if c.clip_id not in gone]
    used = {getattr(c, "asset_id", None) for c in clips}
    unused = {c.asset_id for c in document.clips if c.clip_id in gone} - used  # type: ignore[union-attr]
    tracks = [
        t.model_copy(update={"clip_ids": [i for i in t.clip_ids if i not in gone]})
        for t in document.tracks
    ]
    return document.model_copy(
        update={
            "clips": clips,
            "tracks": _numbered([t for t in tracks if t.track_id != TRACK or t.clip_ids]),
            "asset_refs": [a for a in document.asset_refs if a.asset_id not in unused],
        }
    )


def with_people(
    document: EditDocumentV2,
    before: EditDocumentV2,
    pictures: Sequence[PersonPicture],
    everyone: Sequence[str],
    voiced: Sequence[VoicedBeat],
    *,
    placing: bool,
) -> EditDocumentV2:
    """`document`, narrated without people, with the people its voices name. A beat whose voice
    did not change keeps the people of `before` as the operator left them, unless `placing`."""
    voices = _voices(document)
    old_voices = _voices(before)
    clips: list[TimelineVideoClip] = []
    anew = []
    for voice in voiced:
        now, then = voices.get(voice.beat), old_voices.get(voice.beat)
        if now is None:
            continue
        if placing or then is None or then.asset_id != now.asset_id:
            anew.append((voice, now.from_frame))
            continue
        shift = now.from_frame - then.from_frame
        for clip in before.clips:
            match = PERSON_CLIP.fullmatch(clip.clip_id)
            if match and match[1] == voice.beat and isinstance(clip, TimelineVideoClip):
                start = max(0, clip.from_frame + shift)
                if clip.duration_in_frames + start <= document.canvas.duration_in_frames:
                    clips.append(clip.model_copy(update={"from_frame": start}))
    room = _Room(document)
    for voice, start in anew:
        clips += _placed(voice, start, room, pictures, everyone, clips)
    if not clips:
        return document
    # Shots are laid end to end, so a person the operator moved between them has no place there.
    tracks = {t.track_id for t in document.tracks if t.kind != "main_video"}
    clips = [c if c.track_id in tracks else c.model_copy(update={"track_id": TRACK}) for c in clips]
    known = {a.asset_id: a for a in [*before.asset_refs, *(p.asset for p in pictures)]}
    have = {a.asset_id for a in document.asset_refs}
    added = list(dict.fromkeys(c.asset_id for c in clips if c.asset_id not in have))
    return document.model_copy(
        update={
            "clips": [*document.clips, *clips],
            "tracks": _with_track(document, before, clips),
            "asset_refs": [*document.asset_refs, *(known[i] for i in added)],
        }
    )


def _voices(document: EditDocumentV2) -> dict[str, Any]:
    return {
        c.clip_id.removeprefix(NARRATION_PREFIX): c
        for c in document.clips
        if c.clip_id.startswith(NARRATION_PREFIX)
    }


def _placed(
    voice: VoicedBeat,
    start: int,
    room: _Room,
    pictures: Sequence[PersonPicture],
    everyone: Sequence[str],
    there: Sequence[TimelineVideoClip],
) -> list[TimelineVideoClip]:
    """Everybody this beat names, once each, at the first mention with a free place."""
    words = [word.text for word in voice.words]
    said = sorted(
        (start + round(voice.words[i].start_seconds * room.fps), order)
        for order, picture in enumerate(pictures)
        for i in mentions(picture.name, everyone, words)
    )
    found: list[TimelineVideoClip] = []
    shown: set[int] = set()
    for frame, order in said:
        if order in shown or (spot := room.at(frame)) is None:
            continue
        end, bottom, height = spot
        beside = [c for c in [*there, *found] if c.from_frame < end and frame < c.end_frame]
        if len(beside) >= len(SIDES):
            continue
        shown.add(order)
        taken = {c.position.x for c in beside if c.position is not None}
        side = SIDES[0] if SIDES[1] in taken else SIDES[1]
        scale = height / HEIGHT
        length = end - frame
        found.append(
            TimelineVideoClip(
                kind="video",
                clip_id=f"clip_person_{voice.beat}_{len(found)}",
                track_id=TRACK,
                from_frame=frame,
                duration_in_frames=length,
                ownership="ai_managed",
                asset_id=pictures[order].asset.asset_id,
                fit="contain",
                position=Position(
                    x=side if beside else 0.0,
                    y=(bottom - height / 2) / room.height - 0.5,
                    scale=scale,
                ),
                moves=[
                    *(MoveKeyframe(frame=i, scale=s, ease="linear") for i, s in enumerate(POP)),
                    MoveKeyframe(frame=length - 1, scale=PUSH, ease="linear"),
                ],
            )
        )
        for clip in beside:
            if clip in found and clip.position is not None and clip.position.x == 0.0:
                clip.position = clip.position.model_copy(update={"x": SIDES[0]})
    return found


class _Room:
    """Where the upper third of the frame is free: over a wide picture on its blurred copy."""

    def __init__(self, document: EditDocumentV2) -> None:
        self.fps = document.canvas.fps
        self.width, self.height = document.canvas.width, document.canvas.height
        self._total = document.canvas.duration_in_frames
        self._assets: dict[str, AssetRef] = {a.asset_id: a for a in document.asset_refs}
        tracks = {t.track_id: t for t in document.tracks}
        shown = [c for c in document.clips if not c.hidden and not tracks[c.track_id].hidden]
        self._pictures = sorted(
            (c for c in shown if isinstance(c, TimelineVideoClip)),
            key=lambda c: (
                tracks[c.track_id].order,
                tracks[c.track_id].clip_ids.index(c.clip_id),
            ),
        )
        self._words = [
            c
            for c in shown
            if (isinstance(c, TimelineTextClip) and c.style_slot not in _LOW_TEXT)
            or (isinstance(c, TimelineCaptionClip) and c.style_slot == "title_build")
        ]
        self._cuts = sorted({e for c in self._pictures for e in (c.from_frame, c.end_frame)})
        self._edges = sorted({*self._cuts, *(w.from_frame for w in self._words)})

    def at(self, start: int) -> tuple[int, int, int] | None:
        """(end, foot, height) for a person who enters at `start`; None without a free place."""
        edge = self._edge(start)
        if edge is None:
            return None
        end = next((cut for cut in self._cuts if cut >= start + LEAST_FRAMES), self._total)
        for change in self._edges:
            if start < change < end and self._edge(change) != edge:
                end = change
                break
        if end - start < LEAST_FRAMES:
            return None
        foot = edge + OVERLAP
        height = min(HEIGHT, foot - TOP)
        return (end, foot, height) if height >= LEAST_HEIGHT else None

    def _edge(self, frame: int) -> int | None:
        """The upper edge of the picture on top at this frame, when only its blur is above it."""
        if any(w.from_frame <= frame < w.end_frame for w in self._words):
            return None
        top = next(
            (c for c in reversed(self._pictures) if c.from_frame <= frame < c.end_frame), None
        )
        if (
            top is None
            or top.position is not None
            or top.fit != "contain"
            or top.background != "blur_fill"
        ):
            return None
        asset = self._assets[top.asset_id]
        if not asset.width or not asset.height:
            return None
        width, height = float(asset.width), float(asset.height)
        if top.crop is not None:
            width, height = width * top.crop.width, height * top.crop.height
        shown = height * min(self.width / width, self.height / height)
        return round((self.height - shown) / 2)


def _numbered(tracks: Sequence[TimelineTrack]) -> list[TimelineTrack]:
    return [
        t if t.order == order else t.model_copy(update={"order": order})
        for order, t in enumerate(sorted(tracks, key=lambda t: t.order))
    ]


def _with_track(
    document: EditDocumentV2, before: EditDocumentV2, clips: Sequence[TimelineVideoClip]
) -> list[TimelineTrack]:
    """The people's own track right above the last picture track; a clip the operator moved to
    another track stays on it."""
    tracks = sorted(document.tracks, key=lambda t: t.order)
    there = any(t.track_id == TRACK for t in tracks)
    if not there and any(c.track_id == TRACK for c in clips):
        old = next((t for t in before.tracks if t.track_id == TRACK), None)
        above = max(i for i, t in enumerate(tracks) if t.kind in ("main_video", "b_roll")) + 1
        track = TimelineTrack(track_id=TRACK, kind="b_roll", label="People", order=above)
        if old is not None:
            track = old.model_copy(update={"clip_ids": []})
        tracks.insert(above, track)
    return [
        track.model_copy(
            update={
                "order": order,
                "clip_ids": [
                    *track.clip_ids,
                    *(c.clip_id for c in clips if c.track_id == track.track_id),
                ],
            }
        )
        for order, track in enumerate(tracks)
    ]
