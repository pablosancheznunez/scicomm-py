"""Press releases: EurekAlert and the press offices of research centres and universities.

Press releases sit between a study and the news: many news items rewrite them,
and exaggerations often start there (Sumner et al., 2014). scicomm reads them
into the post table (``platform`` ``news``, ``kind`` ``press_release``,
``author_handle`` the institution that issued them), so that
:func:`scicomm.release_coverage`, :func:`scicomm.churnalism` and
:func:`scicomm.chain_mentions` can follow a study from the release to the
news and to social media.

* :func:`eurekalert` reads EurekAlert's public sitemaps (every release since
  July 2021, by month, with title, date, language and subjects) and, if asked,
  each release page: institution, journal, title and date of the article, its
  DOI, the release category (peer-reviewed publication, meeting, ...), the
  method and subject of research, the conflict of interest statement and the
  text. EurekAlert's robots.txt allows these pages; requests are spaced.
* :data:`PRESS_OFFICES`: feeds of Spanish research press offices (CNIO, CNIC,
  CSIC, Universidad de Granada), read with :func:`press_office_releases`. Add
  others with :func:`scicomm.read_feed`.

AlphaGalileo, the European service, requires an account and is not read.
"""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from collections.abc import Iterable, Sequence
from datetime import date, datetime
from difflib import SequenceMatcher
from typing import Any

import pandas as pd

from . import _net
from ._core import http
from .links import extract_dois
from .news import _extract, _feed, _iso, _strip, read_feed
from .schema import combine, conform, to_json, utc_now

__all__ = [
    "EUREKALERT",
    "PRESS_OFFICES",
    "doi_from_title",
    "eurekalert",
    "press_office_releases",
    "release_details",
]

EUREKALERT = "https://www.eurekalert.org"

PRESS_OFFICES: dict[str, dict[str, str]] = {
    "cnio": _feed("CNIO: noticias", "https://www.cnio.es/feed/", "es", "ES", "press_office"),
    "cnic": _feed("CNIC: news", "https://www.cnic.es/es/rss.xml", "es", "ES", "press_office"),
    "csic": _feed("CSIC: actualidad", "https://www.csic.es/es/rss.xml", "es", "ES", "press_office"),
    "ugr": _feed(
        "Universidad de Granada: Canal UGR", "https://canal.ugr.es/feed/", "es", "ES", "press_office"
    ),
}

RELEASE_COLUMNS = [
    "institution",
    "journal",
    "article_title",
    "article_date",
    "doi",
    "release_category",
    "release_time",
    "subjects",
    "method",
    "research_subject",
    "coi_statement",
]

_NS = {
    "s": "http://www.sitemaps.org/schemas/sitemap/0.9",
    "n": "http://www.google.com/schemas/sitemap-news/0.9",
}


def _months(since: str | date | datetime, until: str | date | datetime | None) -> list[str]:
    start = pd.Timestamp(since).to_period("M")
    end = pd.Timestamp(until if until is not None else pd.Timestamp.now()).to_period("M")
    return [str(p) for p in pd.period_range(start, end, freq="M")]


def _sitemap_rows(body: bytes) -> list[dict[str, Any]]:
    root = ET.fromstring(body)
    rows = []
    for url in root.findall("s:url", _NS):
        loc = url.findtext("s:loc", default="", namespaces=_NS)
        news = url.find("n:news", _NS)
        if news is None or not loc:
            continue
        rid = loc.rstrip("/").rsplit("/", 1)[-1]
        subjects = [s.strip().strip("/") for s in (news.findtext("n:keywords", "", _NS) or "").split(",")]
        rows.append(
            {
                "platform": "news",
                "post_id": f"eurekalert:{rid}",
                "url": loc,
                "author_id": "eurekalert",
                "author_handle": "eurekalert",
                "author_name": "EurekAlert!",
                "created_at": _iso(news.findtext("n:publication_date", None, _NS)),
                "title": news.findtext("n:title", None, _NS),
                "lang": news.findtext("n:publication/n:language", None, _NS),
                "kind": "press_release",
                "hashtags": " ".join(s.rsplit("/", 1)[-1].lower().replace(" ", "_") for s in subjects if s)
                or None,
                "query": "eurekalert",
                "retrieved_at": utc_now(),
                "source_record": to_json({"subjects": [s for s in subjects if s]}),
            }
        )
    return rows


