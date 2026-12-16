"""News: newspapers, news agencies, science magazines and press releases, besides social media.

Four ways in, all into the post table (``platform`` ``news``, ``kind``
``article``, ``author_handle`` the outlet), so that links, research, fidelity,
reproducibility and coding work on news as on posts:

* :func:`news_feeds` and :func:`read_feed`: RSS and Atom feeds. :data:`FEEDS`
  lists feeds of Spanish and international newspapers, agencies, public
  broadcasters, science magazines and press-release portals, checked in
  December 2026; add any other with ``read_feed(url)``. Feeds give the latest
  items only: collect regularly (daily) to build a corpus over time.
* :func:`gdelt_news`: the GDELT DOC 2.0 interface searches news from outlets
  worldwide in 65 languages, for the last three months, with no key. GDELT
  asks for one request every five seconds and may refuse more.
* :func:`google_news`: headlines from thousands of outlets that match a search,
  through Google News' RSS. Links go through Google, so full texts are not
  fetched; use it to find what was covered and by whom.
* :func:`read_articles`: any list of article addresses, such as an export of
  Media Cloud (``read_posts(path, preset="mediacloud")``), MyNews, Factiva or
  Nexis, or a newspaper's archive.

:func:`article_text` then fetches each article and keeps its body and the
links in it, where news cites the study it reports (often with its DOI).
Respect each outlet's terms: keep full texts for analysis, and share
identifiers and measures rather than texts.
"""

from __future__ import annotations

import json
import re
import time
import warnings
import xml.etree.ElementTree as ET
from collections.abc import Callable, Iterable
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
from html import unescape
from html.parser import HTMLParser
from itertools import pairwise
from pathlib import Path
from typing import Any
from urllib.parse import quote_plus, urlencode, urlparse

import pandas as pd

from ._core import http
from .schema import combine, conform, to_json, utc_now

__all__ = [
    "FEEDS",
    "article_text",
    "collect_news",
    "feed_origin",
    "gdelt_news",
    "google_news",
    "load_news",
    "news_feeds",
    "outlets",
    "read_articles",
    "read_feed",
]


def _feed(name: str, url: str, lang: str, country: str, kind: str) -> dict[str, str]:
    return {"name": name, "url": url, "lang": lang, "country": country, "kind": kind}


_SINC = "https://www.agenciasinc.es/feed/"

