"""The planner (spec 2026-11-13, 5): a draft's plan, built once and kept.

For each voiced beat the narration is split into phrases. A beat whose words are unchanged keeps
its stored picks without a call. Otherwise the draft's candidates are gathered (the timeline's
videos, the Materials' footage and cards), each video is cut into shots (cached by checksum), the
main video's speech is matched to phrases (soundbites, free), and one model call answers the rest.
Any failure gives no plan, and the narration falls back to the phrase-start rhythm.
"""

from __future__ import annotations

import asyncio
import logging
import tempfile
from collections.abc import Awaitable, Callable, Sequence
from collections.abc import Set as AbstractSet
from functools import partial
from pathlib import Path
from typing import Any

from adrie_control_plane.assembly.adapters.planner_model import (
    PhraseAnswer,
    PhraseAsk,
    PlannerUnavailable,
)
from adrie_control_plane.assembly.planner_shots import (
    GRID,
    MIN_SHOT,
    Sheet,
    card_sheet,
    contact_sheets,
    detect_shots,
    keyframes,
)
from adrie_control_plane.domain.edit_document_v2 import AssetRef, EditDocumentV2, TimelineVideoClip
from adrie_control_plane.domain.narration import BEAT_ORDER, TranscriptSegment
from adrie_control_plane.domain.planner import (
    MAX_PHRASE_SECONDS,
    MIN_PHRASE_SECONDS,
    BeatPlan,
    DraftPlan,
    PlanCard,
    PlanPhrase,
    PlanShot,
    reuse_picks,
    shot_speech,
    soundbite,
    split_phrases,
    words_key,
)
from adrie_control_plane.domain.studio_imports import (
    FOOTAGE_ROLES,
    SKIPPED_SLIDE_TITLES,
    StudioMaterials,
    context_assets,
)
from adrie_control_plane.footage.faces import (
    MAIN_SECONDS,
    group_faces,
    template,
    who_is_on_screen,
)
from adrie_control_plane.footage.reposts import credit_label

logger = logging.getLogger(__name__)

CARD_ROLES = ("post_card", "comment_card")
PHOTO_SECONDS = 10.0  # a still fills any phrase
HOLD_TIMEOUT_SECONDS = 25.0  # the hold question's own time: it never costs a plan already made
FetchAsset = Callable[[str, str, Path], Awaitable[tuple[Path, AssetRef] | None]]
#: (project, document, item, directory): a photo of the post as a project asset, with its file.
FetchPhoto = Callable[[str, str, str, Path], Awaitable[tuple[Path, AssetRef] | None]]


