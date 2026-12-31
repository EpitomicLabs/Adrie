"""Originals before reposts (footage library spec 2026-11-15, 4.5): the account a repost
credits, whether an account belongs to a card person, and the credit a clip carries."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

from adrie_control_plane.attribution.credit import (
    PLACEHOLDERS,
    caption_credits,
    frame_credits,
    frame_handles,
    normalize,
)
from adrie_control_plane.attribution.models import SourceAttribution, unresolved_repost
from adrie_control_plane.footage.context import ContextCard, account_ref, card_names

MIN_ACCOUNT_NAME = 6


@dataclass(frozen=True)
class CreditRef:
    """A credited source: `account` is an @handle as written (no "@", dots kept, so it can be
    listed) or a normalised name; `display` is what a search can use; `platform` is the one the
    caption names, if any."""

    account: str
    display: str
    platform: str | None


def origin_lead(
    caption: str, frames: Sequence[Sequence[str]] | None, uploader: str, platform: str
) -> tuple[str, CreditRef | None]:
    """Classify the screen independently of which credit wins."""
    owner = normalize(uploader)
    named = {}
    marks: dict[str, set[int]] = {}
    handles = {}
    self_seen = False
    for index, lines in enumerate(frames or []):
        for credit in frame_credits(lines):
            key = normalize(credit[0])
            if key == owner:
                self_seen = True
            elif key:
                named[key, credit[2] or platform] = CreditRef(*credit)
        for handle in frame_handles(lines):
            key = normalize(handle)
            if key == owner:
                self_seen = True
            else:
                marks.setdefault(key, set()).add(index)
                handles.setdefault(key, handle)
    lead = None
    if frames is None:
        category = "unavailable"
    elif named:
        category = "named" if len(named) == 1 else "ambiguous"
        if len(named) == 1:
            lead = next(iter(named.values()))
    elif len(marks) > 1:
        category = "ambiguous"
    elif marks:
        category = "watermark"
        key, seen = next(iter(marks.items()))
        if len(seen) >= 2:
            lead = CreditRef(handles[key], handles[key], platform)
    else:
        category = "self_only" if self_seen else "none"
    explicit = {
        (normalize(a), p or platform): CreditRef(a, d, p)
        for a, d, p in caption_credits(caption)
        if normalize(a) and normalize(a) != owner
    }
    if explicit:
        lead = next(iter(explicit.values())) if len(explicit) == 1 else None
    return category, lead if owner and owner not in PLACEHOLDERS else None


_RULE = re.compile(r"^@(\S+) on (\S+)$")
_CREDIT = re.compile(r"^credit @(\S+)$")
_CORRECTED = re.compile(r"^credit corrected to @(\S+)$")
_PLATFORM = re.compile(r"^credit platform (\S+)$")


def credited_in_attribution(attribution: SourceAttribution | None) -> CreditRef | None:
    """The account attribution credited and the platform it searched (spec 2026-12-06, 2): a
    correction beats the handle it corrects; None without one or when it is the reposter."""
    if attribution is None:
        return None
    handle = corrected = platform = None
    for item in attribution.evidence:
        if item.kind == "text_rule" and (found := _RULE.match(item.detail)):
            handle, platform = found.group(1), found.group(2)
        elif item.kind == "decision":
            if found := _CORRECTED.match(item.detail):
                corrected = found.group(1)
            elif found := _CREDIT.match(item.detail):
                handle = found.group(1)
            elif found := _PLATFORM.match(item.detail):
                platform = found.group(1)
    account = (corrected or handle or "").lstrip("@").rstrip(".")
    if not account or normalize(account) == normalize(attribution.input.owner_handle):
        return None
    return CreditRef(account, account, platform or attribution.input.platform)


_CHANCE = re.compile(r"^repost probability (\d\.\d+)$")
REPOST_TAG = re.compile(r"#repost\b", re.IGNORECASE)
#: How sure the judge must be that a post is a repost, with and without a name for its source.
# ponytail: read off the 20 stored posts it left unresolved (2026-12-31): outlets' own videos
# stood at 0.36-0.57, reposts at 0.80-0.93; measure again when there are more.
SURE_REPOST, SURE_NAMED_REPOST = 0.7, 0.5


def written_credit(attribution: SourceAttribution | None) -> tuple[str, str] | None:
    """The platform and account the post's own words credit ("via TikTok/name")."""
    for item in attribution.evidence if attribution is not None else []:
        if item.kind == "text_rule" and (found := _RULE.match(item.detail)):
            return found.group(2), found.group(1)
    return None


def known_repost(attribution: SourceAttribution | None, text: str) -> bool:
    """Whether the post surely shows someone else's material. An unresolved verdict alone is a
    doubt: it also met outlets' and creators' own videos."""
    if not unresolved_repost(attribution):
        return False
    if written_credit(attribution) or REPOST_TAG.search(text):
        return True
    details = [item.detail for item in attribution.evidence]  # type: ignore[union-attr]
    chance = max((float(m.group(1)) for d in details if (m := _CHANCE.match(d))), default=0.0)
    named = credited_in_attribution(attribution) is not None
    return chance >= (SURE_NAMED_REPOST if named else SURE_REPOST)


def is_own_account(owner_handle: str, card: ContextCard) -> bool:
    """An account listed for a card person, or one carrying a card name (6+ characters)."""
    owner = normalize(owner_handle)
    if not owner:
        return False
    listed = {normalize(account_ref(raw)[1]) for person in card.people for raw in person.accounts}
    if owner in listed:
        return True
    names = (name.replace(" ", "") for name in card_names(card))
    return any(len(name) >= MIN_ACCOUNT_NAME and name in owner for name in names)


def credit_label(platform: str | None, handle: str | None) -> str | None:
    if not handle or not handle.strip().lstrip("@"):
        return None
    bare = handle.strip().lstrip("@")
    return f"YouTube/{bare}" if platform == "youtube" else f"@{bare}"