FEEDS: dict[str, dict[str, str]] = {
    # Spain: agencies, science news services and expert briefings
    "sinc": _feed("Agencia SINC (FECYT): noticias", _SINC + "Noticias", "es", "ES", "agency"),
    "sinc_salud": _feed("Agencia SINC: salud", _SINC + "Salud", "es", "ES", "agency"),
    "sinc_ciencia": _feed("Agencia SINC: ciencia", _SINC + "Ciencia", "es", "ES", "agency"),
    "sinc_tierra": _feed("Agencia SINC: tierra", _SINC + "Tierra", "es", "ES", "agency"),
    "sinc_tecnologia": _feed("Agencia SINC: tecnología", _SINC + "Tecnologia", "es", "ES", "agency"),
    "infosalus": _feed(
        "Europa Press, Infosalus: investigación",
        "https://www.europapress.es/rss/rss.aspx?ch=00667",
        "es",
        "ES",
        "agency",
    ),
    "smc_es": _feed(
        "Science Media Centre España", "https://sciencemediacentre.es/rss.xml", "es", "ES", "expert_briefing"
    ),
    # Spain: newspapers
    "elpais_ciencia": _feed(
        "El País: ciencia",
        "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/ciencia/portada",
        "es",
        "ES",
        "newspaper",
    ),
    "elmundo_ciencia": _feed(
        "El Mundo: ciencia y salud", "https://www.elmundo.es/rss/ciencia-y-salud.xml", "es", "ES", "newspaper"
    ),
    "abc_ciencia": _feed("ABC: ciencia", "https://www.abc.es/rss/2.0/ciencia/", "es", "ES", "newspaper"),
    "lavanguardia_ciencia": _feed(
        "La Vanguardia: ciencia", "https://www.lavanguardia.com/rss/ciencia.xml", "es", "ES", "newspaper"
    ),
    "20minutos_ciencia": _feed(
        "20minutos: ciencia", "https://www.20minutos.es/rss/ciencia/", "es", "ES", "newspaper"
    ),
    "eldiario": _feed("elDiario.es (all sections)", "https://www.eldiario.es/rss/", "es", "ES", "newspaper"),
    "conversation_es": _feed(
        "The Conversation España", "https://theconversation.com/es/articles.atom", "es", "ES", "outlet"
    ),
    # Spain: magazines and technology
    "muyinteresante": _feed(
        "Muy Interesante", "https://www.muyinteresante.com/feed/", "es", "ES", "magazine"
    ),
    "xataka": _feed("Xataka", "https://www.xataka.com/index.xml", "es", "ES", "magazine"),
    "hipertextual": _feed("Hipertextual", "https://hipertextual.com/feed", "es", "ES", "magazine"),
    # Catalan, Galician and Basque
    "ara": _feed("Ara (all sections)", "https://www.ara.cat/rss/", "ca", "ES", "newspaper"),
    "vilaweb": _feed("VilaWeb", "https://www.vilaweb.cat/feed/", "ca", "ES", "newspaper"),
    "nosdiario": _feed("Nós Diario", "https://www.nosdiario.gal/rss", "gl", "ES", "newspaper"),
    "berria": _feed(
        "Berria", "https://www.berria.eus/uploads/feeds/feed_berria_eu.xml", "eu", "ES", "newspaper"
    ),
    # Portuguese
    "observador": _feed("Observador", "https://observador.pt/feed/", "pt", "PT", "newspaper"),
    # Latin America and international news in Spanish
    "infobae_salud": _feed(
        "Infobae (Salud)",
        "https://www.infobae.com/arc/outboundfeeds/rss/category/salud/",
        "es",
        "AR",
        "newspaper",
    ),
    "lanacion": _feed(
        "La Nación (all sections)",
        "https://www.lanacion.com.ar/arc/outboundfeeds/rss/?outputType=xml",
        "es",
        "AR",
        "newspaper",
    ),
    "latercera": _feed(
        "La Tercera (all sections)",
        "https://www.latercera.com/arc/outboundfeeds/rss/?outputType=xml",
        "es",
        "CL",
        "newspaper",
    ),
    "jornada_ciencias": _feed(
        "La Jornada (Ciencias)", "https://www.jornada.com.mx/rss/ciencias.xml", "es", "MX", "newspaper"
    ),
    "conahcyt": _feed(
        "Secihti / Conahcyt (México)", "https://conahcyt.mx/feed/", "es", "MX", "press_release"
    ),
    "folha_ciencia": _feed(
        "Folha de S.Paulo (Ciência)",
        "https://feeds.folha.uol.com.br/ciencia/rss091.xml",
        "pt",
        "BR",
        "newspaper",
    ),
    "bbc_brasil": _feed(
        "BBC News Brasil", "https://feeds.bbci.co.uk/portuguese/rss.xml", "pt", "GB", "broadcaster"
    ),
    # More of Europe
    "smc_uk": _feed(
        "Science Media Centre (UK)", "https://www.sciencemediacentre.org/feed/", "en", "GB", "expert_briefing"
    ),
    "figaro_sciences": _feed(
        "Le Figaro (Sciences)", "https://www.lefigaro.fr/rss/figaro_sciences.xml", "fr", "FR", "newspaper"
    ),
    "derstandard_wissenschaft": _feed(
        "Der Standard (Wissenschaft)", "https://www.derstandard.at/rss/wissenschaft", "de", "AT", "newspaper"
    ),
    "ilpost_scienza": _feed("Il Post (Scienza)", "https://www.ilpost.it/scienza/feed/", "it", "IT", "outlet"),
    "infobae_ciencia": _feed(
        "Infobae: ciencia",
        "https://www.infobae.com/arc/outboundfeeds/rss/category/america/ciencia-america/",
        "es",
        "AR",
        "newspaper",
    ),
    "clarin_sociedad": _feed(
        "Clarín: sociedad", "https://www.clarin.com/rss/sociedad/", "es", "AR", "newspaper"
    ),
    "bbc_mundo": _feed("BBC News Mundo", "https://feeds.bbci.co.uk/mundo/rss.xml", "es", "GB", "broadcaster"),
    # English
    "guardian_science": _feed(
        "The Guardian: science", "https://www.theguardian.com/science/rss", "en", "GB", "newspaper"
    ),
    "bbc_science": _feed(
        "BBC News: science and environment",
        "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml",
        "en",
        "GB",
        "broadcaster",
    ),
    "nyt_science": _feed(
        "The New York Times: science",
        "https://rss.nytimes.com/services/xml/rss/nyt/Science.xml",
        "en",
        "US",
        "newspaper",
    ),
    "washingtonpost_health": _feed(
        "The Washington Post: health and science",
        "https://feeds.washingtonpost.com/rss/national/health-science",
        "en",
        "US",
        "newspaper",
    ),
    "npr_science": _feed("NPR: science", "https://feeds.npr.org/1007/rss.xml", "en", "US", "broadcaster"),
    "statnews": _feed("STAT", "https://www.statnews.com/feed/", "en", "US", "outlet"),
    "nature": _feed("Nature (news and papers)", "https://www.nature.com/nature.rss", "en", "GB", "journal"),
    "science_news": _feed(
        "Science: news", "https://www.science.org/rss/news_current.xml", "en", "US", "journal"
    ),
    "newscientist": _feed("New Scientist", "https://www.newscientist.com/feed/home/", "en", "GB", "magazine"),
    "sciencenews": _feed("Science News", "https://www.sciencenews.org/feed", "en", "US", "magazine"),
    "scientificamerican": _feed(
        "Scientific American",
        "https://www.scientificamerican.com/platform/syndication/rss/",
        "en",
        "US",
        "magazine",
    ),
    "quanta": _feed("Quanta Magazine", "https://www.quantamagazine.org/feed/", "en", "US", "magazine"),
    "livescience": _feed("Live Science", "https://www.livescience.com/feeds/all", "en", "US", "magazine"),
    # Press releases and their aggregators
    "sciencedaily": _feed(
        "ScienceDaily", "https://www.sciencedaily.com/rss/all.xml", "en", "US", "press_release"
    ),
    "physorg": _feed("Phys.org", "https://phys.org/rss-feed/", "en", "GB", "press_release"),
    "medicalxpress": _feed(
        "Medical Xpress", "https://medicalxpress.com/rss-feed/", "en", "GB", "press_release"
    ),
    # Other European languages
    "lemonde_sciences": _feed(
        "Le Monde: sciences", "https://www.lemonde.fr/sciences/rss_full.xml", "fr", "FR", "newspaper"
    ),
    "spiegel_wissenschaft": _feed(
        "Der Spiegel: Wissenschaft", "https://www.spiegel.de/wissenschaft/index.rss", "de", "DE", "newspaper"
    ),
    "repubblica_scienze": _feed(
        "la Repubblica: scienze", "https://www.repubblica.it/rss/scienze/rss2.0.xml", "it", "IT", "newspaper"
    ),
}

