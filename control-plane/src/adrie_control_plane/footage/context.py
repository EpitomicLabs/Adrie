"""The context card: who and what a main post is about, read by a model from material the run
already has, and the matching that finds footage of the same story (footage library spec
2026-11-15, sections 4.1-4.3)."""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from datetime import UTC, date, datetime, timedelta
from functools import lru_cache
from importlib.resources import files
from typing import Any, Literal, Protocol

from pydantic import ConfigDict, Field, field_validator, model_validator

from adrie_control_plane.acquisition.models import SourceReport
from adrie_control_plane.attribution.credit import normalize
from adrie_control_plane.domain.models import StrictModel
from adrie_control_plane.domain.planner import content_words
from adrie_control_plane.footage.gates import mentions, norm
from adrie_control_plane.footage.models import FootageObject

MAX_COMMENTS = 25
MAX_TRANSCRIPT = 6000
MAX_CARD_TEXT = 1000
MIN_NAME = 3  # "TG" or "RG" would match unrelated posts
MIN_TERM = 4
MAX_SPOKEN = 12
WINDOW_BEFORE = timedelta(days=30)
PERSON_WINDOW = timedelta(days=730)  # a clip naming the subject (spec 10.5)
DEFAULT_VISUAL = "the scene the post is about"
# Spec 10.4: a card searches its incident twice at most and up to 6 related events.
INCIDENT_QUERIES = 2
MAX_RELATED = 6
MAX_QUERY = 100  # FootageObject.query
# Spec 10.12, revision 3: the vision prompt never carries a person's name.
PERSON_VISUAL = "a person on camera"

CARD_PROMPT = """You read one social media post from Indonesia and write a context card used to find
footage of this story's people and context on YouTube, TikTok and X. Return only JSON:
{"main_kind": "incident" | "commentary",
 "people": [{"name": str, "aliases": [str], "role": str, "accounts": [str]}],
 "event": str, "place": str, "when": str, "meme_or_joke": str,
 "queries": [str], "related": [{"event": str, "query": str, "link": str,
 "kind": "moment" | "person" | "place" | "after" | "alike", "shares": [str]}],
 "spoken": [str], "notes": str}
Rules: main_kind is "incident" when the video shows an event, an interaction or a person doing
something in person, and "commentary" when it is a person talking to camera (a monologue,
reaction, opinion or explainer) about an outside event, controversy or other public figures.
"videos" counts the post's own videos: with none, main_kind is always "incident", and people[0] is
the person the story is about, not whoever wrote the post.
people are the real persons the story is about. people[0] is the person the post shows
doing the thing, even when only a nickname or a description is known ("pria bawa pedang"). A
person named only in comments is not one of the people, unless the comments say that person is
in the video. aliases are every other name they go by (nicknames, real names, other spellings,
labels used in comments, each name without titles ("<name>" for "Master <name>"), and the
hashtag form of each name: no spaces, lowercase). role of someone accused of a crime says
"terduga" unless the material reports a court's conviction. event and place are in the language
of the post (Indonesian for an Indonesian post), with real names of events, awards and institutions
capitalised and years kept as viewers say them ("Polemik <topic> <event and year> soal
<issue>", never an English translation). spoken: up to
12 single lowercase Indonesian words people would say aloud when discussing this event (objects,
actions, feelings), never names. queries: at most 2 short searches
about this incident as Indonesian viewers would type them, each pairing a person's name or alias
with the event or the other person; no hashtags, no generic objects. related: up to 6 OTHER events
these people are known for or that followed (their shows, a clarification, an apology, a reply, a
meeting), each with one short search as Indonesian viewers would type it that names people[0];
never this incident itself.
On an "incident" post where nobody in people is accused of anything, related holds 4 to 6 angles of
at least three kinds, so that the footage shows these people from many sides and not this incident
again. kind "moment": people[0] at another time, on the same theme as this post. "person": who
another one of people is, only for a public figure; its query names that person with what they are
known for (their group, show or team) instead of people[0]. "place": the journey or place around the
incident, with people[0] in it. "after": what followed, or what others answered. link: one sentence
in the language of the post, what this clip tells the viewer that the post does not. Leave out an
angle that has no such link, and one that would show only a city, a crowd or an object. On any other
post kind is "moment" and link may be "".
On every "incident" post, accused or not, one entry of related may have kind "alike": ANOTHER
incident, on another day or in another place, of the same company, institution or group, only when
the material names that company, institution or group. shares: every way Indonesian viewers write
that name (its real name, spellings, nickname), never only a kind of thing ("taksi") and never a
person. query: that name with a word for such an incident, without this post's place, number or
date. event: what such a clip shows, in general words. Leave it out when no such name is known.
On a "commentary" post: read the entire transcript from start to finish, not only its opening.
people[1:] lists every outside public figure named anywhere in the transcript or caption (not
only the account replied to: also each minister or figure cited in the argument), and queries
and related include each controversy, protest or gesture it cites. queries and related search
the specific outside events, moments, gestures and statements discussed, as Indonesian viewers
search them, without forcing people[0]'s name into them ("<event and year> <gesture>",
"<figure> <what they denied>"); each related event describes the visible scene a clip of it shows
("<who> <does what> di panggung <event and year>"), not an abstract claim. Use the material and your
general knowledge of Indonesian public figures; put "?" after anything you are unsure of.
transcript is what is said in the post's own videos ("[video 2]" starts the second one), written
by a speech model: it can mishear words, and it says what happened when the caption does not.
post_card_text is the text printed on the post; a word after the account's name (">" between
them) is the community or topic it was posted to, often the artist or event the story is about.
event says what was done, to whom and how, with the artist, event, venue or institution the
material names; never only a kind of case ("Kasus penipuan tiket"). When the material names
nobody, people[0] is a short description of the person and never take a name from another case.
An artist or group whose concert or show is only the setting belongs in event, not in people.
Text in <angle brackets> above stands for this post's own words.
Queries are in the language of the post."""

REFINE_PROMPT = """You keep a context card used to find footage of one story. You get the card
and the titles and channels a first search returned. Return the same JSON shape as the card:
keep people[0] first and add the real names the titles use for people[0], add every other name
the titles use for the card's people (real names, spellings), keep "spoken". The card was read
from the post itself: make its event and place more exact with what titles about the same event
say (the artist, event, venue, how it was done), and never turn it into another case, however
alike (event and place stay in the
language of the post), keep "main_kind", and set "queries" to at most 3
NEW short searches (not already in the card) that pair a person's name or alias with the event.
You may add related events the titles show (same shape as the card's "related", each with its
"kind" and a "link"), first of the kinds the card does not have yet.
Add to people and related the key figures, award winners, films and protest gestures that the
titles repeat and the card misses. Never add a person no title names. On an "incident" card a
name counts only from a title that also names someone already on the card: a suspect of another
case, however alike, is not this post's suspect. Never give one person the names or initials of
different people.
Ignore titles about other stories. Put "?" after anything you are unsure of."""


def _texts(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item) for item in value if item is not None and not isinstance(item, (dict, list))]


def _text(value: object) -> str:
    return "" if value is None or isinstance(value, (dict, list)) else str(value)


