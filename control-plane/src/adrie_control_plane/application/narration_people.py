"""The people of a story: whose faces are offered, and the picture made of a chosen one (spec
2026-12-31 person cut-outs). The faces come from the draft's own files, never from outside."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable, Sequence
from pathlib import Path
from typing import Any

from adrie_control_plane.domain.edit_document_v2 import AssetRef
from adrie_control_plane.domain.people import (
    PeopleRecord,
    PersonPicture,
    StoredFace,
    may_be_shown,
)
from adrie_control_plane.domain.studio_imports import (
    MaterialFigure,
    StudioMaterial,
    StudioMaterials,
    context_assets,
)

logger = logging.getLogger(__name__)
Fetch = Callable[[str, str, Path], Awaitable[tuple[Path, AssetRef] | None]]
#: The roles whose pictures show the story's own people, in the order they are read. Cards show
#: commenters, and a person's own profile shows whatever they like.
_ROLES = ("main", "main_footage", "creator_footage", "footage", "creator_photo", "slide")
#: About one second of work for ten seconds of video on the server, measured 2026-12-31.
MAX_FILES = 16
CLIP_SECONDS = 60.0


def people_of(figures: Sequence[MaterialFigure]) -> tuple[list[str], list[str]]:
    """The people a story may show, and every other name in it."""
    never = {
        f.name.casefold()
        for f in figures
        if f.type != "person" or not may_be_shown(f.role, f.description)
    }
    listed = list(dict.fromkeys(f.name for f in figures))
    return (
        [name for name in listed if name.casefold() not in never],
        [name for name in listed if name.casefold() in never],
    )


def story_files(materials: StudioMaterials) -> list[StudioMaterial]:
    """The videos and photos to look for faces in, each file once."""
    other = context_assets(materials)
    files: dict[str, StudioMaterial] = {}
    for role in _ROLES:
        for item in materials.items:
            if item.role == role and item.asset_id and item.asset_id not in other:
                files.setdefault(item.asset_id, item)
    return list(files.values())[:MAX_FILES]


async def read_faces(
    project_id: str,
    files: Sequence[StudioMaterial],
    fetch: Fetch,
    reader: Any,
    directory: Path,
    wanted: Callable[[], Awaitable[bool]],
) -> list[StoredFace]:
    """The faces of the story, most seen first. A file that cannot be read is left out, and
    nothing more is read once nobody waits for it."""
    from adrie_control_plane.footage.faces import MAIN_SECONDS
    from adrie_control_plane.footage.people import SeenIn, faces_of_story

    seen = []
    for item in files:
        if not await wanted():
            break
        still = item.media_kind == "image"
        try:
            found = await fetch(project_id, item.asset_id or "", directory)
            if found is None:
                continue
            path = found[0]
            if still:
                _, faces = await asyncio.to_thread(reader.frame, path, 0.0)
            else:
                seconds = MAIN_SECONDS if item.role == "main" else CLIP_SECONDS
                faces = await asyncio.to_thread(reader.faces, path, 0.0, seconds)
        except Exception as error:
            logger.warning("faces of one file unavailable: %s", type(error).__name__)
            continue
        seen.append(SeenIn(item.asset_id or "", faces, still))
    return await asyncio.to_thread(faces_of_story, seen)


async def make_pictures(
    project_id: str,
    record: PeopleRecord,
    fetch: Fetch,
    reader: Any,
    cutter: Any,
    store: Callable[[str, bytes, str], Awaitable[AssetRef]],
    directory: Path,
) -> list[PersonPicture]:
    """One picture for each name with a chosen face. In every frame the face is compared with
    that person again: the right person, or nobody."""
    faces = {face.face_id: face for face in record.faces or []}
    paths: dict[str, Path | None] = {}
    pictures = []
    for name, face_id in record.chosen.items():
        try:
            sittings = []
            for frame in faces[face_id].frames:
                if frame.asset_id not in paths:
                    found = await fetch(project_id, frame.asset_id, directory)
                    paths[frame.asset_id] = found[0] if found else None
                path = paths[frame.asset_id]
                if path is not None:
                    sitting = await asyncio.to_thread(
                        _sitting, reader, path, frame.at, faces[face_id].template
                    )
                    sittings += [sitting] if sitting else []
            made = await asyncio.to_thread(cutter.picture, sittings)
            if made is None:
                logger.info("no clean picture of one named person")
                continue
            asset = await store(project_id, made.png, "image/png")
        except Exception as error:
            logger.warning("picture of one named person failed: %s", type(error).__name__)
            continue
        pictures.append(PersonPicture(name=name, asset=asset, framed=made.framed))
    return pictures


def _sitting(reader: Any, path: Path, at: float, template: str) -> Any | None:
    from adrie_control_plane.footage.adapters.person_cutter import Sitting
    from adrie_control_plane.footage.faces import decode_template
    from adrie_control_plane.footage.people import is_person

    kept = decode_template(template)
    image, faces = reader.frame(path, at)
    them = [face for face in faces if is_person(kept, face.embedding)]
    # Two matches in one frame leave it open who is who.
    if image is None or len(them) != 1:
        return None
    return Sitting(image, them[0].box, [face.box for face in faces if face is not them[0]])