_TAG = re.compile(r"<[^>]+>")


def _strip(html: Any) -> str | None:
    if not isinstance(html, str) or not html.strip():
        return None
    return re.sub(r"\s+", " ", unescape(_TAG.sub(" ", html))).strip() or None


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def _child(el: ET.Element | None, *names: str) -> ET.Element | None:
    if el is None:
        return None
    for c in el:
        if _local(c.tag) in names:
            return c
    return None


def _text(el: ET.Element | None) -> str | None:
    if el is None:
        return None
    return ("".join(el.itertext()) or "").strip() or None


def _iso(value: str | None) -> str | None:
    """Any feed date (RFC 822, ISO 8601, GDELT's 20261216T094500Z) as UTC ISO 8601."""
    if not value:
        return None
    try:
        t = parsedate_to_datetime(value)
        if t.tzinfo is None:
            t = t.replace(tzinfo=timezone.utc)
        return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except (TypeError, ValueError, IndexError):
        pass
    ts = pd.to_datetime(value, errors="coerce", utc=True)
    return None if pd.isna(ts) else ts.strftime("%Y-%m-%dT%H:%M:%SZ")


_XML_ENTITIES = {"amp", "lt", "gt", "quot", "apos"}


def _xml_root(body: bytes) -> ET.Element:
    """Parse a feed, forgiving what outlets often get wrong.

    A BOM or blank lines before the declaration, and HTML entities (``&nbsp;``) that XML does not define.
    """
    data = body.lstrip(b"\xef\xbb\xbf").lstrip()
    try:
        return ET.fromstring(data)
    except ET.ParseError:
        from html.entities import name2codepoint

        def fix(m: re.Match[bytes]) -> bytes:
            name = m.group(1).decode("ascii")
            if name in _XML_ENTITIES or name not in name2codepoint:
                return m.group(0)
            return f"&#{name2codepoint[name]};".encode("ascii")

        return ET.fromstring(re.sub(rb"&([A-Za-z][A-Za-z0-9]{1,10});", fix, data))


