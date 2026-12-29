"""More channels of science communication: podcasts, Telegram channels and Wikipedia.

* :func:`podcast_episodes` reads a podcast's RSS feed (episodes, dates,
  durations and audio files); :func:`download_episodes` saves the audio, to
  transcribe locally with :func:`scicomm.transcribe` and analyse like any text.
* :func:`telegram_channel` reads the public web preview of a Telegram channel
  (``t.me/s/<channel>``): messages, dates, views and links. Only public
  channels; respect Telegram's terms and the people in them.
* :func:`wikipedia_citations` finds the Wikipedia articles, in any language,
  that cite each study by its DOI, and :func:`wikipedia_pageviews` how often
  those articles are read (Wikimedia's open interfaces): a measure of the
  public reach of research beyond news and social media.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from datetime import date, datetime
from html import unescape
from pathlib import Path
from typing import Any
from urllib.parse import quote

import pandas as pd

from . import _net
from ._core import http
from .news import _child, _iso, _local, _strip, _text, _xml_root
from .schema import conform, to_json, utc_now

__all__ = [
    "download_episodes",
    "podcast_episodes",
    "telegram_channel",
    "wikipedia_citations",
    "wikipedia_pageviews",
]


def _seconds(v: str | None) -> float | None:
    if not v:
        return None
    parts = v.strip().split(":")
    try:
        nums = [float(p) for p in parts]
    except ValueError:
        return None
    total = 0.0
    for n in nums:
        total = total * 60 + n
    return total


def podcast_episodes(url: str, *, source: str | None = None, lang: str | None = None) -> pd.DataFrame:
    """Episodes of a podcast feed in the post table (``platform`` ``podcast``, ``kind`` ``episode``).

    ``media_urls`` holds the audio file and ``duration_s`` its length; the
    description goes to ``text`` until the episode is transcribed.
    """
    res = http.get(url, delay=1.0)
    if not res.ok:
        raise http.SourceError(f"Podcast feed not available ({res.status or res.error}): {url}")
    root = _xml_root(res.body)
    channel = _child(root, "channel")
    show = _text(_child(channel, "title")) or source or http.host_of(url)
    rows = []
    for it in (e for e in root.iter() if _local(e.tag) == "item"):
        enc = _child(it, "enclosure")
        audio = enc.get("url") if enc is not None else None
        rows.append(
            {
                "platform": "podcast",
                "post_id": _text(_child(it, "guid")) or audio,
                "url": _text(_child(it, "link")) or audio,
                "author_id": source or http.host_of(url),
                "author_handle": source or show,
                "author_name": show,
                "created_at": _iso(_text(_child(it, "pubdate"))),
                "title": _strip(_text(_child(it, "title"))),
                "text": _strip(_text(_child(it, "encoded")) or _text(_child(it, "description", "summary"))),
                "lang": lang or _text(_child(channel, "language")),
                "kind": "episode",
                "duration_s": _seconds(_text(_child(it, "duration"))),
                "media_urls": audio,
                "query": f"podcast:{url}",
                "retrieved_at": utc_now(),
            }
        )
    return conform(rows)


def download_episodes(
    episodes: pd.DataFrame, folder: str | Path, *, max_episodes: int | None = 10
) -> pd.DataFrame:
    """Save the episodes' audio in ``folder``; adds ``audio_file``, for :func:`scicomm.transcribe`."""
    out = Path(folder)
    out.mkdir(parents=True, exist_ok=True)
    d = episodes.head(max_episodes).copy() if max_episodes else episodes.copy()
    files: list[str | None] = []
    for r in d.to_dict("records"):
        audio = r.get("media_urls")
        if not isinstance(audio, str):
            files.append(None)
            continue
        suffix = Path(audio.split("?")[0]).suffix or ".mp3"
        name = re.sub(r"[^\w.-]+", "_", str(r["unit_id"]))[-80:] + suffix
        target = out / name
        if not target.exists():
            res = http.get(audio, delay=1.0)
            if not res.ok:
                files.append(None)
                continue
            target.write_bytes(res.body)
        files.append(str(target))
    d["audio_file"] = files
    return d


_TG_MESSAGE = re.compile(r'data-post="([^"/]+)/(\d+)"')
_TG_TEXT = re.compile(r'class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', re.S)
_TG_TIME = re.compile(r'<time datetime="([^"]+)"')
_TG_VIEWS = re.compile(r'class="tgme_widget_message_views">([^<]+)<')
_TG_HREF = re.compile(r'href="(https?://[^"]+)"')


def _views(v: str | None) -> float | None:
    if not v:
        return None
    v = v.strip().upper()
    mult = 1_000_000 if v.endswith("M") else 1_000 if v.endswith("K") else 1
    try:
        return float(v.rstrip("MK")) * mult
    except ValueError:
        return None


