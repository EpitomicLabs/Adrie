"""From a story's materials to its faces, and from a chosen face to a picture (spec 2026-12-31)."""

from __future__ import annotations

import asyncio
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np

from adrie_control_plane.application.narration_people import (
    make_pictures,
    people_of,
    read_faces,
    story_files,
)
from adrie_control_plane.domain.edit_document_v2 import AssetRef
from adrie_control_plane.domain.people import FaceFrame, PeopleRecord, StoredFace
from adrie_control_plane.domain.studio_imports import (
    MaterialFigure,
    StudioMaterial,
    StudioMaterials,
)
from adrie_control_plane.footage.faces import EMBEDDING_DIM, Face, encode_template

run = asyncio.run


def _material(item_id: str, role: str, kind: str = "video", **more: Any) -> StudioMaterial:
    return StudioMaterial(
        item_id=item_id,
        role=role,  # type: ignore[arg-type]
        label=item_id,
        media_kind=kind,  # type: ignore[arg-type]
        disposition="attached",
        asset_id=more.pop("asset_id", f"asset_{item_id}"),
        **more,
    )


def _materials(*items: StudioMaterial, figures: Any = ()) -> StudioMaterials:
    return StudioMaterials(
        document_id="edoc_1", provenance_available=True, items=list(items), figures=list(figures)
    )


def _asset(asset_id: str) -> AssetRef:
    return AssetRef(
        asset_id=asset_id,
        project_id="project_001",
        kind="image",
        has_audio=False,
        validation_state="ready",
    )


def _vector(person: int) -> np.ndarray:
    vector = np.zeros(EMBEDDING_DIM, dtype=np.float32)
    vector[person] = 1.0
    return vector


def _face(person: int, second: int = 0) -> Face:
    return Face(
        second=second,
        embedding=_vector(person),
        crop=b"jpg",
        at=float(second),
        quality=1.0,
        box=(10.0 + person, 10.0, 50.0, 60.0),
    )


class Reader:
    """Each file shows the people its name lists: asset_01 holds the persons 0 and 1."""

    def __init__(self, shown: dict[str, list[int]]) -> None:
        self.shown = shown
        self.read: list[tuple[str, float | None]] = []

    def across(self, path: Path, most: int) -> tuple[list[Face], float]:
        self.read.append((path.stem, most))
        if path.stem == "asset_broken":
            raise RuntimeError("unreadable")
        faces = [_face(p, s) for s in range(4) for p in self.shown.get(path.stem, [])]
        return faces, 2.0 if path.stem == "asset_long" else 1.0

    def frame(self, path: Path, at: float) -> tuple[Any, list[Face]]:
        self.read.append((path.stem, at))
        return np.zeros((100, 100, 3), np.uint8), [_face(p) for p in self.shown.get(path.stem, [])]


async def _fetch(_p: str, asset_id: str, directory: Path) -> tuple[Path, AssetRef] | None:
    return None if asset_id == "asset_gone" else (directory / f"{asset_id}.bin", _asset(asset_id))


def test_accused_people_children_and_companies_are_kept_apart() -> None:
    def figure(name: str, role: str = "", kind: str = "person", about: str = "") -> MaterialFigure:
        return MaterialFigure(name=name, type=kind, role=role, description=about)

    names, blocked = people_of(
        [
            figure("Mira", "penyanyi"),
            figure("Bagas", "terduga pelaku"),
            figure("Tara", "korban", about="Siswi yang tewas."),
            figure("Maju Jaya", kind="organization"),
        ]
    )

    assert (names, blocked) == (["Mira"], ["Bagas", "Tara", "Maju Jaya"])


def test_a_name_listed_twice_is_kept_apart_when_either_entry_says_so() -> None:
    figures = [
        MaterialFigure(name="Bagas", type="person", role="warga"),
        MaterialFigure(name="bagas", type="person", role="terduga pelaku"),
        MaterialFigure(name="Mira", type="person", role="warga"),
        MaterialFigure(name="Mira", type="person", role="presenter"),
    ]

    names, blocked = people_of(figures)

    assert names == ["Mira"]
    assert set(blocked) == {"Bagas", "bagas"}