def _parse_feed(body: bytes, source: str, lang: str | None, query: str) -> list[dict[str, Any]]:
    root = _xml_root(body)
    channel = _child(root, "channel")
    feed_title = _text(_child(channel if channel is not None else root, "title"))
    rows = []
    for it in (e for e in root.iter() if _local(e.tag) in ("item", "entry")):
        link_el = _child(it, "link")
        link = (link_el.get("href") or _text(link_el)) if link_el is not None else None
        summary = _text(_child(it, "description", "summary"))
        content = _text(_child(it, "encoded", "content"))
        byline = _text(_child(it, "creator"))
        a = _child(it, "author")
        if byline is None and a is not None:
            byline = _text(_child(a, "name")) or _text(a)
        src = _child(it, "source")  # Google News: the outlet of each headline
        outlet, outlet_id, outlet_name = source, source, feed_title
        if src is not None and src.get("url"):
            outlet = _text(src) or source
            outlet_id = http.host_of(src.get("url") or "") or source
            outlet_name = outlet
        cats = [(_text(c) or c.get("term") or "") for c in it if _local(c.tag) == "category"]
        rows.append(
            {
                "platform": "news",
                "post_id": _text(_child(it, "guid", "id")) or link,
                "url": link,
                "author_id": outlet_id,
                "author_handle": outlet,
                "author_name": outlet_name,
                "created_at": _iso(_text(_child(it, "pubdate", "published", "updated", "date"))),
                "title": _strip(_text(_child(it, "title"))),
                "text": _strip(content or summary),
                "lang": lang,
                "kind": "article",
                "hashtags": " ".join(c.strip().lower().replace(" ", "_") for c in cats if c.strip()) or None,
                "query": query,
                "retrieved_at": utc_now(),
                "source_record": to_json({"byline": byline, "summary": summary, "categories": cats}),
            }
        )
    return rows


def read_feed(url: str, *, source: str | None = None, lang: str | None = None) -> pd.DataFrame:
    """Read an RSS or Atom feed into the post table, one row per article.

    ``text`` is the summary (or the content, when the feed carries it):
    :func:`article_text` replaces it with the article's body. ``author_handle``
    and ``author_id`` are ``source`` (by default the feed's host); the byline
    is kept in ``source_record``.
    """
    res = http.get(url, delay=1.0)
    if not res.ok:
        raise http.SourceError(f"Feed not available ({res.status or res.error}): {url}")
    name = source or http.host_of(url)
    return conform(_parse_feed(res.body, name, lang, f"feed:{name}"))