def _data_layer(html: str) -> dict[str, Any]:
    i = html.find("dataLayer")
    start = html.find("{", i) if i >= 0 else -1
    if start < 0:
        return {}
    depth = 0
    for k in range(start, len(html)):
        depth += html[k] == "{"
        depth -= html[k] == "}"
        if depth == 0:
            try:
                return dict(json.loads(html[start : k + 1]))
            except ValueError:
                return {}
    return {}


def _labelled(html: str, label: str) -> str | None:
    m = re.search(re.escape(label) + r"\s*</[^>]+>\s*(?:<[^>]+>\s*)*([^<]+)", html)
    value = m.group(1).strip() if m else None
    return value if value and value.lower() != "not applicable" else None


def release_details(html: str) -> dict[str, Any]:
    """The metadata and text of one EurekAlert release page."""
    layer = _data_layer(html)
    rep = layer.get("ea_report") or {}
    body, links, _ = _extract(html)
    near = html[html.find("DOI") - 20 : html.find("DOI") + 200] if "DOI" in html else ""
    dois = extract_dois(" ".join([near, *links])) or extract_dois(
        " ".join(re.findall(r'href="([^"]+)"', html))
    )
    when = rep.get("public_release_date")
    return {
        "institution": rep.get("owner_name")
        or (layer.get("page") or {}).get("pageInfo", {}).get("author")
        or None,
        "journal": rep.get("journal_name") or None,
        "meeting": rep.get("meeting_name") or None,
        "article_title": _labelled(html, "Article Title"),
        "article_date": _iso(_labelled(html, "Article Publication Date")),
        "doi": dois[0] if dois else None,
        "release_category": rep.get("release_category") or None,
        "release_time": _iso(when + " -0500") if isinstance(when, str) and when else None,
        "method": _labelled(html, "Method of Research"),
        "research_subject": _labelled(html, "Subject of Research"),
        "coi_statement": _labelled(html, "COI Statement"),
        "headline": rep.get("headline") or None,
        "text": body,
        "links": " ".join(links) or None,
    }


def doi_from_title(title: str, journal: str | None = None) -> str | None:
    """The DOI of an article found in Crossref by its title (and journal), if the title matches closely."""
    params: dict[str, Any] = {"query.bibliographic": title, "rows": 3, "select": "DOI,title,container-title"}
    try:
        data = _net.get_json("https://api.crossref.org/works", params, delay=1.0, cache=True)
    except http.SourceError:
        return None
    want = re.sub(r"\W+", " ", title.lower()).strip()
    for item in (data.get("message") or {}).get("items") or []:
        got = re.sub(r"\W+", " ", re.sub(r"<[^>]+>", " ", " ".join(item.get("title") or [])).lower()).strip()
        same_journal = not journal or any(
            journal.lower() in c.lower() or c.lower() in journal.lower()
            for c in item.get("container-title") or []
        )
        if got and SequenceMatcher(None, want, got).ratio() >= 0.92 and same_journal:
            return str(item["DOI"]).lower()
    return None


