"""One table for posts from every platform.

Every source returns the same columns, so posts from YouTube, Bluesky or an
export of TikTok's or Meta's research tools can be combined and analysed
together. ``source_record`` keeps the platform's original record as JSON.
"""

from __future__ import annotations

import hashlib
import json
import re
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


_MENTION = re.compile(
    r"@([A-Za-z0-9_](?:[A-Za-z0-9_.\-]*[A-Za-z0-9_])?(?:@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)+)?)"
)
_ACCOUNT_COLUMNS = ("author_id", "author_handle", "author_name", "outlet")


def _plain_handle(value: Any) -> str:
    return str(value).lstrip("@").lower()


def _hide_mentions(text: Any, salt: str, kept: set[str]) -> Any:
    if not isinstance(text, str):
        return text
    return _MENTION.sub(
        lambda m: m.group(0) if m.group(1).lower() in kept else "@" + str(_hash(m.group(1).lower(), salt)),
        text,
    )


def _names_account(text: str, accounts: Sequence[str]) -> bool:
    low = text.lower()
    return any(re.search(rf"(?<![\w.\-]){re.escape(a)}(?![\w\-])", low) for a in accounts)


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
    work; handles mentioned in the title and text (``@name``) and the account
    in ``query`` are replaced too, and the post's ``url`` and
    ``source_record`` (which name the account) and the ``links`` and
    ``media_urls`` that name it are removed. Keep the salt secret: with it,
    pseudonyms can be recomputed.

    ``unit_id``, ``post_id`` and ``parent_id`` stay, because they join the
    tables of a study: with them anyone can look the post up on its platform
    while it is public, so this is pseudonymisation, not anonymisation.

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
    d = posts.copy()
    kept = {_plain_handle(k) for k in keep}
    handles = d["author_handle"].astype("string").str.lstrip("@").str.lower()
    # Handles first, so that an author and the mentions of that author get the same pseudonym.
    key = handles.astype(object).where(handles.notna(), d["author_id"])
    is_kept = handles.isin(kept).fillna(False).astype(bool)
    pseudo = key.map(lambda v: _hash(v, salt))
    accounts = [
        [_plain_handle(v) for v in pair if isinstance(v, str) and v.strip("@ ")]
        for pair in zip(d["author_handle"], d["author_id"], strict=True)
    ]
    for c in ("author_id", "author_handle", "author_name"):
        d[c] = d[c].where(is_kept, pseudo)
    for c in ("title", "text"):
        if c in d:
            d[c] = d[c].map(lambda t: _hide_mentions(t, salt, kept))
    rows = list(zip(accounts, pseudo, is_kept, strict=True))
    if "query" in d:
        d["query"] = [
            q if keep_it or not isinstance(q, str) else _hide_accounts(q, names, str(code))
            for q, (names, code, keep_it) in zip(d["query"], rows, strict=True)
        ]
    for c in ("links", "media_urls"):
        if c in d:
            d[c] = [
                v
                if keep_it or not isinstance(v, str)
                else " ".join(u for u in v.split() if not _names_account(u, names)) or None
                for v, (names, _, keep_it) in zip(d[c], rows, strict=True)
            ]
    d["url"] = d["url"].mask(~is_kept)
    if drop_record:
        d["source_record"] = None
    return d


def _hide_accounts(text: str, accounts: Sequence[str], code: str) -> str:
    for a in accounts:
        text = re.sub(rf"(?<![\w.\-]){re.escape(a)}(?![\w\-])", code, text, flags=re.IGNORECASE)
    return text


def pseudonymise_results(
    tables: Mapping[str, Any], posts: pd.DataFrame, *, salt: str, keep: Sequence[str] = ()
) -> dict[str, Any]:
    """Give the tables computed from ``posts`` the pseudonyms of :func:`pseudonymise`.

    ``posts`` are the original posts. Columns that name accounts take the
    pseudonym, mentions in titles and texts are replaced, and addresses of
    posts are removed. What is not a table is returned as it is.
    """
    kept = {_plain_handle(k) for k in keep}
    hidden = pseudonymise(posts, salt=salt, keep=keep)
    code: dict[str, Any] = {}
    for c in ("author_name", "author_id", "author_handle"):  # the handle decides if two coincide
        code.update(
            {_plain_handle(a): b for a, b in zip(posts[c], hidden[c], strict=True) if isinstance(a, str)}
        )

    out: dict[str, Any] = {}
    for name, table in tables.items():
        if not isinstance(table, pd.DataFrame):
            out[name] = table
            continue
        d = table.copy()
        for c in d.columns:
            if c in _ACCOUNT_COLUMNS:
                d[c] = d[c].map(lambda v: code.get(_plain_handle(v), v) if isinstance(v, str) else v)
            elif c in ("title", "text"):
                d[c] = d[c].map(lambda v: _hide_mentions(v, salt, kept))
            elif c in ("url", "source_record"):
                d[c] = None
        out[name] = d
    return out