def news_feeds(
    keys: str | Iterable[str] | None = None,
    *,
    lang: str | None = None,
    country: str | None = None,
    kind: str | None = None,
    skip_errors: bool = True,
) -> pd.DataFrame:
    """Read several feeds of :data:`FEEDS` into one table.

    Parameters
    ----------
    keys
        Keys of :data:`FEEDS`; by default all those that match ``lang``,
        ``country`` and ``kind``.
    lang, country, kind
        Filters on :data:`FEEDS`: e.g. ``lang="es"``, ``country="ES"``,
        ``kind="newspaper"`` (also ``agency``, ``broadcaster``, ``magazine``,
        ``journal``, ``press_release``, ``expert_briefing``, ``outlet``).
    skip_errors
        Warn and go on when a feed does not answer (outlets change their
        feeds), instead of stopping.

    """
    if keys is None:
        wanted = [
            k
            for k, f in FEEDS.items()
            if (lang is None or f["lang"] == lang)
            and (country is None or f["country"] == country)
            and (kind is None or f["kind"] == kind)
        ]
    else:
        wanted = [keys] if isinstance(keys, str) else list(keys)
    tables = []
    for k in wanted:
        spec = FEEDS.get(k)
        if spec is None:
            raise KeyError(f"Unknown feed {k!r}; known: {sorted(FEEDS)}")
        try:
            tables.append(read_feed(spec["url"], source=k, lang=spec["lang"]))
        except (http.SourceError, ET.ParseError) as e:
            if not skip_errors:
                raise
            warnings.warn(f"Feed {k} skipped: {e}", stacklevel=2)
    return combine(*tables) if tables else conform([])


GDELT = "https://api.gdeltproject.org/api/v2/doc/doc"


def _gdelt_time(x: str | date | datetime | pd.Timestamp) -> str:
    return pd.Timestamp(x).strftime("%Y%m%d%H%M%S")


def _gdelt_get(url: str) -> Any:
    for attempt in range(3):
        res = http.get(url, delay=6.0, cache=attempt == 0)
        body = res.body.strip() if res.ok else b""
        if body.startswith(b"{"):
            return json.loads(body.decode("utf-8", "replace") or "{}")
        if http._settings.transport is None:
            time.sleep(6.0 * (attempt + 1))
    msg = res.body[:100].decode("utf-8", "replace") if res.ok else str(res.status or res.error)
    raise http.SourceError(f"GDELT did not answer: {msg}")


