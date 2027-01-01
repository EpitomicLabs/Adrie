"""The people a story names: who may be shown, when the voice says a name, and what is kept of
their faces (spec 2026-12-31 person cut-outs). The right person, or nobody."""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import TYPE_CHECKING, Annotated

from pydantic import Field

from adrie_control_plane.domain.edit_document_v2 import AssetRef
from adrie_control_plane.domain.models import StrictModel

if TYPE_CHECKING:
    from adrie_control_plane.domain.narration import NarrationScript

#: More rows than this is a list, not a glance.
MAX_NAMES = 4
_ACCUSED = re.compile(
    r"\b(?:suspect\w*|accused|alleged\w*|arrested|convicted|defendant|perpetrator\w*|detained|"
    r"tersangka|terduga|terdakwa|terpidana|pelaku\w*|dituduh|tuduhan|diduga|dugaan|ditangkap|"
    r"ditahan|diamankan)\b",
    re.IGNORECASE,
)
_CHILD = re.compile(
    r"\b(?:child|children|toddler|baby|infant|minor|kid|pupil|school(?:girl|boy)|student|teen\w*|"
    r"anak|bocah|balita|bayi|siswa|siswi|pelajar|murid|santri|remaja)\b",
    re.IGNORECASE,
)
#: Words that only ever tell a person's own age.
_YOUNG = re.compile(
    r"\b(?:(?:1[0-7]|[1-9])[- ](?:tahun|years?)(?:[- ]old)?|bawah umur|underage|juvenile)\b",
    re.IGNORECASE,
)
_VICTIM = re.compile(r"\b(?:korban|victim)\b", re.IGNORECASE)
#: A name is told as a child's this many words before or after it.
_BESIDE = 3
#: Words that stand before a name and are nobody's own.
_TITLES = frozenset(
    [
        "pak",
        "bapak",
        "ibu",
        "bang",
        "kang",
        "mas",
        "mbak",
        "gubernur",
        "presiden",
        "wakil",
        "bupati",
        "wali",
        "walikota",
        "menteri",
        "raja",
        "ratu",
        "the",
        "official",
        "channel",
    ]
)
_WORD = re.compile(r"[^\W\d_][\w']*")


def may_be_shown(role: str, description: str) -> bool:
    """Nobody the run calls accused, and no child. A description also tells what happened around
    a person, so only its opening words say who they are; of a victim all of it does."""
    if _ACCUSED.search(f"{role} {description}") or _YOUNG.search(f"{role} | {description}"):
        return False
    opening = " ".join(description.split()[:4])
    who = description if _VICTIM.search(f"{role} | {opening}") else opening
    return not _CHILD.search(f"{role} | {who}")


def _parts(name: str) -> set[str]:
    words = {word.casefold() for word in _WORD.findall(name)}
    return {word for word in words if len(word) >= 3 and word not in _TITLES}


def _says(word: str, name: set[str], others: set[str]) -> bool:
    """Whether a spoken word is this name: capitalised, whole, or the end of a long handle, as
    "Speed" is for IShowSpeed. A word that may be somebody else's name is nobody's."""
    found = _WORD.search(word)
    if found is None or not found[0][0].isupper():
        return False
    said = found[0].casefold()

    def fits(parts: set[str]) -> bool:
        return said in parts or (len(said) >= 5 and any(part.endswith(said) for part in parts))

    return fits(name) and not fits(others)


def mentions(name: str, others: Sequence[str], words: Sequence[str]) -> list[int]:
    """Where each saying of the name starts, as indexes into the spoken words."""
    own = _parts(name)
    theirs = {word for other in others if other != name for word in _parts(other)}
    said = [_says(word, own, theirs) for word in words]
    return [i for i, yes in enumerate(said) if yes and not (i and said[i - 1])]


def said_names(script: NarrationScript, names: Sequence[str], blocked: Sequence[str]) -> list[str]:
    """The people the script says by name, in spoken order. A sentence that accuses somebody
    asks about nobody in it, and a name told as a child's is not asked about, whatever the run
    knew of them."""
    everyone = [*names, *blocked]
    first: dict[str, int] = {}
    never: set[str] = set()
    at = 0
    for beat in script.beats:
        for sentence in re.split(r"(?<=[.!?…])\s+", beat.text):
            words = sentence.split()
            for name in names:
                if found := mentions(name, everyone, words):
                    first.setdefault(name, at + found[0])
                    if _ACCUSED.search(sentence) or any(_told_as_child(words, i) for i in found):
                        never.add(name)
            at += len(words)
    return sorted((n for n in first if n not in never), key=first.__getitem__)[:MAX_NAMES]


def _told_as_child(words: Sequence[str], at: int) -> bool:
    beside = " ".join([*words[max(0, at - _BESIDE) : at], "|", *words[at + 1 : at + 1 + _BESIDE]])
    return bool(_CHILD.search(beside) or _YOUNG.search(beside))


class FaceFrame(StrictModel):
    """One moment a face is seen well: a file of the draft and its second."""

    asset_id: str
    at: Annotated[float, Field(ge=0.0)]


class PersonFace(StrictModel):
    """A face as the operator sees it."""

    face_id: Annotated[int, Field(ge=0)]
    seconds: Annotated[int, Field(ge=1)]
    #: A small JPEG as a data address.
    image: str


class StoredFace(PersonFace):
    #: The person's face vectors, to know them again in the frame that is cut.
    template: str
    frames: list[FaceFrame]


class PersonPicture(StrictModel):
    name: str
    asset: AssetRef
    #: A framed photo stands in where nobody could be cut free.
    framed: bool = False


class PeopleRecord(StrictModel):
    """What one narration keeps of the people in its story."""

    names: list[str] = Field(default_factory=list)
    #: Named by the run and never shown; a word they share with somebody shows nobody.
    blocked: list[str] = Field(default_factory=list)
    #: None while the faces are still being read.
    faces: list[StoredFace] | None = None
    chosen: dict[str, int] = Field(default_factory=dict)
    pictures: list[PersonPicture] = Field(default_factory=list)


class PeopleChoice(StrictModel):
    """The question the script card asks: which face belongs to each name."""

    names: list[str]
    faces: list[PersonFace] | None = None