def test_the_main_video_is_read_first_and_cards_and_other_incidents_never() -> None:
    files = story_files(
        _materials(
            _material("clip", "footage"),
            _material("other", "footage", footage_role="context"),
            _material("slide", "slide", "image"),
            _material("comment", "comment_card", "image"),
            _material("main", "main"),
            _material("waiting", "footage", asset_id=None),
            _material("again", "main_footage", asset_id="asset_main"),
        )
    )

    assert [item.item_id for item in files] == ["main", "clip", "slide"]


def test_a_file_that_cannot_be_read_leaves_the_faces_of_the_others(tmp_path: Path) -> None:
    reader = Reader({"asset_main": [0, 1], "asset_slide": [2]})
    files = story_files(
        _materials(
            _material("main", "main"),
            _material("broken", "footage"),
            _material("gone", "footage"),
            _material("slide", "slide", "image"),
        )
    )

    async def wanted() -> bool:
        return True

    faces = run(read_faces("project_001", files, _fetch, reader, Cutter, tmp_path, wanted))

    assert [(face.face_id, face.seconds) for face in faces] == [(0, 4), (1, 4), (2, 1)]
    assert reader.read[0] == ("asset_main", 180.0)


def test_a_long_clip_is_looked_at_as_a_whole(tmp_path: Path) -> None:
    reader = Reader({"asset_main": [0], "asset_long": [1]})
    files = story_files(_materials(_material("main", "main"), _material("long", "footage")))

    async def wanted() -> bool:
        return True

    faces = run(read_faces("project_001", files, _fetch, reader, Cutter, tmp_path, wanted))

    assert reader.read[:2] == [("asset_main", 180), ("asset_long", 60)]
    assert [face.seconds for face in faces] == [8, 4]


def test_nothing_more_is_read_once_nobody_waits_for_it(tmp_path: Path) -> None:
    """The worker runs one activity at a time: after the approval the voice is next."""
    reader = Reader({"asset_main": [0], "asset_clip": [1]})
    files = story_files(_materials(_material("main", "main"), _material("clip", "footage")))
    answers = [True, False, False]

    async def wanted() -> bool:
        return answers.pop(0)

    run(read_faces("project_001", files, _fetch, reader, Cutter, tmp_path, wanted))

    assert [asset for asset, _ in reader.read] == ["asset_main"]


def test_the_card_offers_the_picture_itself_and_only_people_who_have_one(tmp_path: Path) -> None:
    """The operator approves what the video will show, not a face whose picture may fail."""

    class Second(Cutter):
        def picture(self, sittings: list[Any]) -> Any:
            self.asked.append(sittings)
            if sittings[0].face[0] == 10.0:
                return None
            return SimpleNamespace(png=b"PNG", framed=True, used=1, preview=lambda: b"small")

    async def wanted() -> bool:
        return True

    files = story_files(_materials(_material("main", "main")))
    reader = Reader({"asset_main": [0, 1]})

    faces = run(read_faces("project_001", files, _fetch, reader, Second, tmp_path, wanted))

    [offered] = faces
    assert offered.face_id == 1
    assert offered.image == "data:image/jpeg;base64,c21hbGw="
    assert [frame.at for frame in offered.frames] == [2.0]


def test_the_model_is_not_loaded_for_a_story_without_faces(tmp_path: Path) -> None:
    async def wanted() -> bool:
        return True

    files = story_files(_materials(_material("main", "main")))
    load = Loaded()

    assert run(read_faces("p", files, _fetch, Reader({}), load, tmp_path, wanted)) == []
    assert not load.asked


class Loaded:
    asked = False

    def __call__(self) -> Any:
        self.asked = True
        return Cutter()


