"""Posts from platforms, in one table.

* **YouTube**: the YouTube Data API v3 (needs a free API key from Google
  Cloud, in ``YOUTUBE_API_KEY`` or ``api_key=``): searches, videos, channels
  and comments.
* **Bluesky**: the public AT Protocol interface. Author feeds and threads are
  open; search may need a session (``bluesky_login()`` with an app password).
* **Mastodon**: any instance's public interface. Hashtag timelines and
  account posts are open; full-text search needs an access token of an
  account on that instance (``MASTODON_TOKEN``).
* **Exports**: TikTok's Research API, Meta's Content Library (Instagram,
  Facebook), X, Reddit or any CSV or JSON, mapped onto the same columns
  with :func:`read_posts`. These platforms give research access by
  application only; scicomm reads what they let you export.

Every function returns the table of :mod:`scicomm.schema`. Respect each
platform's terms: they usually forbid sharing the raw records, which is why
:func:`~scicomm.schema.pseudonymise` exists.
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import warnings
from collections.abc import Iterable, Mapping, Sequence
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

import pandas as pd

from . import _net
from ._core import http
from .schema import conform, to_json, utc_now

__all__ = [
    "PRESETS",
    "bluesky_author",
    "bluesky_login",
    "bluesky_search",
    "bluesky_thread",
    "mastodon_account",
    "mastodon_hashtag",
    "mastodon_search",
    "read_posts",
    "youtube_comments",
    "youtube_search",
    "youtube_videos",
]

YOUTUBE = "https://www.googleapis.com/youtube/v3"
BSKY_PUBLIC = "https://public.api.bsky.app/xrpc"
BSKY_PDS = "https://bsky.social/xrpc"

_HASHTAG = re.compile(r"(?<![\w#])#(\w{2,})", re.UNICODE)
_URL = re.compile(r"https?://[^\s<>\"')\]]+")


def hashtags(text: Any) -> str | None:
    """Hashtags of a text, separated by spaces, without #."""
    if not isinstance(text, str):
        return None
    tags = list(dict.fromkeys(t.lower() for t in _HASHTAG.findall(text)))
    return " ".join(tags) or None


def urls(text: Any) -> list[str]:
    """Links written in a text."""
    if not isinstance(text, str):
        return []
    return [u.rstrip(".,;:!?") for u in _URL.findall(text)]


# YouTube ------------------------------------------------------------------------------------


def _key(api_key: str | None) -> str:
    key = api_key or os.environ.get("YOUTUBE_API_KEY")
    if not key:
        raise ValueError("The YouTube Data API needs a key: api_key= or the YOUTUBE_API_KEY variable.")
    return key


def _iso_duration(v: Any) -> float | None:
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", str(v or ""))
    if not m or not any(m.groups()):
        return None
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return float(((d * 24 + h) * 60 + mi) * 60 + s)


def _yt_video_row(item: Mapping[str, Any], query: str | None) -> dict[str, Any]:
    sn = item.get("snippet") or {}
    st = item.get("statistics") or {}
    vid = item["id"] if isinstance(item.get("id"), str) else (item.get("id") or {}).get("videoId")
    desc = sn.get("description")
    thumbs = sn.get("thumbnails") or {}
    thumb = next((thumbs[k]["url"] for k in ("maxres", "high", "medium", "default") if k in thumbs), None)
    return {
        "platform": "youtube",
        "post_id": vid,
        "url": f"https://www.youtube.com/watch?v={vid}",
        "author_id": sn.get("channelId"),
        "author_handle": sn.get("channelTitle"),
        "author_name": sn.get("channelTitle"),
        "created_at": sn.get("publishedAt"),
        "title": sn.get("title"),
        "text": desc,
        "lang": sn.get("defaultAudioLanguage") or sn.get("defaultLanguage"),
        "kind": "video",
        "views": st.get("viewCount"),
        "likes": st.get("likeCount"),
        "replies": st.get("commentCount"),
        "duration_s": _iso_duration((item.get("contentDetails") or {}).get("duration")),
        "media_urls": thumb,
        "links": " ".join(urls(desc)) or None,
        "hashtags": hashtags(f"{sn.get('title') or ''} {desc or ''}"),
        "query": query,
        "retrieved_at": utc_now(),
        "source_record": to_json(item),
    }