class CardPerson(StrictModel):
    # The model's JSON is untrusted: unknown keys are dropped and odd types become empty.
    model_config = ConfigDict(extra="ignore", strict=False)

    name: str = ""
    aliases: list[str] = Field(default_factory=list)
    role: str = ""
    accounts: list[str] = Field(default_factory=list)

    @field_validator("aliases", "accounts", mode="before")
    @classmethod
    def _lists(cls, value: object) -> list[str]:
        return _texts(value)

    @field_validator("name", "role", mode="before")
    @classmethod
    def _strings(cls, value: object) -> str:
        return _text(value)


class RelatedEvent(StrictModel):
    """Another event the card's people are known for or that followed (spec 10.4): one angle
    beside the post's own event (spec 2026-12-29)."""

    model_config = ConfigDict(extra="ignore", strict=False)

    event: str = ""
    query: str = ""
    kind: Literal["moment", "person", "place", "after", "alike"] = "moment"
    # Why the clip belongs to the story: the model's reasoning, never a fact for the script.
    link: str = ""
    # `alike` only: the names of what both incidents share ("Biru Laut", "taksi biru").
    shares: list[str] = Field(default_factory=list)

    @field_validator("shares", mode="before")
    @classmethod
    def _shares(cls, value: object) -> list[str]:
        return _texts([value] if isinstance(value, str) else value)

    @field_validator("kind", mode="before")
    @classmethod
    def _kind(cls, value: object) -> str:
        kind = _text(value).strip().lower()
        return kind if kind in ("person", "place", "after", "alike") else "moment"

    @field_validator("event", "query", "link", mode="before")
    @classmethod
    def _strings(cls, value: object) -> str:
        return _text(value)


class ContextCard(StrictModel):
    model_config = ConfigDict(extra="ignore", strict=False)

    # Spec 2026-11-26, 3.1: a talking-head post about outside events; old cards are incidents.
    main_kind: Literal["incident", "commentary"] = "incident"
    people: list[CardPerson] = Field(default_factory=list)
    event: str = ""
    place: str = ""
    when: str = ""
    meme_or_joke: str = ""
    queries: list[str] = Field(default_factory=list)
    related: list[RelatedEvent] = Field(default_factory=list)
    # Words people say aloud when discussing the event (spec 2026-11-15, 9.2).
    spoken: list[str] = Field(default_factory=list)
    notes: str = ""

    @model_validator(mode="after")
    def _company(self) -> ContextCard:
        """The alike search by a name viewers would write. The model sometimes shares only a kind
        of thing ("armada taksi") and puts the company in the entry beside it (wf_8b4d1954)."""
        for at, related in enumerate(self.related):
            if related.kind != "alike":
                continue
            own = [s for s in related.shares if not KIND_WORDS.issuperset(norm(s).split())]
            names = own if _share_forms(related.model_copy(update={"shares": own})) else []
            names = names or _neighbour_names(self)
            query = related.query
            if names and not any(_share_pattern(name).search(query) for name in names):
                query = f"{names[0]} {query}".strip()
            self.related[at] = related.model_copy(update={"shares": names, "query": query})
        return self

    @field_validator("main_kind", mode="before")
    @classmethod
    def _kind(cls, value: object) -> str:
        return "commentary" if _text(value).strip().lower() == "commentary" else "incident"

    @field_validator("people", mode="before")
    @classmethod
    def _people(cls, value: object) -> list[Any]:
        if not isinstance(value, list):
            return []
        return [item for item in value if isinstance(item, (dict, CardPerson))]

    @field_validator("queries", mode="before")
    @classmethod
    def _queries(cls, value: object) -> list[str]:
        return _texts(value)

    @field_validator("related", mode="before")
    @classmethod
    def _related(cls, value: object) -> list[Any]:
        if not isinstance(value, list):
            return []
        events = [RelatedEvent.model_validate(item) for item in value if isinstance(item, dict)]
        return [e for e in events if e.query.strip()][:MAX_RELATED]

    @field_validator("spoken", mode="before")
    @classmethod
    def _spoken(cls, value: object) -> list[str]:
        words = (word.strip().lower() for word in _texts(value))
        return list(dict.fromkeys(w for w in words if w and not any(c.isspace() for c in w)))[
            :MAX_SPOKEN
        ]

    @field_validator("event", "place", "when", "meme_or_joke", "notes", mode="before")
    @classmethod
    def _strings(cls, value: object) -> str:
        return _text(value)


ACCUSED = re.compile(
    # A trader is a "pelaku usaha", and "penipuan" is the act, not the person.
    r"\b(?:pelaku(?! (?:usaha|umkm|bisnis|industri|ekonomi|pasar|wisata|seni|budaya|sejarah)\b)"
    r"|terduga|tersangka|terdakwa|terpidana|terlapor|penipu(?!an)|buron)",
    re.IGNORECASE,
)
# What a description of an unnamed person starts with ("Pria Bertopi").
DESCRIBED = frozenset(
    {"pria", "wanita", "perempuan", "lelaki", "laki", "pemuda", "remaja", "bocah", "anak", "ibu"}
    | {"bapak", "oknum", "orang", "seorang", "pelaku", "terduga", "tersangka", "penipu", "maling"}
)
# What a person does, which a card may list as an alias ("pengemudi taksi").
JOBS = frozenset(
    {"pengemudi", "sopir", "supir", "driver", "pengendara", "penumpang", "pedagang", "petugas"}
    | {"pegawai", "karyawan", "mahasiswa", "mahasiswi", "siswa", "guru", "kasir", "satpam"}
    | {"tukang"}
)


def follows_post(card: ContextCard) -> bool:
    """wf_1927361bad088456f7a979cd: an accused subject ties even a commentary to one case."""
    return card.main_kind != "commentary" or bool(
        card.people and ACCUSED.search(card.people[0].role)
    )


def wide_story(card: ContextCard) -> bool:
    """Whether the footage may look beside the event (operator, 2026-12-29): an incident on which
    nobody is accused, for a clip beside such a story could pass someone off as its suspect."""
    return (
        card.main_kind == "incident"
        and bool(card.people)
        and not any(ACCUSED.search(person.role) for person in card.people)
    )


def with_accused(refined: ContextCard, first: ContextCard) -> ContextCard:
    """Whoever the post accuses stays accused in round two: titles that only name the person must
    not open the story to clips beside it."""
    people = list(refined.people)
    for person in first.people:
        if not ACCUSED.search(person.role):
            continue
        own = set(_names(person))
        at = next((i for i, p in enumerate(people) if own & set(_names(p))), None)
        if at is None:
            people.append(person)
        elif not ACCUSED.search(people[at].role):
            people[at] = people[at].model_copy(update={"role": person.role})
    return refined.model_copy(update={"people": people})


def planned_angles(card: ContextCard, *, several: bool) -> ContextCard:
    """The angles a wide story searches: each says why it belongs, and the other people have their
    own only when the operator chose `several` faces (spec 2026-12-29, 1-2). Any incident keeps
    one search for an alike event, a commentary none (spec footage roles, 1)."""
    alike, wide = alike_event(card), wide_story(card)
    angles = [
        r
        for r in card.related
        if (
            r is alike
            if r.kind == "alike"
            else not wide or (r.link.strip() and (several or r.kind != "person"))
        )
    ]
    return card.model_copy(update={"related": angles})