class Planner:
    def __init__(
        self,
        store: Any,
        fetch_asset: FetchAsset,
        model: Any | None,
        ffmpeg: str,
        ffprobe: str,
        *,
        detect: Callable[..., Awaitable[list[tuple[float, float]]]] = detect_shots,
        frames: Callable[..., Awaitable[list[Path]]] = keyframes,
        faces: Any | None = None,
        people: Callable[[str, str], Awaitable[list[str]]] | None = None,
        photo: FetchPhoto | None = None,
        holder: Any | None = None,
    ) -> None:
        self._store = store
        self._fetch = fetch_asset
        self._model = model
        self._ffmpeg = ffmpeg
        self._ffprobe = ffprobe
        self._detect = detect
        self._frames = frames
        self._faces = faces  # a FaceReader; with `people`, the planner learns who is on screen
        self._people = people
        self._photo = photo
        self._holder = holder  # a HoldModel: which phrases keep the picture before them

    async def plan(
        self,
        project_id: str,
        document_id: str,
        document: EditDocumentV2,
        materials: StudioMaterials,
        voices: Sequence[Any],
        band: tuple[float, float] = (MIN_PHRASE_SECONDS, MAX_PHRASE_SECONDS),
        skill_notes: str = "",
        main_from: float = 0.0,
    ) -> DraftPlan | None:
        """The draft's plan, stored before it is returned; None when it cannot be made. `band` is
        the style's phrase lengths (spec 2026-11-17); `skill_notes` the workspace's planner
        skills (spec 2026-11-29). A reused beat keeps its picks: notes reach fresh beats.
        `main_from` is where the main video starts, past a title of its own."""
        try:
            return await self._plan(
                project_id, document_id, document, materials, voices, band, skill_notes, main_from
            )
        except Exception as error:
            logger.warning(
                "planner unavailable; cutting on phrases only error=%s", type(error).__name__
            )
            return None

    async def hold(self, document_id: str, plan: DraftPlan) -> DraftPlan:
        """The plan with the phrases marked that keep the picture before them (spec 2026-12-30),
        stored; without an answer in time, the plan as it is, asked again at the next write."""
        if self._holder is None or all(beat.holds for beat in plan.beats):
            return plan
        plan = plan.model_copy(update={"shots": _with_takes(plan.shots)})
        try:
            async with asyncio.timeout(HOLD_TIMEOUT_SECONDS):
                held = await self._with_holds(plan)
                await self._store.set_plan(document_id, held)
                return held
        except Exception as error:
            logger.warning("hold model unavailable; no new holds error=%s", type(error).__name__)
            return plan

    async def _with_holds(self, plan: DraftPlan) -> DraftPlan:
        """The whole narration is asked about; a beat answered before keeps its answer, since its
        pictures were cut from it."""
        parts = [(beat.beat, [phrase.text for phrase in beat.phrases]) for beat in plan.beats]
        answers = await self._holder.ask(parts)  # type: ignore[union-attr]
        beats = [
            beat
            if beat.holds
            else beat.model_copy(
                update={
                    "phrases": [
                        phrase.model_copy(update={"hold": hold})
                        for phrase, hold in zip(beat.phrases, answer, strict=True)
                    ],
                    "holds": True,
                }
            )
            for beat, answer in zip(plan.beats, answers, strict=True)
        ]
        logger.info("planner holds phrases=%d", sum(map(sum, answers)))
        return plan.model_copy(update={"beats": beats})

    async def _plan(
        self,
        project_id: str,
        document_id: str,
        document: EditDocumentV2,
        materials: StudioMaterials,
        voices: Sequence[Any],
        band: tuple[float, float] = (MIN_PHRASE_SECONDS, MAX_PHRASE_SECONDS),
        skill_notes: str = "",
        main_from: float = 0.0,
    ) -> DraftPlan:
        stored = await self._store.get_plan(document_id)
        context = context_assets(materials)
        if stored and context:
            stored = _restrict_context(stored, context)
        kept = {beat.beat: beat for beat in stored.beats} if stored else {}
        if stored is not None and stored.model is None and self._model is not None:
            # Made while no model answered (busy, or before a key): ask again now one may.
            kept = {}
        reused: dict[str, BeatPlan] = {}
        fresh: list[Any] = []
        for voice in voices:
            key = words_key(voice.words)
            ranges = split_phrases(voice.words, *band)
            old = kept.get(voice.beat)
            if old is not None and old.words_key == key:
                phrases = reuse_picks(old, ranges, voice.words)
                reused[voice.beat] = BeatPlan(
                    beat=voice.beat, words_key=key, phrases=phrases, holds=old.holds
                )
            else:
                fresh.append(voice)
        # A beat the caller left out (hand-edited, not re-cut) keeps what was stored for it.
        spoken = {voice.beat for voice in voices}
        carried = [beat for beat in (stored.beats if stored else []) if beat.beat not in spoken]
        if stored is not None and not fresh:
            plan = stored.model_copy(
                update={"beats": _ordered([*carried, *(reused[v.beat] for v in voices)])}
            )
            logger.info("planner reused the stored plan beats=%d", len(reused))
            await self._store.set_plan(document_id, plan)
            return plan

        with tempfile.TemporaryDirectory() as work:
            directory = Path(work)
            shots, cards, assets, files, sources = await self._candidates(
                project_id,
                document_id,
                document,
                materials,
                directory,
                stored if reused or carried else None,
                omit_context=not any(v.beat == "footage" for v in fresh)
                and not any(b.beat == "footage" for b in [*carried, *reused.values()]),
                main_from=main_from,
            )
            mains = [shot for shot in shots if shot.source == "main"]
            beats: dict[str, BeatPlan] = dict(reused)
            asks: list[tuple[str, PlanPhrase]] = []
            number = 0
            for voice in fresh:
                phrases = []
                for first, last in split_phrases(voice.words, *band):
                    number += 1
                    text = " ".join(word.text for word in voice.words[first : last + 1])
                    heard = soundbite(text, mains)
                    phrase = PlanPhrase(
                        phrase_id=f"P{number}",
                        first_word=first,
                        last_word=last,
                        text=text,
                        base=heard,
                        soundbite=bool(heard),
                    )
                    phrases.append(phrase)
                    asks.append((voice.beat, phrase))
                beats[voice.beat] = BeatPlan(
                    beat=voice.beat, words_key=words_key(voice.words), phrases=phrases
                )
            restricted = [s.shot_id for s in shots if s.asset_id in context]
            if restricted:
                allowed = [p.phrase_id for beat, p in asks if beat == "footage"]
                sources.append(
                    f"Separate incident shots {', '.join(restricted)}: allowed phrases only: "
                    f"{', '.join(allowed) or 'none'}."
                )
            answers, model_used = await self._ask(
                shots, cards, files, sources, voices, asks, directory, skill_notes,
                on_screen=partial(self._on_screen, project_id, document_id, shots, files=files),
            )  # fmt: skip
        # Answers belong to this call's phrases only; a reused beat keeps its picks, less any
        # shot or card the draft no longer has (final review, 2026-11-13).
        by_id = {answer.phrase_id: answer for answer in answers}
        fresh_beats = {voice.beat for voice in fresh}
        shot_ids = {shot.shot_id for shot in shots}
        footage_ids = {shot.shot_id for shot in shots if shot.source == "footage"}
        card_ids = {card.card_id for card in cards}
        beats = {
            name: beat.model_copy(
                update={
                    "phrases": [
                        _merged(p, by_id.get(p.phrase_id), footage_ids)
                        if name in fresh_beats
                        else p.model_copy(
                            update={
                                "base": [x for x in p.base if x in shot_ids],
                                "overlay": p.overlay if p.overlay in card_ids else None,
                            }
                        )
                        for p in beat.phrases
                    ]
                }
            )
            for name, beat in beats.items()
        }
        plan = DraftPlan(
            model=model_used,
            shots=shots,
            cards=cards,
            beats=_ordered([*carried, *(beats[v.beat] for v in voices if v.beat in beats)]),
            assets=assets,
        )
        plan = _restrict_context(plan, context)
        await self._store.set_plan(document_id, plan)
        logger.info(
            "planner planned phrases=%d soundbites=%d model=%s",
            len(asks),
            sum(p.soundbite for _, p in asks),
            model_used,
        )
        return plan

    async def _candidates(
        self,
        project_id: str,
        document_id: str,
        document: EditDocumentV2,
        materials: StudioMaterials,
        directory: Path,
        previous: DraftPlan | None = None,
        omit_context: bool = False,
        main_from: float = 0.0,
    ) -> tuple[list[PlanShot], list[PlanCard], list[AssetRef], dict[str, Path], list[str]]:
        """The draft's shots and cards. With `previous` (a partial re-plan), a shot or card the
        stored plan already named keeps its id, so the reused beats' picks still point at it."""
        old_shots = {
            (s.asset_id, round(s.start_seconds, 3), round(s.end_seconds, 3)): s.shot_id
            for s in (previous.shots if previous else [])
        }
        old_cards = {c.asset_id: c.card_id for c in (previous.cards if previous else [])}
        taken_ids = set(old_shots.values()) | set(old_cards.values())

        def new_id(prefix: str) -> str:
            number = 1
            while f"{prefix}{number}" in taken_ids:
                number += 1
            taken_ids.add(f"{prefix}{number}")
            return f"{prefix}{number}"

        main_tracks = {t.track_id for t in document.tracks if t.kind == "main_video"}
        videos = [c for c in document.clips if isinstance(c, TimelineVideoClip)]
        main = next((c.asset_id for c in videos if c.track_id in main_tracks), None)
        handles = {
            i.asset_id: credit_label(i.platform, i.owner_handle)
            for i in materials.items
            if i.asset_id
        }
        footage: list[str] = [
            i.asset_id for i in materials.items if i.role in FOOTAGE_ROLES and i.asset_id
        ]
        # What each footage source says, in its own seconds, and where its clip starts there
        # (spec 2026-11-15, 9.6).
        talk = {
            i.asset_id: (
                [TranscriptSegment.model_validate(line.model_dump()) for line in i.said],
                i.clip_start or 0.0,
            )
            for i in materials.items
            if i.role in FOOTAGE_ROLES and i.asset_id and i.said
        }
        # What each footage clip is about, so the planner can cut to it (spec 2026-11-26, 4.1).
        topics = {
            i.asset_id: _topic(i.caption, i.description, i.query)
            for i in materials.items
            if i.role in FOOTAGE_ROLES and i.asset_id
        }
        footage += [
            c.asset_id
            for c in videos
            if c.track_id not in main_tracks
            and c.position is None
            and c.source_role in FOOTAGE_ROLES
        ]
        card_items: list[tuple[str, str, str]] = [
            (i.asset_id, i.item_id, i.role)
            for i in materials.items
            if i.role in CARD_ROLES and i.asset_id
        ]
        card_items += [
            (c.asset_id, c.clip_id.removeprefix("clip_"), c.source_role)
            for c in videos
            if c.position is not None and c.source_role in CARD_ROLES
        ]
        transcript = await self._store.get_transcript(document_id)
        shots: list[PlanShot] = []
        labels: dict[str, str] = {}  # shot id -> its video's label, for the speech block
        assets: list[AssetRef] = []
        files: dict[str, Path] = {}
        sources: list[str] = ["SOURCES:"]
        seen: set[str] = set()
        context = context_assets(materials)
        ordered = [("main", main)] if main and main not in context else []
        ordered += [
            ("footage", asset_id)
            for asset_id in footage
            if not omit_context or asset_id not in context
        ]
        for kind, asset_id in ordered:
            if asset_id in seen:
                continue
            seen.add(asset_id)
            fetched = await self._fetch(project_id, asset_id, directory)
            if fetched is None or fetched[1].kind != "video":
                continue
            path, ref = fetched
            assets.append(ref)
            spans = await self._store.get_shots(ref.checksum) if ref.checksum else None
            if spans is None:
                spans = await self._detect(path, self._ffmpeg, self._ffprobe)
                if ref.checksum:
                    await self._store.put_shots(ref.checksum, spans)
            label = "MAIN" if kind == "main" else f"F{sum(k.startswith('F') for k in files) + 1}"
            files[label] = path
            handle = handles.get(asset_id) if kind == "footage" else None
            topic = topics.get(asset_id) if kind == "footage" else None
            sources.append(
                f"- {label}: {kind} video"
                + (" (separate incident, footage beat only)" if asset_id in context else "")
                + (f", from {handle}" if handle else "")
                + (f" — {topic}" if topic else "")
            )
            for start, end in spans:
                if kind == "main" and start < main_from:
                    start = main_from
                    if end - start < MIN_SHOT:
                        continue
                key = (asset_id, round(start, 3), round(end, 3))
                shots.append(
                    PlanShot(
                        shot_id=old_shots.get(key) or new_id("S"),
                        asset_id=asset_id,
                        source=kind,  # type: ignore[arg-type]
                        start_seconds=start,
                        end_seconds=end,
                        said=self._said(kind, asset_id, start, end, transcript, talk),
                        handle=handle,
                    )
                )
                labels[shots[-1].shot_id] = label
        photos: list[PlanShot] = []
        for item in materials.items if self._photo is not None and main else []:
            # A cover or a closing card repeats the headline; a photo already on the timeline
            # is no candidate either.
            # The poster's photos of the event tell the story too, wherever they fit.
            own_slide = (
                item.role == "slide"
                and item.disposition == "excluded"
                and item.label not in SKIPPED_SLIDE_TITLES
            )
            if (
                not (own_slide or item.role == "creator_photo")
                or item.media_kind != "image"
                or len(photos) == GRID * GRID
            ):
                continue
            try:
                fetched = await self._photo(project_id, document_id, item.item_id, directory)  # type: ignore[misc]
            except Exception as error:  # a photo is a bonus: the draft is planned without it
                logger.warning("post photo unavailable error=%s", type(error).__name__)
                continue
            if fetched is None or fetched[1].asset_id in seen:
                continue
            path, ref = fetched
            seen.add(ref.asset_id)
            assets.append(ref)
            shot_id = old_shots.get((ref.asset_id, 0.0, PHOTO_SECONDS)) or new_id("S")
            photos.append(
                PlanShot(
                    shot_id=shot_id,
                    asset_id=ref.asset_id,
                    source="photo",
                    start_seconds=0.0,
                    end_seconds=PHOTO_SECONDS,
                    handle=credit_label(item.platform, item.owner_handle)
                    if item.role == "creator_photo"
                    else None,
                )
            )
            files[f"P:{shot_id}"] = path
            shows = " ".join((item.description or item.caption or "").split())[:140]
            text = " ".join((item.ocr_text or "").split())[:160]
            if len(photos) == 1:
                sources.append("- PHOTOS: still pictures from the post itself")
            sources.append(
                f"  {shot_id}: shows {shows or 'a photo'}"
                + (f"; text on it: {text}" if text else "")
                + ("; from the poster's other post" if item.role == "creator_photo" else "")
            )
        cards: list[PlanCard] = []
        for asset_id, item_id, role in card_items:
            if asset_id in seen:
                continue
            seen.add(asset_id)
            fetched = await self._fetch(project_id, asset_id, directory)
            if fetched is None or fetched[1].kind != "image":
                continue
            card_id = old_cards.get(asset_id) or new_id("C")
            cards.append(PlanCard(card_id=card_id, asset_id=asset_id, item_id=item_id, kind=role))  # type: ignore[arg-type]
            assets.append(fetched[1])
            files[card_id] = fetched[0]
        if cards:
            sources.append(
                "- CARDS: " + ", ".join(f"{c.card_id} = {c.kind.replace('_', ' ')}" for c in cards)
            )
        said = [f"- {s.shot_id} ({labels[s.shot_id]}): {s.said}" for s in shots if s.said]
        if said:
            sources += ["", "WHAT EACH VIDEO SAYS DURING EACH SHOT:", *said]
        return [*shots, *photos], cards, assets, files, sources

    async def _on_screen(
        self,
        project_id: str,
        document_id: str,
        shots: Sequence[PlanShot],
        labels: dict[str, str],
        files: dict[str, Path],
    ) -> list[str]:
        """Who is on screen in each shot (spec 2026-11-17, 6): the main's two longest face groups,
        named by the run's card. Any gap leaves the block out; never a failure."""
        if self._faces is None or self._people is None or "MAIN" not in files:
            return []
        try:
            people = (await self._people(project_id, document_id))[:2]
            if not people:
                return []
            main = await asyncio.to_thread(self._faces.faces, files["MAIN"], 0.0, MAIN_SECONDS)
            groups = group_faces(main)
            named = [(name, template(group)) for name, group in zip(people, groups, strict=False)]
            if not named:
                return []
            read: dict[str, list[Any]] = {"MAIN": main}
            lines = []
            for shot in (s for s in shots if s.shot_id in labels):  # a photo has no label
                label = labels[shot.shot_id]
                if label not in read:
                    read[label] = await asyncio.to_thread(self._faces.faces, files[label])
                who = who_is_on_screen(named, read[label], shot.start_seconds, shot.end_seconds)
                if who is not None:
                    lines.append(f"- {shot.shot_id} ({label}): {', '.join(who) or 'other people'}")
        except Exception as error:  # the faces are a hint: a planner without them still plans
            logger.warning("planner faces unavailable: %s", type(error).__name__)
            return []
        return ["", "WHO IS ON SCREEN IN EACH SHOT:", *lines] if lines else []

    @staticmethod
    def _said(
        kind: str,
        asset_id: str,
        start: float,
        end: float,
        transcript: Sequence[TranscriptSegment],
        talk: dict[str, tuple[list[TranscriptSegment], float]],
    ) -> str:
        if kind == "main":
            return shot_speech(transcript, start, end)
        lines, offset = talk.get(asset_id, ([], 0.0))
        return shot_speech(lines, offset + start, offset + end)

    async def _ask(
        self,
        shots: list[PlanShot],
        cards: list[PlanCard],
        files: dict[str, Path],
        sources: list[str],
        voices: Sequence[Any],
        asks: list[tuple[str, PlanPhrase]],
        directory: Path,
        skill_notes: str = "",
        *,
        on_screen: Callable[..., Awaitable[list[str]]],
    ) -> tuple[list[PhraseAnswer], str | None]:
        if self._model is None or not asks:
            return [], None
        by_asset: dict[str, list[PlanShot]] = {}
        photos = [shot for shot in shots if shot.source == "photo"]
        for shot in shots:
            if shot.source != "photo":
                by_asset.setdefault(shot.asset_id, []).append(shot)
        labels = [label for label in files if not label.startswith(("C", "P:"))]
        groups = list(zip(labels, by_asset.values(), strict=False))

        async def pictures() -> list[Sheet]:
            made: list[Sheet] = []
            for label, group in groups:
                tiles_dir = directory / f"frames_{label}"
                tiles_dir.mkdir()
                spans = [(s.start_seconds, s.end_seconds) for s in group]
                frames = await self._frames(files[label], spans, self._ffmpeg, tiles_dir)
                made += contact_sheets(
                    label, list(zip([s.shot_id for s in group], frames, strict=True))
                )
            return made

        # Side by side: a long video's faces take as long as its pictures (2026-12-31).
        names = {shot.shot_id: label for label, group in groups for shot in group}
        sheets, who = await asyncio.gather(pictures(), on_screen(labels=names))
        sources = [*sources, *who]
        sheets += contact_sheets("PHOTOS", [(s.shot_id, files[f"P:{s.shot_id}"]) for s in photos])
        cards_jpeg = card_sheet([(c.card_id, files[c.card_id]) for c in cards])
        script = "\n".join(f"[{v.beat}] " + " ".join(word.text for word in v.words) for v in voices)
        try:
            answers = await self._model.ask(
                "\n".join(sources),
                sheets,
                cards_jpeg,
                script,
                [PhraseAsk(p.phrase_id, beat, p.text) for beat, p in asks],
                {s.shot_id for s in shots},
                {c.card_id for c in cards},
                # An older model fake takes no notes; only skills that exist are sent.
                **({"skill_notes": skill_notes} if skill_notes else {}),
                **({"photos": True} if photos else {}),
            )
        except PlannerUnavailable:
            logger.warning("planner model unavailable; soundbites only")
            return [], None
        return answers, self._model.model_used