def youtube_videos(
    ids: Iterable[str], *, api_key: str | None = None, query: str | None = None
) -> pd.DataFrame:
    """Details and statistics of YouTube videos, by id (50 per request)."""
    key = _key(api_key)
    ids = list(dict.fromkeys(ids))
    rows = []
    for i in range(0, len(ids), 50):
        data = _net.get_object(
            f"{YOUTUBE}/videos",
            {"part": "snippet,statistics,contentDetails", "id": ",".join(ids[i : i + 50]), "key": key},
            delay=0.2,
        )
        rows += [_yt_video_row(it, query) for it in data.get("items", [])]
    return conform(rows)


def youtube_search(
    query: str,
    *,
    max_results: int = 200,
    published_after: str | None = None,
    published_before: str | None = None,
    language: str | None = None,
    region: str | None = None,
    order: str = "relevance",
    api_key: str | None = None,
    details: bool = True,
) -> pd.DataFrame:
    """Search YouTube videos.

    Parameters
    ----------
    query
        Search terms, with YouTube's operators (``"climate change" -hoax``).
    max_results
        At most this many videos (YouTube stops at about 500 per query).
    published_after, published_before
        Dates as ``YYYY-MM-DD`` or ISO 8601.
    language, region
        ``relevanceLanguage`` (``"es"``) and ``regionCode`` (``"ES"``).
    order
        ``relevance``, ``date``, ``viewCount`` or ``rating``.
    api_key
        YouTube Data API key; by default ``YOUTUBE_API_KEY``. A search costs
        100 units of the daily quota of 10,000.
    details
        Also fetch statistics and duration (one more request per 50 videos).

    Notes
    -----
    Search results depend on YouTube's ranking and change over time: save
    ``retrieved_at`` and the query with the data, and describe the search as
    a sample, not a census.

    """
    key = _key(api_key)

    def stamp(v: str | None) -> str | None:
        return None if v is None else (v if "T" in v else f"{v}T00:00:00Z")

    found: list[dict[str, Any]] = []
    token = None
    while len(found) < max_results:
        data = _net.get_object(
            f"{YOUTUBE}/search",
            {
                "part": "snippet",
                "type": "video",
                "q": query,
                "maxResults": min(50, max_results - len(found)),
                "pageToken": token,
                "order": order,
                "publishedAfter": stamp(published_after),
                "publishedBefore": stamp(published_before),
                "relevanceLanguage": language,
                "regionCode": region,
                "key": key,
            },
            delay=0.2,
        )
        found += data.get("items", [])
        token = data.get("nextPageToken")
        if not token or not data.get("items"):
            break
    if details and found:
        return youtube_videos([it["id"]["videoId"] for it in found], api_key=key, query=query)
    return conform([_yt_video_row(it, query) for it in found])