def telegram_channel(
    channel: str,
    *,
    max_results: int = 200,
    since: str | date | datetime | None = None,
) -> pd.DataFrame:
    """Messages of a public Telegram channel, from its web preview, newest first, into the post table."""
    name = channel.removeprefix("https://t.me/").removeprefix("s/").strip("/@ ")
    url = f"https://t.me/s/{name}"
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    stop = pd.to_datetime(since, utc=True) if since is not None else None
    while len(rows) < max_results:
        res = http.get(url, delay=2.0)
        if not res.ok:
            break
        html = res.body.decode("utf-8", "replace")
        blocks = html.split('class="tgme_widget_message_wrap')[1:]
        if not blocks:
            break
        page = []
        for b in blocks:
            m = _TG_MESSAGE.search(b)
            if not m:
                continue
            text_m = _TG_TEXT.search(b)
            raw = text_m.group(1) if text_m else ""
            links = _TG_HREF.findall(raw)
            t = _TG_TIME.search(b)
            page.append(
                {
                    "platform": "telegram",
                    "post_id": f"{m.group(1)}/{m.group(2)}",
                    "url": f"https://t.me/{m.group(1)}/{m.group(2)}",
                    "author_id": m.group(1),
                    "author_handle": m.group(1),
                    "created_at": _iso(t.group(1)) if t else None,
                    "text": _strip(re.sub(r"<br\s*/?>", "\n", raw)),
                    "kind": "post",
                    "views": _views(vm.group(1) if (vm := _TG_VIEWS.search(b)) else None),
                    "links": " ".join(unescape(u) for u in links) or None,
                    "query": f"telegram:{name}",
                    "retrieved_at": utc_now(),
                    "source_record": to_json({"id": int(m.group(2))}),
                }
            )
        if not page:
            break
        page = [r for r in page if r["post_id"] not in seen]
        if not page:
            break
        seen.update(str(r["post_id"]) for r in page)
        ids = [int(str(r["post_id"]).rsplit("/", 1)[1]) for r in page]
        rows.extend(r for _, r in sorted(zip(ids, page, strict=True), key=lambda x: -x[0]))
        oldest = min(ids)
        oldest_time = min((r["created_at"] for r in page if r["created_at"]), default=None)
        if oldest <= 1 or (stop is not None and oldest_time and pd.Timestamp(oldest_time) < stop):
            break
        url = f"https://t.me/s/{name}?before={oldest}"
    d = conform(rows[:max_results])
    if stop is not None:
        d = d[pd.to_datetime(d["created_at"], utc=True, errors="coerce") >= stop].reset_index(drop=True)
    return d


def wikipedia_citations(
    dois: Iterable[str],
    *,
    languages: Sequence[str] = ("es", "en", "ca", "gl", "eu", "pt"),
) -> pd.DataFrame:
    """Wikipedia articles that cite each DOI, in each language: ``doi``, ``lang``, ``page``, ``url``."""
    rows = []
    for doi in dict.fromkeys(str(d).lower() for d in dois if isinstance(d, str) and d):
        for lang in languages:
            params = {
                "action": "query",
                "list": "search",
                "srsearch": f'insource:"{doi}"',
                "srnamespace": 0,
                "srlimit": 50,
                "srprop": "",
                "format": "json",
            }
            try:
                data = _net.get_object(
                    f"https://{lang}.wikipedia.org/w/api.php", params, delay=0.5, cache=True
                )
            except http.SourceError:
                continue
            for hit in (data.get("query") or {}).get("search") or []:
                title = hit.get("title")
                rows.append(
                    {
                        "doi": doi,
                        "lang": lang,
                        "page": title,
                        "url": f"https://{lang}.wikipedia.org/wiki/{quote(str(title).replace(' ', '_'))}",
                    }
                )
    return pd.DataFrame(rows, columns=["doi", "lang", "page", "url"])


def wikipedia_pageviews(
    pages: pd.DataFrame,
    since: str | date | datetime,
    until: str | date | datetime | None = None,
) -> pd.DataFrame:
    """Views of Wikipedia pages (by people, all devices) between two dates.

    ``pages`` has ``lang`` and ``page``, such as :func:`wikipedia_citations`
    gives. Returns the table with ``views`` added (``None`` where Wikimedia
    gives no figure).
    """
    start = pd.Timestamp(since).strftime("%Y%m%d")
    end = pd.Timestamp(until if until is not None else pd.Timestamp.now()).strftime("%Y%m%d")
    out = pages.copy()
    views: list[float | None] = []
    for lang, page in zip(out["lang"], out["page"], strict=True):
        title = quote(str(page).replace(" ", "_"), safe="")
        url = (
            "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
            f"{lang}.wikipedia/all-access/user/{title}/daily/{start}/{end}"
        )
        try:
            data = _net.get_object(url, delay=0.2, cache=True)
        except http.SourceError:
            views.append(None)
            continue
        views.append(float(sum(i.get("views", 0) for i in data.get("items") or [])))
    out["views"] = views
    return out