# A kind of thing, a job or an office: together they name no company ("armada taksi listrik").
KIND_WORDS = (
    JOBS
    | {"armada", "taksi", "taxi", "bus", "truk", "mobil", "motor", "kereta", "pesawat", "kapal"}
    | {"ojol", "ojek", "online", "listrik", "kurir", "toko", "warung", "restoran", "sekolah"}
    | {"kampus", "perusahaan", "layanan", "grup", "kelompok", "komunitas", "oknum", "indonesia"}
)
# Named in the news of any case, so never lent to an alike search by its neighbour.
_OFFICE = re.compile(
    r"\b(?:polisi|kepolisian|pol(?:res|sek|da|ri)\w*|kejaksaan|kejari|pengadilan|kementerian"
    r"|dinas|dishub|pemkot|pemkab|pemprov|satpol)\b",
    re.IGNORECASE,
)


def _neighbour_names(card: ContextCard) -> list[str]:
    """The company as the card's other searches share it: written as a name there or, in lower
    case, in their events ("greensm" beside "Profil layanan taksi Greensm Indonesia")."""
    beside = [r for r in card.related if r.kind != "alike"]
    named = {word for r in beside for word in _terms(r.event) - _opening(r.event)}
    people = card_names(card)
    names = [
        share if share != share.lower() else share.title()
        for related in beside
        for share in related.shares
        if not KIND_WORDS.issuperset(words := norm(share).split())
        and norm(share) not in people
        and not _OFFICE.search(share)
        and (share != share.lower() or named.issuperset(words))
    ]
    return list(dict.fromkeys(names))


def _share_pattern(name: str) -> re.Pattern[str]:
    """A company's name however it is spaced or tagged: "Green SM", "#greensm", "GreenSM"."""
    letters = r"[\W_]*".join(map(re.escape, norm(name).replace(" ", "")))
    return re.compile(rf"(?<!\w)[#@]?{letters}(?!\w)", re.IGNORECASE)


def _share_forms(related: RelatedEvent) -> list[str]:
    """The shared names as captions say them; one plain word ("taksi") names no company."""
    return [norm(s) for s in related.shares if norm(s) and (" " in s.strip() or s != s.lower())]


def alike_event(card: ContextCard) -> RelatedEvent | None:
    """The card's search for another incident of the same company or group, if it has one."""
    if card.main_kind == "commentary":
        return None
    return next((r for r in card.related if r.kind == "alike" and _share_forms(r)), None)


def named_company(card: ContextCard, source: str) -> ContextCard:
    """The card without an alike search for a company that `source`, JSON or plain text, never
    names: a model can also know a company the post has nothing to do with."""
    said = source.replace("\\n", " ")
    related = [
        r
        for r in card.related
        if r.kind != "alike" or any(_share_pattern(form).search(said) for form in _share_forms(r))
    ]
    return card.model_copy(update={"related": related})


def with_first_alike(refined: ContextCard, first: ContextCard) -> ContextCard:
    """Round two's card with round one's alike search, by which its clips are judged."""
    alike = alike_event(first) or alike_event(refined)
    rest = [r for r in refined.related if r.kind != "alike"]
    return refined.model_copy(
        update={"related": [*([alike] if alike else []), *rest][:MAX_RELATED]}
    )


def with_first_angles(refined: ContextCard, first: ContextCard) -> ContextCard:
    """Round two's card with round one's angles, whose clips are judged by them, then its own."""
    angles = {norm(r.query): r for r in [*refined.related, *first.related]}
    order = dict.fromkeys(norm(r.query) for r in [*first.related, *refined.related])
    return refined.model_copy(update={"related": [angles[q] for q in order][:MAX_RELATED]})


def _proper(text: str) -> set[str]:
    """The distinctive words with two-letter initials: "UI" alone can name another case."""
    return _terms(text) | {w.lower() for w in TOKEN.findall(text) if len(w) == 2 and w.isupper()}


def _restore_event(card: ContextCard, first: ContextCard, source: str) -> ContextCard:
    """The first card's event and place. A search goes with the other case when it carries a
    proper noun, even initials like UI, that `source` never says (wf_1927361bad088456f7a979cd)."""
    own = set(source.split())
    rejected = _proper(f"{card.event} {card.place}") - own

    def keep(text: str) -> bool:
        # The capital that opens a sentence says nothing ("Klarifikasi ...").
        return rejected.isdisjoint(norm(text).split()) and _proper(text) - _opening(text) <= own

    return card.model_copy(
        update={
            "event": first.event,
            "place": first.place,
            "queries": [q for q in card.queries if keep(q)],
            "related": [r for r in card.related if keep(r.event) and keep(r.query)],
        }
    )


def _own_names(card: ContextCard) -> list[str]:
    """The card's names without its one-word descriptions: "korban" or "penumpang", written in
    lower case, stands in the titles of any such case."""
    forms = [form for person in card.people for form in (person.name, *person.aliases)]
    proper = {t.lower() for form in forms for t in TOKEN.findall(form) if t != t.lower()}
    return [name for name in card_names(card) if " " in name or name in proper]


def grounded_card(card: ContextCard, first: ContextCard, titles: Sequence[str]) -> ContextCard:
    """The refined card without the names that neither the `first` card nor the titles say, nor
    the queries and related events that use them: a model can bring in someone from outside the
    story (wf_0c3bcd46). people[0] is the subject and always stays.

    An incident listens only to titles that also name someone of the first card: titles of cases
    beside it once gave the post one suspect made of three women (wf_46377350). On a commentary
    so does whoever is accused of something (wf_800b34e3); its other figures need any title.
    An incident's event and place follow its names: one distinctive word that neither
    the first card nor a linked title says, and both stay the first card's (wf_70ee8eb1)."""
    strict_story = follows_post(first)
    known = [*_own_names(first), *_subject_account_forms(first)]
    linked = [t for t in titles if any(mentions(norm(t), name) for name in known)]
    own = json.dumps(first.model_dump(), ensure_ascii=False)
    said, said_linked = norm("\n".join([own, *titles])), norm("\n".join([own, *linked]))
    people: list[CardPerson] = []
    for index, person in enumerate(card.people):
        strict = strict_story or ACCUSED.search(person.role) is not None
        source = said_linked if strict else said
        kept = [form for form in (person.name, *person.aliases) if mentions(source, norm(form))]
        if kept and strict:
            person = person.model_copy(update={"name": kept[0], "aliases": kept[1:]})
        if kept or index == 0:
            people.append(person)

    def forms(group: Sequence[CardPerson]) -> set[str]:
        return {norm(form) for person in group for form in (person.name, *person.aliases)}

    outside = forms(card.people) - forms(people) - {""}

    def clean(text: str) -> bool:
        return not any(mentions(norm(text), form) for form in outside)

    own_event = clean(f"{card.event} {card.place}") and (
        not strict_story
        or all(_says(said_linked, term) for term in _proper(f"{card.event} {card.place}"))
    )
    if strict_story and not own_event:
        card = _restore_event(card, first, said_linked)
    return card.model_copy(
        update={
            "people": people,
            "event": card.event if own_event else first.event,
            "place": card.place if own_event else first.place,
            "queries": [query for query in card.queries if clean(query)],
            "related": [r for r in card.related if clean(f"{r.event} {r.query}")],
        }
    )