def eurekalert(
    since: str | date | datetime,
    until: str | date | datetime | None = None,
    *,
    subjects: str | Sequence[str] | None = None,
    query: str | None = None,
    language: str | None = None,
    details: bool = True,
    max_results: int | None = 500,
) -> pd.DataFrame:
    """Press releases published in EurekAlert between ``since`` and ``until``.

    Parameters
    ----------
    since, until
        Period (from July 2021); EurekAlert's sitemaps go by month.
    subjects
        Keep releases whose EurekAlert subjects contain any of these words,
        such as ``"Vaccines"``, ``"Psychology"``, ``"Climate change"``.
    query
        Keep releases whose title matches this regular expression (case
        ignored).
    language
        Keep releases in this language (``"en"``, ``"es"``...).
    details
        Read each release page (one request every two seconds): institution,
        journal, article title and date, DOI, category, method, conflicts of
        interest and text.
    max_results
        At most this many releases, the newest first (``None`` for all).

    Returns
    -------
    pandas.DataFrame
        Post table rows (``kind`` ``press_release``; with ``details``,
        ``author_handle`` the institution and ``created_at`` the release
        time), plus ``institution``, ``journal``, ``article_title``,
        ``article_date``, ``doi``, ``release_category``, ``release_time``,
        ``subjects``, ``method``, ``research_subject`` and
        ``coi_statement``.

    """
    rows: list[dict[str, Any]] = []
    t0 = pd.Timestamp(since, tz="UTC") if pd.Timestamp(since).tzinfo is None else pd.Timestamp(since)
    t1 = pd.Timestamp(until, tz="UTC") if until is not None and pd.Timestamp(until).tzinfo is None else until
    for month in _months(since, until):
        res = http.get(
            f"{EUREKALERT}/sitemap/{month}/sitemap.xml", delay=2.0, cache=month < str(pd.Timestamp.now())[:7]
        )
        if not res.ok:
            continue
        rows.extend(_sitemap_rows(res.body))
    d = conform(rows)
    d["subjects"] = [json.loads(r).get("subjects") if isinstance(r, str) else [] for r in d["source_record"]]
    when = pd.to_datetime(d["created_at"], utc=True, errors="coerce")
    keep = (when >= t0) & ((when <= pd.Timestamp(t1) + pd.Timedelta(days=1)) if t1 is not None else True)
    if subjects:
        wanted = [subjects.lower()] if isinstance(subjects, str) else [s.lower() for s in subjects]
        keep &= d["subjects"].map(lambda ss: any(w in s.lower() for s in ss for w in wanted))
    if query:
        keep &= d["title"].fillna("").str.contains(query, case=False, regex=True)
    if language:
        keep &= d["lang"] == language
    d = d[keep].assign(_t=when[keep]).sort_values("_t", ascending=False).drop(columns="_t")
    if max_results is not None:
        d = d.head(max_results)
    d = d.reset_index(drop=True)
    d["subjects"] = d["subjects"].map(lambda ss: "; ".join(ss) or None)
    for c in RELEASE_COLUMNS:
        if c not in d:
            d[c] = None
    if not details or d.empty:
        return d
    for i, url in enumerate(d["url"]):
        res = http.get(url, delay=2.0, cache=True)
        if not res.ok:
            continue
        info = release_details(res.body.decode("utf-8", "replace"))
        for c in RELEASE_COLUMNS:
            if c in info and info[c] is not None:
                d.loc[i, c] = info[c]
        d.loc[i, "text"] = info["text"]
        d.loc[i, "links"] = info["links"]
        if info["institution"]:
            d.loc[i, "author_handle"] = info["institution"]
            d.loc[i, "author_name"] = info["institution"]
        if info["release_time"]:
            d.loc[i, "created_at"] = info["release_time"]
        if not info["doi"] and info["article_title"]:
            d.loc[i, "doi"] = doi_from_title(info["article_title"], info["journal"])
    return d


def press_office_releases(keys: str | Iterable[str] | None = None) -> pd.DataFrame:
    """Read the feeds of :data:`PRESS_OFFICES` (all by default), with ``kind`` ``press_release``."""
    wanted = list(PRESS_OFFICES) if keys is None else [keys] if isinstance(keys, str) else list(keys)
    tables = []
    for k in wanted:
        spec = PRESS_OFFICES[k]
        try:
            t = read_feed(spec["url"], source=k, lang=spec["lang"])
        except (http.SourceError, ET.ParseError):
            continue
        tables.append(t.assign(kind="press_release", author_name=spec["name"]))
    d = combine(*tables) if tables else conform([])
    d["text"] = d["text"].map(_strip)
    return d