def youtube_comments(
    video_ids: Iterable[str],
    *,
    max_per_video: int = 500,
    order: str = "relevance",
    api_key: str | None = None,
) -> pd.DataFrame:
    """Top-level comments of YouTube videos (``kind="comment"``, ``parent_id`` the video).

    ``video_ids`` are ids or links (``watch?v=``, ``youtu.be/``, ``shorts/``).
    A warning says which videos gave no comments, or only some, because YouTube
    refused: comments turned off, or the daily quota used up.
    """
    key = _key(api_key)
    rows = []
    refused: list[str] = []
    for vid in (youtube_id(v) for v in video_ids):
        token, n = None, 0
        while n < max_per_video:
            try:
                data = _net.get_object(
                    f"{YOUTUBE}/commentThreads",
                    {
                        "part": "snippet",
                        "videoId": vid,
                        "maxResults": min(100, max_per_video - n),
                        "pageToken": token,
                        "order": order,
                        "textFormat": "plainText",
                        "key": key,
                    },
                    delay=0.2,
                )
            except http.SourceError:  # comments turned off, or no quota left
                refused.append(vid)
                break
            for it in data.get("items", []):
                top = (it.get("snippet") or {}).get("topLevelComment") or {}
                sn = top.get("snippet") or {}
                rows.append(
                    {
                        "platform": "youtube",
                        "post_id": top.get("id"),
                        "url": f"https://www.youtube.com/watch?v={vid}&lc={top.get('id')}",
                        "author_id": (sn.get("authorChannelId") or {}).get("value"),
                        "author_handle": sn.get("authorDisplayName"),
                        "author_name": sn.get("authorDisplayName"),
                        "created_at": sn.get("publishedAt"),
                        "text": sn.get("textDisplay"),
                        "kind": "comment",
                        "parent_id": f"youtube:{vid}",
                        "likes": sn.get("likeCount"),
                        "replies": (it.get("snippet") or {}).get("totalReplyCount"),
                        "hashtags": hashtags(sn.get("textDisplay")),
                        "links": " ".join(urls(sn.get("textDisplay"))) or None,
                        "retrieved_at": utc_now(),
                        "source_record": to_json(it),
                    }
                )
                n += 1
            token = data.get("nextPageToken")
            if not token:
                break
    if refused:
        warnings.warn(
            f"YouTube refused the comments of {len(refused)} video(s), which are missing or incomplete "
            f"(comments turned off, or the daily quota used up): {', '.join(refused[:10])}",
            stacklevel=2,
        )
    return conform(rows)


# Bluesky ------------------------------------------------------------------------------------

_SESSION: dict[str, str] = {}


def bluesky_login(handle: str | None = None, app_password: str | None = None) -> None:
    """Open a Bluesky session, needed by search.

    Use an *app password* (Settings > Privacy and security > App passwords),
    never the account password. By default they are read from
    ``BLUESKY_HANDLE`` and ``BLUESKY_APP_PASSWORD``. The token is kept in
    memory only.
    """
    handle = handle or os.environ.get("BLUESKY_HANDLE")
    pw = app_password or os.environ.get("BLUESKY_APP_PASSWORD")
    if not handle or not pw:
        raise ValueError("bluesky_login() needs a handle and an app password.")
    data = http.post_json(
        f"{BSKY_PDS}/com.atproto.server.createSession",
        {"identifier": handle, "password": pw},
        headers={"User-Agent": _net.user_agent()},
    )
    if not isinstance(data, dict) or not data.get("accessJwt"):
        raise http.SourceError("Bluesky did not open the session.")
    _SESSION.clear()
    _SESSION["token"] = data["accessJwt"]


def _bsky(method: str, params: Mapping[str, Any]) -> Any:
    if "token" in _SESSION:
        return _net.get_object(
            f"{BSKY_PDS}/{method}",
            params,
            headers={"Authorization": f"Bearer {_SESSION['token']}"},
            delay=0.5,
        )
    try:
        return _net.get_object(f"{BSKY_PUBLIC}/{method}", params, delay=0.5)
    except http.SourceError as e:
        if "HTTP 403" in str(e) or "HTTP 401" in str(e):
            raise http.SourceError(
                f"Bluesky refused {method} without a session: call scicomm.bluesky_login() "
                "with an app password first."
            ) from e
        raise