def gdelt_news(
    query: str,
    *,
    since: str | date | datetime | None = None,
    until: str | date | datetime | None = None,
    timespan: str | None = None,
    lang: str | None = None,
    country: str | None = None,
    domain: str | None = None,
    max_results: int = 250,
) -> pd.DataFrame:
    """Search news worldwide with GDELT (last three months, no key), into the post table.

    Parameters
    ----------
    query
        GDELT query: words, ``"exact phrases"``, ``(a OR b)``, ``-excluded``.
    since, until
        Period within the last three months.
    timespan
        Instead of a period, the last ``"7d"``, ``"24h"``, ``"2w"``...
    lang
        Source language as GDELT names it: ``"spanish"``, ``"english"``...
    country
        Source country as GDELT names it: ``"spain"``, ``"mexico"``...
    domain
        Only this outlet, such as ``"elpais.com"``.
    max_results
        GDELT gives up to 250 per call; for more, give ``since`` and the period
        is split in windows.

    Returns
    -------
    pandas.DataFrame
        Articles with title, address, outlet (``author_handle``: its domain),
        language and time first seen; ``text`` is empty until
        :func:`article_text`.

    """
    q = query
    if lang:
        q += f" sourcelang:{lang}"
    if country:
        q += f" sourcecountry:{country}"
    if domain:
        q += f" domain:{domain}"
    windows: list[tuple[str | None, str | None]] = [(None, None)]
    if since is not None:
        start = pd.Timestamp(since)
        end = pd.Timestamp(until) if until is not None else pd.Timestamp.now()
        n = max(1, -(-max_results // 250))
        edges = pd.date_range(start, end, periods=n + 1)
        windows = [(_gdelt_time(a), _gdelt_time(b)) for a, b in pairwise(edges)]
    rows: list[dict[str, Any]] = []
    for a, b in windows:
        params: dict[str, Any] = {"query": q, "mode": "artlist", "format": "json", "sort": "datedesc"}
        params["maxrecords"] = min(250, max_results)
        if a and b:
            params["startdatetime"], params["enddatetime"] = a, b
        elif timespan:
            params["timespan"] = timespan
        data = _gdelt_get(f"{GDELT}?{urlencode(params)}")
        for art in data.get("articles", []):
            rows.append(
                {
                    "platform": "news",
                    "post_id": art.get("url"),
                    "url": art.get("url"),
                    "author_id": art.get("domain"),
                    "author_handle": art.get("domain"),
                    "created_at": _iso(art.get("seendate")),
                    "title": art.get("title"),
                    "lang": art.get("language"),
                    "kind": "article",
                    "media_urls": art.get("socialimage") or None,
                    "query": f"gdelt:{q}",
                    "retrieved_at": utc_now(),
                    "source_record": to_json(art),
                }
            )
    d = conform(rows)
    return d.drop_duplicates("unit_id").head(max_results).reset_index(drop=True)


def google_news(query: str, *, lang: str = "es", country: str = "ES") -> pd.DataFrame:
    """Headlines that match ``query`` in Google News (about 100, recent), with their outlets.

    Useful to find which outlets covered a study or topic. The addresses lead
    through Google, so :func:`article_text` does not read them: search the
    outlet's site, GDELT or an archive for full texts.
    """
    hl = "en-US" if lang == "en" else f"{lang}-{country}"
    url = (
        f"https://news.google.com/rss/search?q={quote_plus(query)}&hl={hl}&gl={country}&ceid={country}:{lang}"
    )
    res = http.get(url, delay=2.0)
    if not res.ok:
        raise http.SourceError(f"Google News did not answer ({res.status or res.error})")
    d = conform(_parse_feed(res.body, "google_news", lang, f"google_news:{query}"))
    d["text"] = None  # the description only repeats the headline and the outlet
    return d


def read_articles(urls: Iterable[str] | pd.DataFrame, *, fetch_text: bool = True) -> pd.DataFrame:
    """Turn article addresses (a list, or a table with ``url``) into the post table, with their texts.

    The outlet is the address' domain unless the table names it. Other post
    columns of a table (``title``, ``created_at``...) are kept, as from
    ``read_posts(path, preset="mediacloud")``.
    """
    d = urls.copy() if isinstance(urls, pd.DataFrame) else pd.DataFrame({"url": list(urls)})
    hosts = d["url"].map(lambda u: http.host_of(u) if isinstance(u, str) else None)
    d["platform"] = "news"
    d["kind"] = "article"
    d["post_id"] = d["post_id"].where(d["post_id"].notna(), d["url"]) if "post_id" in d else d["url"]
    for c in ("author_id", "author_handle"):
        d[c] = d[c].where(d[c].notna(), hosts) if c in d else hosts
    d["unit_id"] = None
    out = conform(d)
    return article_text(out) if fetch_text else out


class _Article(HTMLParser):
    """Paragraphs, links and meta tags of an article page, without navigation, scripts or footers."""

    SKIP = frozenset(
        {"script", "style", "nav", "footer", "header", "aside", "form", "noscript", "svg", "button"}
    )
    BLOCK = frozenset({"p", "li", "h2", "h3", "blockquote"})

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.skip = 0
        self.article = 0
        self.block = 0
        self.paragraphs: list[tuple[bool, str]] = []
        self.links: list[tuple[bool, str]] = []
        self.meta: dict[str, str] = {}
        self._buf: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if tag == "meta":
            key = (a.get("property") or a.get("name") or "").lower()
            if key and a.get("content"):
                self.meta.setdefault(key, a.get("content") or "")
            return
        if tag in self.SKIP:
            self.skip += 1
        elif tag in ("article", "main"):
            self.article += 1
        elif tag in self.BLOCK and not self.skip:
            self.block += 1
            if self.block == 1:
                self._buf = []
        if tag == "a" and not self.skip:
            href = a.get("href")
            if href and href.startswith("http"):
                self.links.append((self.article > 0, href))

    def handle_endtag(self, tag: str) -> None:
        if tag in self.SKIP and self.skip:
            self.skip -= 1
        elif tag in ("article", "main") and self.article:
            self.article -= 1
        elif tag in self.BLOCK and self.block:
            self.block -= 1
            if self.block == 0:
                text = re.sub(r"\s+", " ", "".join(self._buf)).strip()
                if len(text) >= 40:
                    self.paragraphs.append((self.article > 0, text))

    def handle_data(self, data: str) -> None:
        if self.block and not self.skip:
            self._buf.append(data)


_LDJSON = re.compile(r"<script[^>]+application/ld\+json[^>]*>(.*?)</script>", re.S | re.I)


def _ld_article(html: str) -> dict[str, Any]:
    """The schema.org NewsArticle (or Article) in the page's JSON-LD, which many outlets publish whole."""

    def walk(x: Any) -> Iterable[dict[str, Any]]:
        if isinstance(x, dict):
            yield x
            for v in x.values():
                yield from walk(v)
        elif isinstance(x, list):
            for v in x:
                yield from walk(v)

    for block in _LDJSON.findall(html):
        try:
            data = json.loads(block.strip())
        except ValueError:
            continue
        for obj in walk(data):
            if obj.get("articleBody"):
                return obj
    return {}


def _extract(html: str) -> tuple[str | None, list[str], dict[str, str]]:
    p = _Article()
    p.feed(html)
    ld = _ld_article(html)
    if ld.get("headline") and "og:title" not in p.meta:
        p.meta["og:title"] = str(ld["headline"])
    if ld.get("datePublished") and "article:published_time" not in p.meta:
        p.meta["article:published_time"] = str(ld["datePublished"])
    inside = any(a for a, _ in p.paragraphs)
    paras = [t for a, t in p.paragraphs if a or not inside]
    links_inside = any(a for a, _ in p.links)
    links = [u for a, u in p.links if a or not links_inside]
    body = "\n\n".join(dict.fromkeys(paras)) or None
    ld_body = _strip(ld.get("articleBody")) if ld else None
    if ld_body and len(ld_body) > len(body or ""):
        body = ld_body
    try:  # trafilatura, when installed, finds bodies better
        import trafilatura

        body = trafilatura.extract(html, favor_recall=True) or body
    except ImportError:
        pass
    return body, list(dict.fromkeys(links)), p.meta


def article_text(
    articles: pd.DataFrame,
    *,
    fetch: Callable[[str], str | None] | None = None,
) -> pd.DataFrame:
    """Fetch every article and fill ``text`` with its body and ``links`` with the links in it.

    Parameters
    ----------
    articles
        A table with ``url``, such as :func:`news_feeds` or :func:`gdelt_news` give.
    fetch
        A function ``url -> html`` to use instead of the network: for tests,
        or for an archive you are allowed to read.

    Returns
    -------
    pandas.DataFrame
        The articles, with ``text`` (the body, without menus or footers;
        better with ``pip install trafilatura``), ``links`` (links in the
        body, where the study is usually cited), ``title`` and
        ``created_at`` filled from the page when missing, and ``fetched``
        (whether a body was read). Paywalled articles keep their summary.

    """

    def get(url: str) -> str | None:
        res = http.get(url, delay=1.0, cache=True, headers={"Accept": "text/html"})
        return res.body.decode("utf-8", errors="replace") if res.ok else None

    reader = fetch or get
    d = articles.copy().reset_index(drop=True)
    texts: list[Any] = []
    links: list[Any] = []
    fetched: list[bool] = []
    for i, r in enumerate(d.to_dict("records")):
        url = r.get("url")
        html = reader(url) if isinstance(url, str) and "news.google.com" not in url else None
        if not html:
            texts.append(r.get("text"))
            links.append(r.get("links"))
            fetched.append(False)
            continue
        body, found, meta = _extract(html)
        longer = bool(body) and len(body or "") > len(str(r.get("text") or ""))
        texts.append(body if longer else r.get("text"))
        links.append(" ".join(found) or r.get("links"))
        fetched.append(bool(body))
        if not isinstance(r.get("title"), str) and meta.get("og:title"):
            d.loc[i, "title"] = meta["og:title"]
        if not isinstance(r.get("created_at"), str) and meta.get("article:published_time"):
            d.loc[i, "created_at"] = _iso(meta["article:published_time"])
    d["text"], d["links"], d["fetched"] = texts, links, fetched
    return d


def outlets(articles: pd.DataFrame) -> pd.DataFrame:
    """Articles per outlet, with its name, kind, country, language and domain when it is in :data:`FEEDS`."""
    out = articles.groupby("author_handle", dropna=False).size().rename("articles").reset_index()
    for col in ("name", "kind", "country", "lang"):
        out[col] = [FEEDS.get(str(h), {}).get(col) for h in out["author_handle"]]
    out["domain"] = [
        urlparse(FEEDS[str(h)]["url"]).netloc if str(h) in FEEDS else h for h in out["author_handle"]
    ]
    return out.sort_values("articles", ascending=False).reset_index(drop=True)


def feed_origin(pieces: pd.DataFrame) -> pd.DataFrame:
    """Add ``country``, ``feed_lang`` and ``feed_kind`` to pieces of :data:`FEEDS` (by ``author_handle``).

    To compare countries or languages:
    ``scicomm.reproducibility_profile(feed_origin(news), mentions, by="country")``.
    Pieces from other sources get ``None``.
    """
    out = pieces.copy()
    handle = out["author_handle"].astype(str)
    for col, key in (("country", "country"), ("feed_lang", "lang"), ("feed_kind", "kind")):
        out[col] = pd.Series(
            [FEEDS[h][key] if h in FEEDS else None for h in handle], index=out.index, dtype=object
        )
    return out


def load_news(folder: str | Path) -> pd.DataFrame:
    """Read the corpus that :func:`collect_news` builds in ``folder``, without repeated articles."""
    files = sorted(Path(folder).glob("news-*.jsonl.gz"))
    if not files:
        return conform([])
    d = pd.concat([pd.read_json(f, lines=True, dtype=False) for f in files], ignore_index=True)
    return d.drop_duplicates("unit_id", keep="first").reset_index(drop=True)


def collect_news(
    folder: str | Path,
    feeds: str | Iterable[str] | None = None,
    *,
    lang: str | None = None,
    country: str | None = None,
    kind: str | None = None,
    gdelt: Iterable[str] = (),
    gdelt_lang: str | None = None,
    fetch_text: bool = True,
) -> pd.DataFrame:
    """Add today's articles to a corpus in ``folder``, to run every day for months.

    Feeds only show their latest items, so a corpus is built by collecting
    regularly: each run reads the feeds (selected as in :func:`news_feeds`)
    and, if given, GDELT searches for the last day, keeps only the articles not
    yet in the corpus, fetches their texts, and writes them to a new
    ``news-<time>.jsonl.gz``; ``collect_log.csv`` records what each run found
    per outlet. Read the corpus with :func:`load_news`.

    Run it from a scheduler (cron, Windows Task Scheduler) with
    ``examples/collect_news.py``. The files hold full texts: keep them private.

    Returns
    -------
    pandas.DataFrame
        The new articles of this run.

    """
    out = Path(folder)
    out.mkdir(parents=True, exist_ok=True)
    tables = [news_feeds(feeds, lang=lang, country=country, kind=kind)]
    for q in gdelt:
        try:
            tables.append(gdelt_news(q, lang=gdelt_lang, timespan="1d"))
        except http.SourceError as e:
            warnings.warn(f"GDELT search {q!r} skipped: {e}", stacklevel=2)
    found = combine(*tables)
    seen = load_news(out)
    known = set(seen["unit_id"]) | set(seen["url"].dropna())
    new = found[~found["unit_id"].isin(known) & ~found["url"].isin(known)].reset_index(drop=True)
    if fetch_text and len(new):
        new = article_text(new)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    if len(new):
        new.to_json(out / f"news-{stamp}.jsonl.gz", orient="records", lines=True, force_ascii=False)
    log = found.groupby("author_handle").size().rename("found").to_frame()
    log["new"] = new.groupby("author_handle").size().reindex(log.index).fillna(0).astype(int)
    log = log.reset_index().assign(run=stamp)[["run", "author_handle", "found", "new"]]
    logfile = out / "collect_log.csv"
    log.to_csv(logfile, mode="a", header=not logfile.exists(), index=False, lineterminator="\n")
    return new