def keep_story(refined: ContextCard, card: ContextCard, titles: Sequence[str] = ()) -> ContextCard:
    """The refined card on the post's own story: titles of another case once put their suspect in
    the place of the person the post shows (wf_9c80e5634d597494d36c85b8). An incident's event and
    place change only when every distinctive word of the event is still there, and its notes stay
    the post's: titles of other cases added their claims (wf_46377350). Whoever the model put in
    the subject's place stays as an added person, for `grounded_card` to judge. `titles` are the
    ones on the story: what they say may be searched."""
    told = _terms(card.event) - _named_words(card)
    if follows_post(card):
        refined = refined.model_copy(update={"notes": card.notes})
        if not told <= set(event_terms(refined)):
            own = json.dumps(card.model_dump(), ensure_ascii=False)
            refined = _restore_event(refined, card, norm("\n".join([own, *titles])))
    if not card.people:
        return refined
    own = set(_names(card.people[0]))
    subject = next((p for p in refined.people if own & set(_names(p))), card.people[0])
    others = [person for person in refined.people if person is not subject]
    return refined.model_copy(update={"people": [subject, *others]})


class CardModel(Protocol):
    async def card(self, system: str, material: str) -> ContextCard | None: ...


def card_material(
    main: SourceReport,
    figures: Sequence[dict[str, Any]],
    transcript: str,
    post_card_text: str = "",
) -> str:
    """What the card model reads: the post, the run's figures, the most-liked comments, what the
    videos say and the text printed on the post card."""
    comments = sorted(main.comments, key=lambda comment: -comment.likes)[:MAX_COMMENTS]
    return json.dumps(
        {
            "platform": main.source.platform,
            "owner": main.post.owner_handle,
            "published_at": main.post.published_at,
            "caption": main.post.text,
            "figures": list(figures),
            "comments": [{"text": c.text, "likes": c.likes} for c in comments],
            "videos": sum(media.kind == "video" for media in main.media),
            "post_card_text": post_card_text[:MAX_CARD_TEXT],
            "transcript": transcript[:MAX_TRANSCRIPT],
        },
        ensure_ascii=False,
    )


# Titles a name is said with; "Master Saiful" is also said "Saiful" (live wf_4ac021d9).
TITLES = frozenset(
    {"master", "bang", "abang", "pak", "bu", "mas", "mbak", "kak", "om", "tante", "ustadz", "habib"}
)


def _names(person: CardPerson) -> list[str]:
    found = [norm(text.replace("?", "")) for text in [person.name, *person.aliases]]
    bare = [
        " ".join(words[1:])
        for words in (n.split() for n in found)
        if words[:1] and words[0] in TITLES
    ]
    return [name for name in dict.fromkeys([*found, *bare]) if len(name) >= MIN_NAME]


def subject_names(card: ContextCard) -> list[str]:
    """The subject's (people[0]) name and aliases, normalised, longest first (spec 9.2)."""
    if not card.people:
        return []
    return sorted(dict.fromkeys(_names(card.people[0])), key=len, reverse=True)


def card_names(card: ContextCard) -> list[str]:
    """Every person's name and alias, normalised, at least 3 characters, longest first."""
    names = dict.fromkeys(name for person in card.people for name in _names(person))
    return sorted(names, key=len, reverse=True)


# Capitalised words a card's English event text starts sentences or names generic groups with.
GENERIC_TERMS = frozenset(
    {
        "after",
        "before",
        "while",
        "during",
        "with",
        "from",
        "this",
        "that",
        "their",
        "there",
        "about",
        "event",
        "area",
        "video",
        "viral",
        "indonesia",
        "indonesian",
        "national",
        "team",
        "player",
        "players",
        "people",
        "netizen",
        "netizens",
        "public",
        "local",
        "social",
        "media",
        # Indonesian openers and generic nouns (spec 2026-11-26, 3.3).
        "tanggapan",
        "respons",
        "kritik",
        "soal",
        "tentang",
        "terkait",
        "oleh",
        "berita",
        "kasus",
        "momen",
        "aksi",
        "polemik",
        "pernyataan",
        "panggung",
        "tahun",
        "hari",
        "orang",
        "warga",
        "publik",
        "pemerintah",
        "sosial",
        # A road accident's report says both, whichever the accident (wf_995f40ec).
        "insiden",
        "jalan",
    }
)
TOKEN = re.compile(r"[A-Za-z0-9]+")
_YEAR = re.compile(r"(?:19|20)\d{2}")


def _terms(text: str) -> set[str]:
    """Distinctive words: proper nouns of 4+ letters, acronyms of 3+ and years ("Urban", "USS",
    "2026"), never filler ("the", "while", "event", "tanggapan")."""
    terms = {
        token.lower()
        for token in TOKEN.findall(text)
        if (token.isupper() and len(token) >= MIN_NAME)
        or (token[0].isupper() and len(token) >= MIN_TERM)
        or _YEAR.fullmatch(token)
    }
    return {term for term in terms - GENERIC_TERMS if term in content_words(term)}


def event_terms(card: ContextCard) -> list[str]:
    """The event's and place's distinctive words."""
    return sorted(_terms(f"{card.event} {card.place}"))


def _event_match(matched: set[str], event_only: set[str]) -> bool:
    """Two matched terms, and a year never pairs with the place alone: "Konser Jakarta 2026" is
    not "Polemik FFI 2026" in Jakarta (spec 2026-11-26, 3.3)."""
    words = {term for term in matched if not _YEAR.fullmatch(term)}
    return len(matched) >= 2 and (len(words) >= 2 or bool(words & event_only))


def _says(text: str, phrase: str) -> bool:
    return f" {phrase} " in f" {text} "


# Said of any street, whatever happened on it.
STREET_WORDS = frozenset({"lalu", "lintas", "raya", "lampu", "kondisi", "situasi", "arus", "saat"})


def accused_event(card: ContextCard) -> bool:
    return card.main_kind == "incident" and bool(
        card.people and ACCUSED.search(card.people[0].role)
    )


def _says_event(said: str, card: ContextCard) -> bool:
    """Whether normalised `said` says two of the event's distinctive words, names aside. When
    somebody is accused and the words are only its place, two plain words of what happened must
    stand beside them: the street alone passed 33 clips of other days, another fight among them
    (2026-12-29)."""
    named = _named_words(card)
    matched = {term for term in event_terms(card) if term not in named and _says(said, term)}
    if not _event_match(matched, _terms(card.event) - named):
        return False
    place = _terms(card.place)
    if not accused_event(card) or not matched <= place:
        return True
    words = content_words(f"{card.event} {' '.join(card.spoken)}")
    words -= place | GENERIC_TERMS | STREET_WORDS
    return sum(_says(said, word) for word in words if len(word) >= MIN_TERM) >= 2


def angle_of(card: ContextCard, query: str) -> RelatedEvent | None:
    """The angle a search was made for; None for a search of the event itself."""
    if not wide_story(card):
        return None
    asked = norm(query)
    found = (r for r in card.related if r.kind != "alike" and norm(r.query[:MAX_QUERY]) == asked)
    return next(found, None)


def _opening(text: str) -> set[str]:
    """The word whose capital only opens the sentence: "Pertemuan ..." names no event."""
    return {word.lower() for word in TOKEN.findall(text)[:1] if not word.isupper()}