def _bsky_row(post: Mapping[str, Any], query: str | None, kind: str | None = None) -> dict[str, Any]:
    rec = post.get("record") or {}
    author = post.get("author") or {}
    uri = str(post.get("uri") or "")
    rkey = uri.rsplit("/", 1)[-1]
    handle = author.get("handle")
    links: list[str] = []
    for facet in rec.get("facets") or []:
        for f in facet.get("features") or []:
            if str(f.get("$type", "")).endswith("#link") and f.get("uri"):
                links.append(f["uri"])
    embed = post.get("embed") or {}
    media: list[str] = []
    for e in [embed, embed.get("media") or {}]:
        for img in e.get("images") or []:
            if img.get("fullsize") or img.get("thumb"):
                media.append(img.get("fullsize") or img.get("thumb"))
        ext = e.get("external") or {}
        if ext.get("uri"):
            links.append(ext["uri"])
        if ext.get("thumb"):
            media.append(ext["thumb"])
    text = rec.get("text")
    links += [u for u in urls(text) if u not in links]
    reply = rec.get("reply") or {}
    parent = (reply.get("parent") or {}).get("uri")
    if kind is None:
        kind = "reply" if parent else ("quote" if "record" in str(embed.get("$type", "")) else "post")
    return {
        "platform": "bluesky",
        "post_id": uri,
        "url": f"https://bsky.app/profile/{handle}/post/{rkey}" if handle else None,
        "author_id": author.get("did"),
        "author_handle": handle,
        "author_name": author.get("displayName"),
        "created_at": rec.get("createdAt") or post.get("indexedAt"),
        "text": text,
        "lang": " ".join(rec.get("langs") or []) or None,
        "kind": kind,
        "parent_id": f"bluesky:{parent}" if parent else None,
        "likes": post.get("likeCount"),
        "shares": post.get("repostCount"),
        "replies": post.get("replyCount"),
        "quotes": post.get("quoteCount"),
        "media_urls": " ".join(dict.fromkeys(media)) or None,
        "links": " ".join(dict.fromkeys(links)) or None,
        "hashtags": hashtags(text),
        "query": query,
        "retrieved_at": utc_now(),
        "source_record": to_json(post),
    }


# Mastodon -------------------------------------------------------------------------------


class _Html(HTMLParser):
    """Text and links of a Mastodon status, whose content is HTML; shortened links are written in full."""

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self.links: list[str] = []
        self._in_link = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if tag == "br":
            self.parts.append("\n")
        elif tag == "p" and self.parts:
            self.parts.append("\n\n")
        elif tag == "a":
            cls = a.get("class") or ""
            href = a.get("href")
            if href and "mention" not in cls and "hashtag" not in cls:
                self.links.append(href)
                self.parts.append(href)
                self._in_link = True

    def handle_endtag(self, tag: str) -> None:
        if tag == "a":
            self._in_link = False

    def handle_data(self, data: str) -> None:
        if not self._in_link:
            self.parts.append(data)


def _html_text(content: str | None) -> tuple[str | None, list[str]]:
    if not content:
        return None, []
    h = _Html()
    h.feed(content)
    text = re.sub(r"[ \t]+\n", "\n", "".join(h.parts)).strip()
    return text or None, list(dict.fromkeys(h.links))


def _masto_row(status: Mapping[str, Any], instance: str, query: str | None) -> dict[str, Any]:
    boost = status.get("reblog")
    st = boost or status
    acct = st.get("account") or {}
    text, links = _html_text(st.get("content"))
    if st.get("spoiler_text"):
        text = f"{st['spoiler_text']}\n\n{text or ''}".strip()
    card = st.get("card") or {}
    if card.get("url"):
        links.append(card["url"])
    media = [m.get("url") or m.get("preview_url") for m in st.get("media_attachments") or []]
    if card.get("image"):
        media.append(card["image"])
    tags = " ".join(t.get("name", "") for t in st.get("tags") or []) or hashtags(text)
    parent = st.get("in_reply_to_id")
    handle = acct.get("acct")
    if handle and "@" not in handle:
        handle = f"{handle}@{instance}"
    return {
        "platform": "mastodon",
        "post_id": st.get("uri") or st.get("id"),
        "url": st.get("url") or st.get("uri"),
        "author_id": acct.get("url") or acct.get("id"),
        "author_handle": handle,
        "author_name": acct.get("display_name") or acct.get("username"),
        "author_followers": acct.get("followers_count"),
        "created_at": st.get("created_at"),
        "text": text,
        "lang": st.get("language"),
        "kind": "repost" if boost else ("reply" if parent else ("quote" if st.get("quote") else "post")),
        "parent_id": f"mastodon:{instance}/{parent}" if parent else None,
        "likes": st.get("favourites_count"),
        "shares": st.get("reblogs_count"),
        "replies": st.get("replies_count"),
        "quotes": st.get("quotes_count"),
        "media_urls": " ".join(dict.fromkeys(u for u in media if u)) or None,
        "links": " ".join(dict.fromkeys(links)) or None,
        "hashtags": tags or None,
        "query": query,
        "retrieved_at": utc_now(),
        "source_record": to_json(status),
    }


