"""Which posts point to research, and to which research.

:func:`science_links` finds DOIs, arXiv, PubMed and PMC identifiers and links
to journals, preprint servers, repositories and universities in the text and
links of each post. The DOIs join a post table to the publications of
metascience (``metascience.works(dois=...)``): who talks about which papers,
how soon after publication, and whether the papers were later corrected or
retracted.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from typing import Any
from urllib.parse import unquote, urlsplit

import pandas as pd

__all__ = [
    "SCHOLARLY_DOMAINS",
    "SHORTENERS",
    "expand_links",
    "extract_dois",
    "scholarly_domain",
    "science_links",
]

_DOI = re.compile(r"\b(10\.\d{4,9}/[^\s\"'<>]+)", re.IGNORECASE)
_ARXIV = re.compile(r"(?:arxiv\.org/(?:abs|pdf)/|arXiv:\s?)(\d{4}\.\d{4,5}|[a-z\-]+/\d{7})(?:v\d+)?", re.I)
_PMID = re.compile(r"(?:pubmed\.ncbi\.nlm\.nih\.gov/|PMID:?\s?)(\d{5,9})", re.IGNORECASE)
_PMCID = re.compile(r"\b(PMC\d{5,9})\b")
_URL = re.compile(r"https?://[^\s<>\"')\]]+")
# Publisher addresses that carry a DOI's suffix without its prefix.
_URL_DOIS = [
    (re.compile(r"nature\.com/articles/([a-z0-9][a-z0-9.\-]+)", re.I), "10.1038/"),
    (re.compile(r"journals\.plos\.org/\w+/article\?id=(10\.1371/[^\s&#]+)", re.I), ""),
    (re.compile(r"frontiersin\.org/(?:journals/[\w-]+/)?articles/(10\.3389/[^\s?#]+)", re.I), ""),
]

SCHOLARLY_DOMAINS: dict[str, str] = {
    # publishers and journals
    "doi.org": "doi", "nature.com": "journal", "science.org": "journal", "sciencemag.org": "journal",
    "cell.com": "journal", "thelancet.com": "journal", "nejm.org": "journal", "bmj.com": "journal",
    "jamanetwork.com": "journal", "pnas.org": "journal", "plos.org": "journal", "elifesciences.org": "journal",
    "springer.com": "journal", "link.springer.com": "journal", "sciencedirect.com": "journal",
    "wiley.com": "journal", "onlinelibrary.wiley.com": "journal", "tandfonline.com": "journal",
    "sagepub.com": "journal", "frontiersin.org": "journal", "mdpi.com": "journal", "acs.org": "journal",
    "oup.com": "journal", "academic.oup.com": "journal", "cambridge.org": "journal", "ieee.org": "journal",
    "acm.org": "journal", "iop.org": "journal", "aps.org": "journal", "royalsocietypublishing.org": "journal",
    "biomedcentral.com": "journal", "hindawi.com": "journal", "scielo.org": "journal",
    "redalyc.org": "journal", "dialnet.unirioja.es": "index",
    # preprints and repositories
    "arxiv.org": "preprint", "biorxiv.org": "preprint", "medrxiv.org": "preprint", "ssrn.com": "preprint",
    "osf.io": "repository", "psyarxiv.com": "preprint", "socarxiv.org": "preprint", "researchsquare.com": "preprint",
    "preprints.org": "preprint", "zenodo.org": "repository", "figshare.com": "repository",
    "datadryad.org": "repository", "github.com": "code", "huggingface.co": "code",
    # indexes
    "pubmed.ncbi.nlm.nih.gov": "index", "ncbi.nlm.nih.gov": "index", "europepmc.org": "index",
    "scholar.google.com": "index", "semanticscholar.org": "index", "openalex.org": "index",
    "researchgate.net": "social_academic", "academia.edu": "social_academic",
    # science news
    "eurekalert.org": "press_release", "sciencedaily.com": "science_news", "phys.org": "science_news",
    "medicalxpress.com": "science_news", "newscientist.com": "science_news", "theconversation.com": "science_news",
    "agenciasinc.es": "science_news", "scientificamerican.com": "science_news", "quantamagazine.org": "science_news",
}  # fmt: skip

_ACADEMIC_TLD = re.compile(r"\.(edu|ac\.[a-z]{2}|edu\.[a-z]{2})$")
_ES_UNIV = re.compile(
    r"^(?:[\w-]+\.)*(usal|unizar|uv|ub|uab|uam|ucm|uc3m|upm|upv|ugr|us|um|uma|upf|uji|uniovi|unav|ehu|udc|usc"
    r"|uvigo|ua|umh|uca|uco|ujaen|unican|unirioja|unex|ulpgc|ull|uib|udl|udg|urv|uah|urjc|uclm|uned|uva"
    r"|unileon|ubu|csic)\.es$"
)


def scholarly_domain(url: str) -> str | None:
    """The kind of scholarly site a link points to (``journal``, ``preprint``...), or None."""
    host = urlsplit(url).netloc.lower().split("@")[-1].split(":")[0]
    if host.startswith("www."):
        host = host[4:]
    parts = host.split(".")
    for i in range(len(parts) - 1):
        kind = SCHOLARLY_DOMAINS.get(".".join(parts[i:]))
        if kind:
            return kind
    if _ACADEMIC_TLD.search(host) or _ES_UNIV.match(host):
        return "university"
    return None


def _clean_doi(d: str) -> str:
    d = unquote(d)
    d = re.sub(
        r"(?:&\w+=|[?#]\w*=?|[?#](?:utm_|ref=|via=|src=|rss)).*$", "", d
    )  # query of the page, not the DOI
    d = re.sub(
        r"^(10\.1093/[a-z]+/[a-z0-9.]+)/\d+$", r"\1", d, flags=re.IGNORECASE
    )  # OUP adds an article number
    d = d.rstrip(".,;:)]}>'\"")
    d = re.sub(r"(/full|/abstract|/pdf|/epdf|\.pdf|/meta)$", "", d, flags=re.IGNORECASE)
    return d.lower()


def extract_dois(text: Any) -> list[str]:
    """DOIs in a text or link, in lower case and without trailing punctuation.

    Also reads the DOI from publisher addresses that carry it in another form
    (``nature.com/articles/<suffix>`` is ``10.1038/<suffix>``).
    """
    if not isinstance(text, str):
        return []
    t = unquote(text)
    found = [_clean_doi(m) for m in _DOI.findall(t)]
    for pattern, prefix in _URL_DOIS:
        found += [_clean_doi(prefix + m) for m in pattern.findall(t)]
    return list(dict.fromkeys(found))


def _texts(row: Any, columns: Iterable[str]) -> str:
    return " ".join(str(row.get(c)) for c in columns if isinstance(row.get(c), str))


def science_links(
    posts: pd.DataFrame, *, columns: Iterable[str] = ("title", "text", "links"), long: bool = False
) -> pd.DataFrame:
    """Find the research each post points to.

    Parameters
    ----------
    posts
        A post table.
    columns
        Columns searched.
    long
        Return one row per post and identifier (``unit_id``, ``id_type``,
        ``id``) instead of one row per post.

    Returns
    -------
    pandas.DataFrame
        One row per post: ``dois``, ``arxiv``, ``pmids``, ``pmcids``
        (separated by spaces), ``scholarly_links`` (count), ``link_kinds``
        (kinds of scholarly sites linked) and ``cites_research`` (whether the
        post points to any of them).

    """
    cols = list(columns)
    rows, longrows = [], []
    for r in posts.to_dict("records"):
        t = _texts(r, cols)
        dois = extract_dois(t)
        arxiv = list(dict.fromkeys(m.lower() for m in _ARXIV.findall(t)))
        pmids = list(dict.fromkeys(_PMID.findall(t)))
        pmcids = list(dict.fromkeys(m.upper() for m in _PMCID.findall(t)))
        kinds = [k for k in (scholarly_domain(u) for u in _URL.findall(t)) if k]
        rows.append(
            {
                "unit_id": r.get("unit_id"),
                "dois": " ".join(dois) or None,
                "arxiv": " ".join(arxiv) or None,
                "pmids": " ".join(pmids) or None,
                "pmcids": " ".join(pmcids) or None,
                "scholarly_links": len(kinds),
                "link_kinds": " ".join(sorted(set(kinds))) or None,
                "cites_research": bool(dois or arxiv or pmids or pmcids or kinds),
            }
        )
        for typ, ids in (("doi", dois), ("arxiv", arxiv), ("pmid", pmids), ("pmcid", pmcids)):
            longrows += [{"unit_id": r.get("unit_id"), "id_type": typ, "id": i} for i in ids]
    if long:
        return pd.DataFrame(longrows, columns=["unit_id", "id_type", "id"])
    if not rows:
        return pd.DataFrame(
            columns=[
                "unit_id",
                "dois",
                "arxiv",
                "pmids",
                "pmcids",
                "scholarly_links",
                "link_kinds",
                "cites_research",
            ]
        )
    return pd.DataFrame(rows)


SHORTENERS = (
    "go.nature.com", "bit.ly", "buff.ly", "t.co", "ow.ly", "dlvr.it", "tinyurl.com", "trib.al", "ift.tt",
    "lnkd.in", "fb.me", "goo.gl", "rb.gy", "is.gd", "w.st", "sciadv.org", "scim.ag", "tandfonline.com/doi/",
    "brnw.ch", "wp.me", "shorturl.at", "cutt.ly", "s.id", "amzn.to", "youtu.be",
)  # fmt: skip
"""Hosts whose links are redirects: :func:`expand_links` follows them."""

_RESOLVED: dict[str, str] = {}


def _follow(url: str, timeout: float = 15.0) -> str:
    """Final address of a link after its redirects (the link itself if it cannot be followed)."""
    import requests

    from ._core import http
    from ._net import user_agent

    http._wait_for_host(http.host_of(url), 1.0)
    headers = {"User-Agent": user_agent()}
    try:
        r = requests.head(url, allow_redirects=True, timeout=timeout, headers=headers)
        if r.status_code in (403, 405) or r.url == url:
            r = requests.get(url, allow_redirects=True, timeout=timeout, headers=headers, stream=True)
            r.close()
        return str(r.url) or url
    except requests.RequestException:
        return url


def expand_links(
    posts: pd.DataFrame,
    *,
    hosts: Iterable[str] = SHORTENERS,
    column: str = "links",
    resolve: Callable[[str], str] | None = None,
) -> pd.DataFrame:
    """Replace shortened links (``go.nature.com``, ``bit.ly``...) by the addresses they lead to.

    Journals and outlets often post short links, which hide the DOI from
    :func:`science_links`. Each short link is followed once (one request a
    second per host; answers are remembered for the session).

    Parameters
    ----------
    posts
        A post table.
    hosts
        Hosts treated as shorteners (by default :data:`SHORTENERS`).
    column
        Column with the links, separated by spaces.
    resolve
        A function ``url -> final url``, to replace the network (tests, or
        your own resolver).

    Returns
    -------
    pandas.DataFrame
        The posts, with ``column`` expanded and the original links kept in
        ``<column>_short``.

    """
    follow = resolve or _follow
    short = tuple(h.lower() for h in hosts)

    def is_short(u: str) -> bool:
        rest = u.lower().split("://", 1)[-1]
        return any(rest.startswith(h) or rest.startswith("www." + h) for h in short)

    def expand(cell: Any) -> Any:
        if not isinstance(cell, str) or not cell.strip():
            return cell
        out = []
        for u in cell.split():
            if is_short(u):
                if u not in _RESOLVED:
                    _RESOLVED[u] = follow(u)
                u = _RESOLVED[u]
            out.append(u)
        return " ".join(dict.fromkeys(out))

    d = posts.copy()
    if column not in d:
        return d
    d[f"{column}_short"] = d[column]
    d[column] = d[column].map(expand)
    return d