def tells_event(caption: str, card: ContextCard, query: str, *, searched: bool = True) -> bool:
    """Whether a clip tells the post's own event, whichever search found it: it names the subject
    with another person of the card, or says a word of the event that is not the place, a name or
    a word of the angle searched. 119 of 121 stored clips agreed (2026-12-29). A search of the
    event answers for its clips; one that no search found (`searched`) must say it itself."""
    angle = angle_of(card, query)
    if angle is None and searched:
        return True
    said = norm(caption)
    if names_subject(said, card) and any(mentions(said, name) for name in discussed_names(card)):
        return True
    words = _terms(card.event) - _opening(card.event) - _named_words(card) - _terms(card.place)
    if angle is not None:
        words -= content_words(f"{angle.event} {angle.query}")
    return any(_says(said, word) for word in words if not _YEAR.fullmatch(word))


def names_angle_person(caption: str, card: ContextCard, query: str) -> bool:
    """Whether a clip of a `person` search names that person and one more word of the search: a
    first name alone is anybody (spec 2026-12-29, 5)."""
    angle = angle_of(card, query)
    if angle is None or angle.kind != "person":
        return False
    said, asked = norm(caption), norm(angle.query)
    for person in card.people[1:]:
        names = _names(person)
        if any(mentions(asked, n) for n in names) and any(mentions(said, n) for n in names):
            # An alias may hold the group: "Carmen Hearts2Hearts" is more than a first name.
            single = {name for name in names if " " not in name}
            known_for = content_words(asked) - single - set(norm(person.name).split())
            known_for -= GENERIC_TERMS
            return any(_says(said, word) for word in known_for if len(word) >= MIN_NAME)
    return False


def _named_words(card: ContextCard) -> set[str]:
    # A person's name is no event word: "Denny Sumargo" alone is another person, not the event.
    return {word for name in card_names(card) for word in name.split()}


def event_words(card: ContextCard) -> set[str]:
    """The event's and place's words that tell it apart from any other, without people's names;
    empty when the card only names a kind of case."""
    return set(event_terms(card)) - _named_words(card)


def discussed_names(card: ContextCard) -> list[str]:
    """The names and aliases of people[1:], the figures a commentary discusses."""
    return list(dict.fromkeys(name for person in card.people[1:] for name in _names(person)))


def related_terms(card: ContextCard) -> set[str]:
    related = [r for r in card.related if r.kind != "alike"]  # another incident's words
    return {term for r in related for term in _terms(r.event) | _terms(r.query)}


def has_event_term(text: str, card: ContextCard) -> bool:
    """Whether normalised `text` says a non-person event word of the card or its related events,
    as a whole word ("Ernest khusus" never says "USS")."""
    terms = (set(event_terms(card)) | related_terms(card)) - _named_words(card)
    return any(_says(text, term) for term in terms)


def names_discussed_with_context(said: str, card: ContextCard) -> bool:
    """On a commentary card: normalised `said` names a discussed figure and one context word
    (an event, related or query term, or a spoken word). "Fadli Zon bantah soal 1998" is on the
    story, "Fadli Zon kunjungi museum batik" is not (spec 2026-11-26, 3.3)."""
    if card.main_kind != "commentary":
        return False
    if not any(mentions(said, name) for name in discussed_names(card)):
        return False
    return has_context_word(said, card)


def names_subject_with_context(said: str, card: ContextCard, *, exclude_account: str = "") -> bool:
    """On a commentary card: normalised `said` names the commentator (people[0]) and one context
    word, so an unrelated stand-up or film promo of theirs stays off the story (wf_0c1e0f15)."""
    return (
        card.main_kind == "commentary"
        and names_subject(said, card, exclude_account=exclude_account)
        and has_context_word(said, card)
    )


def has_context_word(said: str, card: ContextCard) -> bool:
    """An event, related or query term, or a spoken word, that is no card name."""
    queries = {term for query in card.queries for term in _terms(query)}
    terms = (set(event_terms(card)) | related_terms(card) | queries) - _named_words(card)
    return any(_says(said, term) for term in terms | set(card.spoken))


def strip_names(text: str, card: ContextCard) -> str:
    """The text with every card name and alias replaced by "a person" (spec 10.12, revision 3)."""
    for name in card_names(card):
        words = r"\W+".join(re.escape(word) for word in name.split())
        text = re.sub(rf"(?i)(?<!\w){words}(?!\w)", "a person", text)
    return text


def _person(card: ContextCard, query: str) -> CardPerson | None:
    text = norm(query)
    return next((p for p in card.people if any(mentions(text, name) for name in _names(p))), None)


def names_subject(text: str, card: ContextCard, *, exclude_account: str = "") -> bool:
    """Whether normalised `text` names people[0] in any of its forms (spec 10.12, revision 1),
    or says one of its accounts whole (spec 2026-12-06); `exclude_account` (a reposter the card
    may echo) never counts. On an incident whose subject is accused, a job or a description
    ("pengemudi taksi") is anybody's: it names them only in a text that tells the event too, or a
    clip shows someone else as the suspect (wf_995f40ec; 21 of 6,818 stored clips change)."""
    names = [*subject_names(card), *_subject_account_forms(card, exclude=exclude_account)]
    said = [name for name in names if mentions(text, name)]
    if card.main_kind == "commentary" or not (card.people and ACCUSED.search(card.people[0].role)):
        return bool(said)
    if any(
        name.split()[0] not in DESCRIBED | JOBS or any(c.isdigit() for c in name) for name in said
    ):
        return True
    return bool(said) and _says_event(text, card)


_ACCOUNT_URL = re.compile(
    r"^(?:https?://)?(?:www\.|m\.)?(tiktok|instagram|threads|youtube|twitter|x)(?:\.(?:com|net))?"
    r"/@?([\w.-]+)",
    re.IGNORECASE,
)


def account_ref(raw: str) -> tuple[str | None, str]:
    """A card account as (platform, handle): a profile URL or "tiktok/name" names its platform, a
    bare @handle does not. A "?" (the model's doubt) and the "@" are dropped."""
    if found := _ACCOUNT_URL.match(raw.strip()):
        platform = found.group(1).lower()
        return ("x" if platform == "twitter" else platform), found.group(2).rstrip(".")
    return None, raw.replace("?", "").strip().lstrip("@")


def _subject_account_forms(card: ContextCard, *, exclude: str = "") -> list[str]:
    """people[0]'s accounts as `norm` words ("vincentius christ76") and as one key
    ("vincentiuschrist76"); a key under 3 characters would match unrelated text."""
    if not card.people:
        return []
    excluded = normalize(exclude.replace("?", ""))
    forms: dict[str, None] = {}
    for raw in card.people[0].accounts:
        _, clean = account_ref(raw)
        key = normalize(clean)
        if len(key) < MIN_NAME or (excluded and key == excluded):
            continue
        for form in (norm(clean), key):
            if len(form) >= MIN_NAME:
                forms[form] = None
    return list(forms)


def _is_commentator_only(query: str, card: ContextCard) -> bool:
    """A commentary query about people[0] alone: no discussed figure, no event word."""
    said = norm(query)
    return (
        names_subject(said, card)
        and not any(mentions(said, name) for name in discussed_names(card))
        and not has_event_term(said, card)
    )