def test_a_face_that_is_not_surely_the_person_is_never_cut(tmp_path: Path) -> None:
    """0.42 tells two people apart over many frames; one frame that is shown needs more."""
    cutter = Cutter()

    class Doubtful(Reader):
        def frame(self, path: Path, at: float) -> tuple[Any, list[Face]]:
            image, [face] = super().frame(path, at)
            half = 0.5 * _vector(1) + 0.866 * _vector(7)
            return image, [replace(face, embedding=half)]

    run(
        make_pictures(
            "project_001",
            _record({"Mira": 1}),
            _fetch,
            Doubtful({"asset_main": [1]}),
            cutter,
            _store,
            tmp_path,
        )
    )

    assert cutter.asked == [[]]


def test_two_faces_of_one_person_in_a_frame_leave_it_out(tmp_path: Path) -> None:
    """A poster or a mirror: who of the two is the person stays open."""
    cutter = Cutter()

    run(
        make_pictures(
            "project_001",
            _record({"Mira": 1}),
            _fetch,
            Reader({"asset_main": [1, 1]}),
            cutter,
            _store,
            tmp_path,
        )
    )

    assert cutter.asked == [[]]


def _record(chosen: dict[str, int], frames: list[FaceFrame] | None = None) -> PeopleRecord:
    return PeopleRecord(
        names=["Mira", "Tara"],
        faces=[
            StoredFace(
                face_id=person,
                seconds=5,
                image="data:,",
                template=encode_template(_vector(person)[None]),
                frames=frames or [FaceFrame(asset_id="asset_main", at=2.0)],
            )
            for person in (0, 1)
        ],
        chosen=chosen,
    )


class Cutter:
    def __init__(self) -> None:
        self.asked: list[list[Any]] = []

    def picture(self, sittings: list[Any]) -> Any:
        self.asked.append(sittings)
        if not sittings:
            return None
        return SimpleNamespace(png=b"PNG", framed=False, used=0, preview=lambda: b"small")


async def _store(_p: str, data: bytes, media_type: str) -> AssetRef:
    assert (data, media_type) == (b"PNG", "image/png")
    return _asset("asset_picture")


def test_the_chosen_person_is_cut_and_everybody_else_is_named_to_the_cutter(tmp_path: Path) -> None:
    cutter = Cutter()

    pictures = run(
        make_pictures(
            "project_001",
            _record({"Mira": 1}),
            _fetch,
            Reader({"asset_main": [0, 1]}),
            cutter,
            _store,
            tmp_path,
        )
    )

    assert [(p.name, p.asset.asset_id, p.framed) for p in pictures] == [
        ("Mira", "asset_picture", False)
    ]
    [[sitting]] = cutter.asked
    assert (sitting.face[0], [other[0] for other in sitting.others]) == (11.0, [10.0])


def test_a_frame_without_the_chosen_face_is_never_cut(tmp_path: Path) -> None:
    cutter = Cutter()

    pictures = run(
        make_pictures(
            "project_001",
            _record({"Mira": 1}),
            _fetch,
            Reader({"asset_main": [0]}),
            cutter,
            _store,
            tmp_path,
        )
    )

    assert pictures == [] and cutter.asked == [[]]


def test_one_person_that_fails_does_not_stop_the_next(tmp_path: Path) -> None:
    record = _record({"Mira": 0, "Tara": 1})
    record.faces[0].frames = [FaceFrame(asset_id="asset_gone", at=0.0)]

    class Failing(Cutter):
        def picture(self, sittings: list[Any]) -> Any:
            if not sittings:
                raise RuntimeError("no frame")
            return super().picture(sittings)

    pictures = run(
        make_pictures(
            "project_001",
            record,
            _fetch,
            Reader({"asset_main": [0, 1]}),
            Failing(),
            _store,
            tmp_path,
        )
    )

    assert [picture.name for picture in pictures] == ["Tara"]
