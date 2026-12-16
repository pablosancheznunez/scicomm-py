"""One table for posts from every platform.

Every source returns the same columns, so posts from YouTube, Bluesky or an
export of TikTok's or Meta's research tools can be combined and analysed
together. ``source_record`` keeps the platform's original record as JSON.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable, Mapping, Sequence
from datetime import datetime, timezone
from typing import Any

import pandas as pd

__all__ = ["COLUMNS", "combine", "conform", "pseudonymise"]

COLUMNS: dict[str, str] = {
    "unit_id": "Identifier of the post, unique across platforms (platform:id).",
    "platform": "youtube, bluesky, mastodon, tiktok, instagram, facebook, x, reddit, news, web or other.",
    "post_id": "Identifier of the post on its platform.",
    "url": "Address of the post.",
    "author_id": "Identifier of the account on its platform (for news, the outlet's domain).",
    "author_handle": "Handle or name of the account (for news, the outlet).",
    "author_name": "Display name of the account.",
    "author_followers": "Followers or subscribers, when the platform gives them.",
    "created_at": "Publication time, UTC, ISO 8601.",
    "title": "Title (videos), or empty.",
    "text": "Text of the post: caption, description or body.",
    "lang": "Language declared by the platform or the author.",
    "kind": "post, reply, video, comment, repost, quote or article.",
    "parent_id": "unit_id of the post this one answers or comments, if any.",
    "views": "Views or plays.",
    "likes": "Likes or favourites.",
    "shares": "Shares, reposts or retweets.",
    "replies": "Replies or comments.",
    "quotes": "Quotes.",
    "duration_s": "Duration of a video, in seconds.",
    "media_urls": "Images or thumbnails, separated by spaces.",
    "links": "Links in the post, separated by spaces.",
    "hashtags": "Hashtags, separated by spaces, without #.",
    "query": "Search or account that found the post.",
    "retrieved_at": "Time the record was retrieved, UTC.",
    "source_record": "The platform's original record, as JSON.",
}

NUMERIC = ("author_followers", "views", "likes", "shares", "replies", "quotes", "duration_s")


def utc_now() -> str:
    """Return the current time, UTC, ISO 8601 to the second."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def to_json(x: Any) -> str | None:
    """Serialise a record as compact JSON (``None`` stays ``None``)."""
    if x is None:
        return None
    return json.dumps(x, ensure_ascii=False, separators=(",", ":"), default=str)


def conform(rows: Iterable[Mapping[str, Any]] | pd.DataFrame) -> pd.DataFrame:
    """Return a table with exactly the columns of :data:`COLUMNS`, in order, and typed counts."""
    d = rows.copy() if isinstance(rows, pd.DataFrame) else pd.DataFrame(list(rows))
    for c in COLUMNS:
        if c not in d:
            d[c] = None
    d = d[list(COLUMNS)]
    for c in NUMERIC:
        d[c] = pd.to_numeric(d[c], errors="coerce")
    if len(d):
        missing = d["unit_id"].isna()
        d.loc[missing, "unit_id"] = (
            d.loc[missing, "platform"].astype(str) + ":" + d.loc[missing, "post_id"].astype(str)
        )
    return d.reset_index(drop=True)


def combine(*tables: pd.DataFrame) -> pd.DataFrame:
    """Combine post tables, keeping the first copy of every ``unit_id``."""
    frames = [conform(t) for t in tables if t is not None and len(t)]
    if not frames:
        return conform([])
    out = pd.concat(frames, ignore_index=True)
    return out.drop_duplicates("unit_id", keep="first").reset_index(drop=True)


def _hash(value: Any, salt: str) -> str | None:
    if value is None or (isinstance(value, float) and pd.isna(value)) or value == "":
        return None
    return "acct_" + hashlib.sha256(f"{salt}:{value}".encode()).hexdigest()[:12]


def pseudonymise(
    posts: pd.DataFrame,
    *,
    salt: str,
    keep: Sequence[str] = (),
    drop_record: bool = True,
) -> pd.DataFrame:
    """Replace account identities with stable pseudonyms, for sharing a dataset.

    ``author_id``, ``author_handle`` and ``author_name`` become the same
    pseudonym (a salted hash of the account), so analyses by account still
    work; handles mentioned in the text (``@name``) are replaced too, and the
    post's ``url`` and ``source_record`` (which name the account) are removed.
    Keep the salt secret: with it, pseudonyms can be recomputed.

    Parameters
    ----------
    posts
        A post table.
    salt
        A secret string, the same for every table of a study.
    keep
        Handles to leave as they are: public institutions or public figures
        whose identity is part of the analysis.
    drop_record
        Remove ``source_record``.

    """
    import re

    d = posts.copy()
    kept = {k.lstrip("@").lower() for k in keep}
    handles = d["author_handle"].astype("string").str.lstrip("@").str.lower()
    # Handles first, so that an author and the mentions of that author get the same pseudonym.
    key = handles.astype(object).where(handles.notna(), d["author_id"])
    is_kept = handles.isin(kept).fillna(False).astype(bool)
    pseudo = key.map(lambda v: _hash(v, salt))
    for c in ("author_id", "author_handle", "author_name"):
        d[c] = d[c].where(is_kept, pseudo)

    def mentions(t: Any) -> Any:
        if not isinstance(t, str):
            return t
        return re.sub(
            r"@([A-Za-z0-9_.\-]+)",
            lambda m: (
                m.group(0) if m.group(1).lower() in kept else "@" + str(_hash(m.group(1).lower(), salt))
            ),
            t,
        )

    d["text"] = d["text"].map(mentions)
    d["url"] = d["url"].mask(~is_kept)
    if drop_record:
        d["source_record"] = None
    return d