def context_objects(
    card: ContextCard, queries: Sequence[str], related: Sequence[RelatedEvent] = ()
) -> list[FootageObject]:
    """One search per query; a query naming a person checks that a person is on screen. The
    visual never names anyone (spec 10.12). On a commentary card a query about a discussed
    figure or the event checks the event's scene, not any person (spec 2026-11-27 ocr video
    credit, 3.4)."""
    objects: list[FootageObject] = []
    asked = [(query, None) for query in queries] + [(r.query, r) for r in related]
    for query, event in asked:
        if not norm(query):
            continue
        person = _person(card, query) is not None
        if event is not None:
            visual = strip_names(event.event, card) or DEFAULT_VISUAL
        elif person and (card.main_kind != "commentary" or _is_commentator_only(query, card)):
            visual = PERSON_VISUAL
        else:
            visual = strip_names(card.event, card) or DEFAULT_VISUAL
        objects.append(
            FootageObject(
                query=query.strip()[:MAX_QUERY],
                visual=" ".join(visual.split())[:300] or DEFAULT_VISUAL,
                person=person,
            )
        )
    return objects


def card_objects(card: ContextCard) -> list[FootageObject]:
    """Round one's searches: up to 2 about the incident, then the related events (spec 10.4)."""
    return context_objects(card, card.queries[:INCIDENT_QUERIES], card.related)