def _instance(instance: str) -> str:
    return instance.replace("https://", "").replace("http://", "").strip("/")


def _masto_pages(
    instance: str,
    path: str,
    params: Mapping[str, Any],
    query: str,
    max_results: int,
    since: str | None,
    token: str | None = None,
    key: str | None = None,
) -> pd.DataFrame:
    host = _instance(instance)
    headers = {"Authorization": f"Bearer {token}"} if token else None
    limit_from = pd.to_datetime(since, utc=True) if since else None
    rows: list[dict[str, Any]] = []
    max_id = None
    while len(rows) < max_results:
        p = {**params, "limit": min(40, max_results - len(rows)), "max_id": max_id}
        data = _net.get_json(f"https://{host}{path}", p, headers=headers, delay=1.0)
        items = data.get(key) if key and isinstance(data, dict) else data
        if items is not None and not isinstance(items, list):
            raise http.SourceError(f"{host} did not return the answer expected.")
        if not items:
            break
        stop = False
        for st in items:
            if limit_from is not None and pd.Timestamp(st.get("created_at")) < limit_from:
                stop = True
                break
            rows.append(_masto_row(st, host, query))
        max_id = items[-1].get("id")
        if stop or key:  # search results come in one page per offset; keep it simple
            break
    return conform(rows[:max_results])


def mastodon_hashtag(
    tag: str, *, instance: str = "mastodon.social", max_results: int = 400, since: str | None = None
) -> pd.DataFrame:
    """Public posts with a hashtag, as an instance sees them (its own and federated posts), newest first.

    Parameters
    ----------
    tag
        Hashtag, with or without ``#``.
    instance
        The server asked (``mastodon.social``, ``fediscience.org``...). Each
        instance only knows the posts that reached it, so results differ
        between instances: record which one you used.
    max_results
        Most posts returned.
    since
        Oldest date wanted (ISO 8601); paging stops there.

    """
    t = tag.lstrip("#")
    return _masto_pages(
        instance, f"/api/v1/timelines/tag/{t}", {}, f"#{t}@{_instance(instance)}", max_results, since
    )


def mastodon_account(
    acct: str,
    *,
    instance: str = "mastodon.social",
    max_results: int = 400,
    since: str | None = None,
    include_boosts: bool = False,
    include_replies: bool = True,
) -> pd.DataFrame:
    """Posts of a Mastodon account (``name`` or ``name@server``), newest first; open without a token."""
    host = _instance(instance)
    found = _net.get_object(f"https://{host}/api/v1/accounts/lookup", {"acct": acct}, delay=1.0)
    if not found.get("id"):
        raise http.SourceError(f"{host} does not know the account {acct}.")
    params = {
        "exclude_reblogs": "false" if include_boosts else "true",
        "exclude_replies": "false" if include_replies else "true",
    }
    return _masto_pages(
        host, f"/api/v1/accounts/{found['id']}/statuses", params, f"account:{acct}", max_results, since
    )