def _with_takes(shots: Sequence[PlanShot]) -> list[PlanShot]:
    """Each shot with the take it is a piece of. `detect_shots` cuts a long take into equal
    pieces, so neighbours of one length are one take.
    ponytail: two real takes of exactly one length read as one; keep the takes when it matters."""
    takes: list[list[PlanShot]] = []
    for shot in shots:
        before = takes[-1][-1] if takes else None
        if (
            before is not None
            and before.asset_id == shot.asset_id
            and abs(before.end_seconds - shot.start_seconds) < 1e-6
            and abs(_length(before) - _length(shot)) < 1e-6
        ):
            takes[-1].append(shot)
        else:
            takes.append([shot])
    return [
        shot.model_copy(update={"take": (take[0].start_seconds, take[-1].end_seconds)})
        for take in takes
        for shot in take
    ]


def _length(shot: PlanShot) -> float:
    return shot.end_seconds - shot.start_seconds


def _restrict_context(plan: DraftPlan, context: set[str]) -> DraftPlan:
    """Check model picks, carried beats and the all-reused fast path alike."""
    if not context:
        return plan
    allowed = {s.shot_id for s in plan.shots if s.asset_id not in context}
    result = plan.model_copy(deep=True)
    for beat in result.beats:
        if beat.beat != "footage":
            for phrase in beat.phrases:
                phrase.base = [shot for shot in phrase.base if shot in allowed]
    return result