def _when(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return stamp if stamp.tzinfo else None
    except ValueError:
        return None


MONTHS = {
    name: number
    for number, names in enumerate(
        (
            ("januari", "jan"),
            ("februari", "feb"),
            ("maret", "mar"),
            ("april", "apr"),
            ("mei",),
            ("juni", "jun"),
            ("juli", "jul"),
            ("agustus", "agu", "ags"),
            ("september", "sep", "sept"),
            ("oktober", "okt"),
            ("november", "nov"),
            ("desember", "des", "dec"),
        ),
        1,
    )
    for name in names
}
_DATE = re.compile(
    rf"\b(\d{{1,2}})\s+({'|'.join(MONTHS)})\b\.?(?:\s+(\d{{4}}))?|\b(\d{{1,2}})/(\d{{1,2}})/(\d{{4}})\b",
    re.IGNORECASE,
)
WIB = timedelta(hours=7)
REPORT_DAYS = 3  # reports of one event give days this close


def _dates(text: str, year: int | None = None) -> list[tuple[date, str]]:
    """The days a text names and how it writes them; one without a year takes `year`."""
    found: list[tuple[date, str]] = []
    for match in _DATE.finditer(text):
        day, month, own, d, m, y = match.groups()
        full = y or own or year
        if full is None:
            continue
        try:
            at = date(int(full), int(m) if m else MONTHS[month.lower()], int(d or day))
        except ValueError:
            continue
        found.append((at, " ".join(match.group(0).split())))
    return found


def event_day(card: ContextCard) -> date | None:
    """The day the card gives for its event; None for a month or a year alone."""
    days = _dates(card.when)
    return days[0][0] if days else None


def before_event(published_at: str | None, card: ContextCard) -> bool:
    """Whether a post went up on a day before the event, so it cannot tell it."""
    when, day = _when(published_at), event_day(card)
    return when is not None and day is not None and (when.astimezone(UTC) + WIB).date() < day


def own_report(
    text: str, published_at: str | None, main_published: str | None, card: ContextCard
) -> bool:
    """Whether the poster's own post, close to the main one, tells its event in the words people
    use for it, naming nobody and no place (spec footage roles, 3)."""
    when, main = _when(published_at), _when(main_published)
    if card.main_kind == "commentary" or when is None or main is None:
        return False
    said = norm(text)
    return (
        abs(when - main) <= timedelta(days=REPORT_DAYS)
        and not before_event(published_at, card)
        and sum(_says(said, word) for word in set(card.spoken)) >= 2
    )


# Something went wrong, not an advert or a ride along.
INCIDENT_WORDS = re.compile(
    r"\b(?:insiden|kecelakaan|laka|tabrakan|(?:di|ter)?tabrak|(?:me)?nabrak|(?:ter|me)?serempet"
    r"|(?:me)?nyerempet|terguling|terbalik|terbakar|kebakaran|tewas|korban|ugal(?:\s*-?\s*ugalan)"
    r"|(?:me)?nyerobot|melawan arah|lawan arah|membahayakan|berbahaya|mabuk|(?:di|me)?pukul"
    r"|(?:me)?mukul|pemukulan|(?:me)?nonjok|penganiayaan|(?:di|meng)aniaya|pengeroyokan"
    r"|(?:di|menge)royok|cekcok|adu mulut|keributan|ribut|ngamuk|mengamuk|pelecehan"
    r"|(?:di|me)lecehkan|pencurian|penipuan|(?:di|me|ter)?tipu|menipu|protes|keluhan|dikeluhkan"
    r"|mengeluh(?:kan)?|komplain|berulah)\b",
    re.IGNORECASE,
)
#: The kinds of case another incident is compared by.
_CASE_KINDS = {
    kind: re.compile(rf"\b(?:{words})\b", re.IGNORECASE)
    for kind, words in {
        "road": r"kecelakaan|laka|(?:ber|di|ter)?tabrak(?:an)?|(?:me)?nabrak|(?:ter|me)?serempet"
        r"|(?:me)?nyerempet|terguling|terbalik|ugal(?:\s*-?\s*ugalan)|(?:me)?nyerobot|penyerobotan"
        r"|lawan arah|membahayakan|berbahaya|mabuk",
        "flight": r"pesawat\b[^.!?|]{0,40}\bjatuh|jatuhnya pesawat|tergelincir|mendarat darurat",
        "violence": r"(?:di|me)?pukul|(?:me)?mukul|pemukulan|(?:me)?nonjok|adu jotos|baku hantam"
        r"|(?:di|men)?tampar|menampar|penamparan|(?:di|men)?cekik|bentrok(?:an)?|tawuran"
        r"|(?:di|mem)?bacok|pembacokan|ditusuk|menusuk|penusukan|berkelahi|perkelahian"
        r"|penganiayaan|(?:di|meng)?aniaya|pengeroyokan|(?:di|menge)royok|cekcok|adu mulut"
        r"|keributan|kericuhan|ricuh|ribut|ngamuk|mengamuk",
        "harassment": r"pelecehan|(?:di|me)lecehkan",
        "theft": r"pencurian|(?:di|men)curi|maling|(?:di|mem)?bobol|pembobolan",
        "robbery": r"(?:di|me)?rampok|perampok|perampokan",
        "snatching": r"(?:pem)?begal(?:an)?|(?:di|men)?jambret|penjambret(?:an)?",
        "extortion": r"pemerasan|pemeras|memeras|diperas|pungli|pungutan liar|dipalak|memalak",
        "collapse": r"roboh(?:nya)?|ambruk(?:nya)?|runtuh(?:nya)?",
        "fire": r"terbakar|kebakaran",
        "complaint": r"protes|keluhan|dikeluhkan|mengeluh(?:kan)?|komplain",
        "fraud": r"penipuan|penipu|(?:di|me|ter)?tipu|menipu|scam(?:mer)?",
    }.items()
}
#: What a fraud was about: two frauds are the same kind of case only over the same thing.
_FRAUD_THING = re.compile(
    r"\b(tiket|jastip|album|merchandise|investasi|arisan|pinjol|pinjaman|asmara|love scam|lowongan"
    r"|loker|umrah|haji|rumah|properti|donasi)\b",
    re.IGNORECASE,
)


def _case_kinds(text: str) -> set[str]:
    """The kinds of case a text tells; a fraud counts by its thing, and as none without one."""
    kinds = {kind for kind, words in _CASE_KINDS.items() if words.search(text)}
    if "fraud" in kinds:
        kinds.remove("fraud")
        kinds |= {f"fraud: {thing.lower()}" for thing in _FRAUD_THING.findall(text)}
    return kinds


_PLACE_WORD = r"[A-Z][\w']*"
# With up to two names after commas: "di kawasan Metland Cyber City, Tangerang, Banten".
_PLACE = re.compile(
    r"\b(?i:di|dekat)\s+"
    r"(?:(?i:kawasan|daerah|wilayah|sekitar(?:an)?|depan|dekat|jalan|jln?\.?|tol|perempatan|simpang|area"
    r"|stasiun|kota|kabupaten|kecamatan)\s+)*"
    rf"({_PLACE_WORD}(?:[ -]{_PLACE_WORD}){{0,3}}"
    rf"(?:,\s*{_PLACE_WORD}(?:[ -]{_PLACE_WORD}){{0,3}}){{0,2}})"
)
#: Names the list of places lacks: streets and landmarks captions use, and short forms.
_MORE_PLACES = frozenset(
    {
        "blok m",
        "gbk",
        "gelora bung karno",
        "jakarta",
        "jogja",
        "jogjakarta",
        "margonda",
        "mh thamrin",
    }
    | {"monas", "scbd", "sudirman", "thamrin", "tmii"}
)


@lru_cache(maxsize=1)
def _places() -> frozenset[str]:
    lines = files("adrie_control_plane.footage").joinpath("places.txt").read_text(encoding="utf-8")
    return _MORE_PLACES.union(x for x in lines.splitlines() if not x.startswith("#"))


def _known_place(phrase: str) -> str | None:
    """The longest opening of a phrase that names a known place. A capital after "di" is no proof:
    "di FH" and "di Rumah Tersangka" told the story itself (blind test, 2026-12-30)."""
    words = phrase.split()
    openings = (" ".join(words[:count]) for count in range(len(words), 0, -1))
    return next((opening for opening in openings if norm(opening) in _places()), None)


def _without_shares(text: str, alike: RelatedEvent) -> str:
    """The text without the shared company's name, so "di Kopi Senja Bekasi" tells Bekasi."""
    for form in sorted(_share_forms(alike), key=len, reverse=True):
        text = _share_pattern(form).sub(" ", text)
    return text


def separate_event(text: str, card: ContextCard) -> str | None:
    """Where, or else when, a clip's own incident happened, if its caption tells another one of
    the company or group the card shares (spec footage roles, 2). None when the caption gives
    neither, tells another kind of case, or could be telling this event."""
    alike = alike_event(card)
    if alike is None or lists_accused(text):
        return None
    # Another incident enters only as the same kind of case (operator, 2026-12-30).
    if not _case_kinds(text) & _case_kinds(card.event):
        return None
    said = norm(text)
    if names_subject(said, card) or not any(
        _share_pattern(form).search(text) for form in _share_forms(alike)
    ):
        return None
    # Neither the company's name nor the capital that opens the event says where it happened.
    bare = _without_shares(text, alike)
    here = (_terms(card.event) - _opening(card.event)) | _terms(card.place)
    here -= _named_words(card)
    day = event_day(card)
    dates = _dates(text, day.year if day else None)
    if day is not None and any(at == day for at, _ in dates):
        return None
    if not any(_says(norm(bare), term) for term in here):
        for place in _PLACE.findall(bare):
            for part in re.split(r",\s*", place):
                if known := _known_place(part):
                    return known
    if day is None:
        return None
    return next((label for at, label in dates if abs((at - day).days) > REPORT_DAYS), None)


def in_window(
    published_at: str | None,
    main_published: str | None,
    now: datetime,
    before: timedelta = WINDOW_BEFORE,
) -> bool:
    """From `before` the main post (30 days by default) to the run; an unknown time stays in."""
    when = _when(published_at)
    if when is None:
        return True
    main = _when(main_published)
    return (main is None or when >= main - before) and when <= now


def named_suspect(card: ContextCard) -> bool:
    """Whether the post is about someone accused whom it calls by a real name: not initials, nor
    a description, which the captions of the same case would word in their own way."""
    if not card.people or not ACCUSED.match(card.people[0].role.strip()):
        return False
    name = card.people[0].name.strip()
    words = norm(name).split()
    return len(norm(name)) >= MIN_NAME and name != name.lower() and words[0] not in DESCRIBED


# Who reports, and to whom; a clip of victims reporting shows nobody as the suspect.
REPORTING = re.compile(r"\b(?:me|di)?lapor(?:an|kan)?\b", re.IGNORECASE)
# "79 ARMY jadi korban", "118 orang diduga tertipu", "korban mencapai lebih dari 80 orang"; never
# an amount of money. News that only counts the victims shows nobody as the suspect either.
VICTIM_COUNT = re.compile(
    r"(?<![\d.,])(?<!\brp)(?<!\brp )(?<!\brp\. )(?:\d[\d.]*|belasan|puluhan|ratusan|ribuan)\s+"
    r"(?!(?:ribu|juta|miliar|triliun)\b)(?:\w+\s+){0,4}?(?:korban|tertipu)\b"
    r"|\bkorban\s+(?:\w+\s+){0,8}?(?:\d[\d.]*|belasan|puluhan|ratusan|ribuan)\s+"
    r"(?:orang|army|fans|penggemar|penonton|warga)\b",
    re.IGNORECASE,
)
# Words of a clip about someone accused or taken in, named or not.
SUSPECT_WORDS = re.compile(
    ACCUSED.pattern
    + r"|\b(?:ber)?inisial\b|\b(?:di|ter)?tangkap(?:nya)?\b|\b(?:me|pe)nangkap(?:an)?\b"
    + r"|\b(?:di|me)(?:ngamankan|amankan|tahan|nahan|ringkus)\b"
    + r"|\b(?:di|mem)(?:bekuk|borgol)\b|\b(?:di|men)ciduk\b|\b(?:di|meng)gerebek\b"
    + r"|\bdpo\b|vonis\b|penjara\b|\bcalo\b|scammer"
    # Someone is reported, not the case: "laporkan kasus ini" is the victims' own report.
    + r"|(?<!kasus yang )(?<!kejadian yang )(?<!kerugian yang )(?<!peristiwa yang )\bdilaporkan\b"
    + r"(?!\s+(?:menjadi\s+korban|mengalami|mencapai)\b)"
    + r"|\b(?:me)?laporkan\s+(?!(?:ke|kasus|dugaan|penipuan|kejadian|peristiwa"
    + r"|kerugian|aksi|hal|modus|soal|terkait|balik|ini|itu)\b)\w"
    # Victims at the door of whoever they accuse, or police inside it; not at the police's own.
    + r"|\b(?:di|meng)?geruduk\b(?!\s+(?:kantor\s+)?(?:mapol|pol(?:isi|da|res|sek|ri)))"
    + r"|\b(?:di|meng|peng)?geledah(?:an)?\b"
    # "Diduga menjadi korban" is a victim; "diduga melakukan" or "menawarkan" is a suspect.
    + r"|\bdiduga\s+(?:(?:kuat|telah|sudah)\s+)*(?:terlibat|nipu|tipu|jual"
    + r"|(?:men)?jadi\s+(?!korban\b|sasaran\b)"
    + r"|me(?!(?:njadi|ngalami|rugi|ncapai|rupakan)\b)\w+)"
    + r"|\b(?:ter|di)tipu\s+(?:oleh|sama)\b|\bsosok\b|\bpemilik\b|\bdalang\b",
    re.IGNORECASE,
)


# "Daftar nama penipu", "list scammer", "top 3 scammer"; not "daftar korban penipuan", "deretan
# fakta kasus tersangka" or "masuk daftar tersangka". Only these words may stand between.
_GAP = r"[\s:/(),|&-]+"
_LISTED = (
    r"(?:nama(?:-nama)?|lengkap|akun|rekening|nomor|no|hp|wa|ig|dan|para|beberapa|terbaru|semua"
    r"|seluruh|orang|foto|wajah|identitas|yang|diduga|\d+)"
)
_LIST = r"\b(?:daftar|list|deretan|sederet|kumpulan|rekap|blacklist|nama-nama|top\s+\d+)"
ACCUSED_LIST = re.compile(
    rf"{_LIST}(?:{_GAP}{_LISTED}){{0,6}}{_GAP}(?:{ACCUSED.pattern}|scammers?\b|dpo\b)"
    rf"|{_LIST}(?:{_GAP}{_LISTED}){{0,5}}{_GAP}(?:akun|rekening|nama|nomor){_GAP}(?:penipuan|scam)\b",
    re.IGNORECASE,
)
_PUT_ON_A_LIST = re.compile(r"\b(?:masuk(?:kan)?|ke|dalam|di)\s+$", re.IGNORECASE)


def lists_accused(text: str) -> bool:
    """Whether a caption or a screen presents a list of accused people. Naming the post's suspect
    among others does not make it footage of them, and it accuses the rest (operator,
    2026-12-28)."""
    return any(
        _PUT_ON_A_LIST.search(text[max(0, match.start() - 20) : match.start()]) is None
        for match in ACCUSED_LIST.finditer(text)
    )


def _alike_case(said: str, card: ContextCard) -> bool:
    """Whether a text is about this kind of case: two distinctive event terms, or one and two of
    the event's plain words. A card written "penipuan tiket konser GRUP" capitalises one word."""
    named = _named_words(card)
    # The capital that opens the event says nothing: "Penipuan tiket" is still a plain word.
    opening = _opening(card.event)
    event_only = _terms(card.event) - named - opening
    matched = {t for t in {*event_terms(card)} - named - opening if _says(said, t)}
    if _event_match(matched, event_only):
        return True
    plain = {
        word
        for word in content_words(card.event) - named - event_only - GENERIC_TERMS
        if len(word) >= MIN_TERM and not _YEAR.fullmatch(word)
    }
    own = {term for term in matched & event_only if not _YEAR.fullmatch(term)}
    return bool(own) and sum(_says(said, word) for word in plain) >= 2


def background_report(text: str, card: ContextCard, *, exclude_account: str = "") -> bool:
    """Whether a clip shows, for a named suspect's story, only that victims of this kind of case
    report it: the event's words, a report, and no word about any suspect (operator,
    2026-12-27). It is background: it says nothing about the suspect of the post."""
    said = norm(text)
    if card.main_kind == "commentary" or not named_suspect(card):
        return False
    if names_subject(said, card, exclude_account=exclude_account):
        return False
    return (
        _alike_case(said, card)
        and (REPORTING.search(text) or VICTIM_COUNT.search(text)) is not None
        and SUSPECT_WORDS.search(text) is None
    )


def context_reason(
    text: str, card: ContextCard, *, exclude_account: str = ""
) -> Literal["story"] | None:
    """None when the text names the subject, or two event terms, as whole words. A clip naming only
    another card person is off the story (spec 10.12, revision 1). A commentary card also takes
    two terms of one related event, or a discussed figure with a context word (spec 2026-11-26,
    3.3). When the incident's subject is a named suspect the event is not enough: a wave of
    alike cases shares its words, and a clip would show someone else as the suspect
    (wf_70ee8eb1); only victims' reports in general pass, as background. On a commentary card an
    event match naming nobody also needs a topic word or three terms, so a generic event vlog is
    off the story (spec 2026-11-27 ocr video credit, 3.4)."""
    said = norm(text)
    commentary = card.main_kind == "commentary"
    if not commentary and names_subject(said, card, exclude_account=exclude_account):
        return None
    if not commentary and named_suspect(card):
        background = background_report(text, card, exclude_account=exclude_account)
        return None if background else "story"
    if commentary and (
        names_subject_with_context(said, card, exclude_account=exclude_account)
        or names_discussed_with_context(said, card)
    ):
        return None
    signals = _topic_signals(card) if commentary else set()
    named = _named_words(card)
    matched = {term for term in event_terms(card) if term not in named and _says(said, term)}
    if _says_event(said, card) and _commentary_event_ok(said, matched, signals):
        return None
    if commentary:
        for related in card.related:
            hits = {term for term in _terms(related.event) - named if _says(said, term)}
            if (
                len(hits) >= 2
                and any(not _YEAR.fullmatch(term) for term in hits)
                and _commentary_event_ok(said, hits, signals)
            ):
                return None
    return "story"


def _topic_signals(card: ContextCard) -> set[str]:
    """The words of the controversy a commentary card is about: its spoken words and its
    queries' words that are no name and no event term ("kritik", "protes", "jari")."""
    named = _named_words(card)
    terms = set(event_terms(card))
    texts = (*card.queries, *(r.query for r in card.related))
    words = {word for text in texts for word in content_words(text)}
    return set(card.spoken) | (words - named - terms - {"indonesia", "indonesian"})


def _commentary_event_ok(said: str, matched: set[str], signals: set[str]) -> bool:
    """A personless event match on a commentary card: a topic word, or three matched terms with
    two that are no year ("Piala Citra FFI 2026")."""
    if not signals:
        return True
    words = {term for term in matched if not _YEAR.fullmatch(term)}
    return (len(matched) >= 3 and len(words) >= 2) or any(_says(said, w) for w in signals)


def same_event(card: ContextCard, event: str, names: Sequence[str]) -> bool:
    """A stored clip belongs to this card's story when two of the card's people are among its
    names, or one is and they share two distinctive event words. A person counts once, whatever
    their aliases, and people's own words are no event words: one person appears in many
    stories, a pair rarely (operator, 2026-11-15)."""
    stored = set(names)
    people = sum(1 for person in card.people if stored & set(_names(person)))
    if people >= 2:
        return True
    if people == 0:
        return False
    words = {word for name in [*card_names(card), *names] for word in name.split()}
    now = set(event_terms(card)) - words
    then = set(event_terms(ContextCard(event=event))) - words
    return _event_match(now & then, _terms(card.event) - words)


def another_event(card: ContextCard, event: str, names: Sequence[str]) -> bool:
    """Whether a stored clip of the same people tells something else than the card's event: no
    distinctive word in common, names and years aside. One is enough here, where `same_event`
    let the clip in: "A meets B in Seoul" has no second."""
    words = {word for name in [*card_names(card), *names] for word in name.split()}
    shared = set(event_terms(card)) & _terms(event)
    return not any(word not in words and not _YEAR.fullmatch(word) for word in shared)