def mastodon_search(
    query: str, *, instance: str = "mastodon.social", token: str | None = None, max_results: int = 40
) -> pd.DataFrame:
    """Full-text search of posts on a Mastodon instance; needs an access token of an account there.

    Create the token in the instance's settings (Development, scope ``read``)
    and keep it in ``MASTODON_TOKEN``. Instances index only posts that opted
    in to search, so this is a small sample: prefer :func:`mastodon_hashtag`
    for most studies.
    """
    tok = token or os.environ.get("MASTODON_TOKEN")
    if not tok:
        raise ValueError("Mastodon search needs an access token: token= or MASTODON_TOKEN.")
    return _masto_pages(
        instance,
        "/api/v2/search",
        {"q": query, "type": "statuses"},
        query,
        max_results,
        None,
        tok,
        "statuses",
    )


def bluesky_search(
    query: str,
    *,
    max_results: int = 500,
    since: str | None = None,
    until: str | None = None,
    lang: str | None = None,
    sort: str = "latest",
) -> pd.DataFrame:
    """Search Bluesky posts (``app.bsky.feed.searchPosts``).

    Call :func:`bluesky_login` first if the public interface refuses search.

    Parameters
    ----------
    query
        Search terms (Lucene-like syntax; ``"mRNA" lang:es``...).
    max_results
        At most this many posts.
    since, until
        Dates or ISO 8601 times.
    lang
        Language of the posts (``"es"``).
    sort
        ``latest`` or ``top``.

    """
    rows: list[dict[str, Any]] = []
    cursor = None
    while len(rows) < max_results:
        data = _bsky(
            "app.bsky.feed.searchPosts",
            {
                "q": query,
                "limit": min(100, max_results - len(rows)),
                "cursor": cursor,
                "since": since if since is None or "T" in since else f"{since}T00:00:00Z",
                "until": until if until is None or "T" in until else f"{until}T00:00:00Z",
                "lang": lang,
                "sort": sort,
            },
        )
        posts = data.get("posts", [])
        rows += [_bsky_row(p, query) for p in posts]
        cursor = data.get("cursor")
        if not cursor or not posts:
            break
    return conform(rows)


def bluesky_author(actor: str, *, max_results: int = 500, include_reposts: bool = False) -> pd.DataFrame:
    """Posts of a Bluesky account (handle or DID), newest first; open without a session."""
    rows: list[dict[str, Any]] = []
    cursor = None
    while len(rows) < max_results:
        data = _bsky(
            "app.bsky.feed.getAuthorFeed",
            {"actor": actor, "limit": min(100, max_results - len(rows)), "cursor": cursor},
        )
        feed = data.get("feed", [])
        for item in feed:
            repost = str((item.get("reason") or {}).get("$type", "")).endswith("reasonRepost")
            if repost and not include_reposts:
                continue
            rows.append(_bsky_row(item["post"], f"author:{actor}", "repost" if repost else None))
        cursor = data.get("cursor")
        if not cursor or not feed:
            break
    return conform(rows)


def youtube_id(video: str) -> str:
    """Return the id of a YouTube video from its id or any of its links."""
    video = video.strip()
    m = re.search(r"(?:v=|youtu\.be/|shorts/|embed/|live/)([\w-]{11})", video)
    return m.group(1) if m else video


def bluesky_uri(post: str) -> str:
    """Return the ``at://`` address of a Bluesky post from its address or its bsky.app link."""
    post = post.strip()
    m = re.match(r"https?://bsky\.app/profile/([^/]+)/post/([^/?#]+)", post)
    if not m:
        return post
    actor, rkey = m.groups()
    if not actor.startswith("did:"):
        actor = _bsky("com.atproto.identity.resolveHandle", {"handle": actor})["did"]
    return f"at://{actor}/app.bsky.feed.post/{rkey}"