def _ordered(beats: list[BeatPlan]) -> list[BeatPlan]:
    return sorted(beats, key=lambda beat: BEAT_ORDER.index(beat.beat))


def _topic(caption: str | None, description: str | None, query: str | None) -> str:
    """A footage clip's caption and what the vision check saw; its search when neither."""
    topic = " ".join((caption or "").split())[:160]
    shows = " ".join((description or "").split())[:140]
    parts = [f"topic: {topic}" if topic else "", f"shows: {shows}" if shows else ""]
    if not topic and not shows:
        query = " ".join((query or "").split())[:160]
        parts = [f"topic: {query}" if query else ""]
    return "; ".join(part for part in parts if part)


def _merged(
    phrase: PlanPhrase, answer: PhraseAnswer | None, footage_ids: AbstractSet[str] = frozenset()
) -> PlanPhrase:
    """A soundbite keeps its main base unless the model chose a footage cutaway (spec
    2026-11-26, 4.2); the soundbite's shots stay behind it as the fallback when the cutaway is
    used up or too short. The model's card still sits on top."""
    if answer is None:
        return phrase
    update: dict[str, Any] = {"overlay": answer.overlay, "why": answer.why}
    if not phrase.soundbite:
        update["base"] = answer.base
    elif cutaway := [shot for shot in answer.base if shot in footage_ids]:
        update |= {"base": [*cutaway, *phrase.base], "soundbite": False}
    return phrase.model_copy(update=update)