def bluesky_thread(uri: str, *, depth: int = 10) -> pd.DataFrame:
    """A Bluesky post and its replies, flattened (``parent_id`` links each reply to its parent).

    ``uri`` is the post's ``at://`` address or its bsky.app link.
    """
    uri = bluesky_uri(uri)
    data = _bsky("app.bsky.feed.getPostThread", {"uri": uri, "depth": depth})
    rows: list[dict[str, Any]] = []

    def walk(node: Mapping[str, Any]) -> None:
        if "post" not in node:
            return
        rows.append(_bsky_row(node["post"], f"thread:{uri}"))
        for child in node.get("replies") or []:
            walk(child)

    walk(data.get("thread") or {})
    return conform(rows)


# Exports ------------------------------------------------------------------------------------

PRESETS: dict[str, dict[str, Any]] = {
    "tiktok": {
        "platform": "tiktok",
        "columns": {
            "id": "post_id",
            "video_description": "text",
            "create_time": "created_at",
            "username": "author_handle",
            "region_code": "region",
            "view_count": "views",
            "like_count": "likes",
            "share_count": "shares",
            "comment_count": "replies",
            "video_duration": "duration_s",
            "voice_to_text": "transcript",
            "hashtag_names": "hashtags",
        },
        "url": "https://www.tiktok.com/@{author_handle}/video/{post_id}",
        "epoch": "create_time",
    },
    "meta_instagram": {
        "platform": "instagram",
        "columns": {
            "id": "post_id",
            "text": "text",
            "creation_time": "created_at",
            "post_owner.username": "author_handle",
            "post_owner.name": "author_name",
            "post_owner.id": "author_id",
            "statistics.views": "views",
            "statistics.like_count": "likes",
            "statistics.comment_count": "replies",
            "multimedia": "media_urls",
            "link": "url",
        },
    },
    "meta_facebook": {
        "platform": "facebook",
        "columns": {
            "id": "post_id",
            "text": "text",
            "creation_time": "created_at",
            "post_owner.name": "author_name",
            "post_owner.id": "author_id",
            "statistics.views": "views",
            "statistics.reaction_count": "likes",
            "statistics.share_count": "shares",
            "statistics.comment_count": "replies",
            "link": "url",
        },
    },
    "x": {
        "platform": "x",
        "columns": {
            "id": "post_id",
            "text": "text",
            "created_at": "created_at",
            "author_id": "author_id",
            "author.username": "author_handle",
            "author.name": "author_name",
            "public_metrics.like_count": "likes",
            "public_metrics.retweet_count": "shares",
            "public_metrics.reply_count": "replies",
            "public_metrics.quote_count": "quotes",
            "public_metrics.impression_count": "views",
            "lang": "lang",
        },
        "url": "https://x.com/{author_handle}/status/{post_id}",
    },
    "reddit": {
        "platform": "reddit",
        "columns": {
            "id": "post_id",
            "title": "title",
            "selftext": "text",
            "body": "text",
            "created_utc": "created_at",
            "author": "author_handle",
            "score": "likes",
            "num_comments": "replies",
            "permalink": "url",
            "url": "links",
        },
        "epoch": "created_utc",
    },
    "mediacloud": {
        "platform": "news",
        "columns": {
            "id": "post_id",
            "title": "title",
            "url": "url",
            "publish_date": "created_at",
            "media_name": "author_handle",
            "media_url": "author_id",
            "language": "lang",
        },
    },
}


def _flat(records: list[Any]) -> pd.DataFrame:
    return pd.json_normalize(records) if records else pd.DataFrame()


def _read_any(path: Path) -> pd.DataFrame:
    suf = path.suffix.lower()
    if suf in (".jsonl", ".ndjson"):
        return _flat([json.loads(line) for line in path.read_text("utf-8").splitlines() if line.strip()])
    if suf == ".json":
        data = json.loads(path.read_text("utf-8"))
        if isinstance(data, Mapping):
            for k in ("data", "videos", "posts", "items", "results"):
                if isinstance(data.get(k), list):
                    data = data[k]
                    break
        rows = data if isinstance(data, list) else [data]
        if not all(isinstance(r, Mapping) for r in rows):
            raise ValueError(f"{path.name} does not hold a list of posts")
        return _flat(rows)
    if suf in (".xlsx", ".xls"):
        return pd.read_excel(path)
    if suf == ".parquet":
        return pd.read_parquet(path)
    from ._core.columns import read_spreadsheet

    return read_spreadsheet(path)  # any separator and encoding, as spreadsheets save them


def _iso_time(value: Any) -> Any:
    """Write a date as people type it (2024-03-01 10:00, 02/03/2024) in ISO 8601, UTC; days come first."""
    text = str(value).strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", text):
        return text
    try:
        when = pd.to_datetime(text, utc=True, dayfirst=not re.match(r"\d{4}-", text))
    except (ValueError, TypeError, OverflowError):
        return value
    return when.strftime("%Y-%m-%dT%H:%M:%SZ")


def read_posts(
    source: str | Path | pd.DataFrame | Sequence[str | Path],
    *,
    preset: str | None = None,
    platform: str | None = None,
    columns: Mapping[str, str] | None = None,
    query: str | None = None,
) -> pd.DataFrame:
    """Read posts exported from a platform's research tool (CSV, JSON, JSON lines, Excel, Parquet).

    Columns that are not mapped are kept in ``source_record``.

    Parameters
    ----------
    source
        Files or a table.
    preset
        Column mapping of a known export: ``tiktok`` (Research API),
        ``meta_instagram`` and ``meta_facebook`` (Content Library), ``x``
        (API v2 with author expansion) or ``reddit``. See :data:`PRESETS`.
    platform
        Platform name, when there is no preset.
    columns
        Extra or overriding mapping ``{export column: scicomm column}``;
        nested JSON fields are written with dots (``author.username``).
    query
        Recorded in ``query``.

    """
    if preset and preset not in PRESETS:
        raise ValueError(f"Unknown preset {preset!r}; known: {sorted(PRESETS)}")
    spec = dict(PRESETS[preset]) if preset else {"columns": {}}
    mapping = {**spec.get("columns", {}), **(columns or {})}
    if isinstance(source, pd.DataFrame):
        raw = source.copy()
    else:
        paths = [source] if isinstance(source, str | Path) else list(source)
        raw = pd.concat([_read_any(Path(p)) for p in paths], ignore_index=True)
    epoch = spec.get("epoch")
    if epoch and epoch in raw:
        raw[epoch] = pd.to_datetime(
            pd.to_numeric(raw[epoch], errors="coerce"), unit="s", utc=True
        ).dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    rows = []
    for number, rec in enumerate(raw.to_dict("records"), start=1):
        row: dict[str, Any] = {}
        for src, dst in mapping.items():
            v = rec.get(src)
            if v is None or (isinstance(v, float) and pd.isna(v)):
                continue
            if isinstance(v, list):
                v = " ".join(str(x.get("url", x)) if isinstance(x, Mapping) else str(x) for x in v)
            row.setdefault(dst, v)
        row["platform"] = platform or spec.get("platform") or "other"
        row.setdefault("post_id", str(number))  # a table without identifiers: its row number
        if "created_at" in row:
            row["created_at"] = _iso_time(row["created_at"])
        if "url" not in row and spec.get("url") and row.get("post_id") is not None:
            with contextlib.suppress(KeyError):
                row["url"] = spec["url"].format(**row)
        text = row.get("text")
        row.setdefault("hashtags", hashtags(text))
        row.setdefault("links", " ".join(urls(text)) or None)
        if "transcript" in row:
            row["text"] = f"{text or ''}\n\n[transcript] {row.pop('transcript')}".strip()
        row.pop("region", None)
        row["query"] = query
        row["retrieved_at"] = utc_now()
        row["source_record"] = to_json(
            {k: v for k, v in rec.items() if not (isinstance(v, float) and pd.isna(v))}
        )
        rows.append(row)
    return conform(rows)
