"""The research posts point to: what it is, whether it still stands, and how fast it travelled.

:func:`science_links` finds DOIs, arXiv and PubMed identifiers in posts. This
module looks them up:

* :func:`papers` describes each work from OpenAlex: title, abstract, journal,
  date, field, open access, citations, and whether OpenAlex marks it as
  retracted.
* :func:`paper_updates` lists the notices that update each DOI in Crossref:
  retractions, corrections, expressions of concern, withdrawals (Crossref
  includes the Retraction Watch database).
* :func:`cited_research` joins posts and works: one row per post and work,
  with the days from publication to the post and whether the post came after
  a retraction or correction.
* :func:`diffusion` summarises each work's life on social media: how many
  posts, on which platforms, how soon, and for how long.

OpenAlex is open; set your contact with ``configure(contact=...)`` (an email
joins OpenAlex's polite pool) and, if you have one, an API key in
``OPENALEX_API_KEY``. Responses are kept in memory during the session.
"""

from __future__ import annotations

import os
import warnings
from collections.abc import Iterable, Mapping, Sequence
from datetime import datetime, timezone
from typing import Any

import numpy as np
import pandas as pd

from . import _net
from ._core import http
from .links import science_links

__all__ = ["cited_research", "diffusion", "paper_updates", "papers", "reconstruct_abstract"]

OPENALEX = "https://api.openalex.org"
CROSSREF = "https://api.crossref.org"

PAPER_COLUMNS = [
    "doi", "openalex_id", "pmid", "pmcid", "title", "abstract", "publication_date", "year", "type",
    "language", "journal", "journal_type", "publisher", "field", "subfield", "topic", "n_authors",
    "countries", "is_oa", "oa_status", "cited_by_count", "fwci", "is_retracted", "funders", "funder_ids",
    "awards", "retrieved_at",
]  # fmt: skip
UPDATE_COLUMNS = ["doi", "update_type", "notice_doi", "update_date", "source"]


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _short(oa_id: Any) -> str | None:
    if not isinstance(oa_id, str) or not oa_id:
        return None
    return oa_id.rsplit("/", 1)[-1]


def _doi(v: Any) -> str | None:
    if not isinstance(v, str) or not v.strip():
        return None
    v = v.strip().lower()
    for p in ("https://doi.org/", "http://doi.org/", "https://dx.doi.org/", "http://dx.doi.org/", "doi:"):
        if v.startswith(p):
            v = v[len(p) :]
    return v or None


def reconstruct_abstract(inverted: Mapping[str, Sequence[int]] | None) -> str | None:
    """Rebuild an abstract from OpenAlex's inverted index (word -> positions)."""
    if not inverted:
        return None
    pos: dict[int, str] = {}
    for word, places in inverted.items():
        for p in places:
            pos[int(p)] = word
    return " ".join(pos[i] for i in sorted(pos)) or None


def _openalex(path: str, params: Mapping[str, Any]) -> Any:
    p = dict(params)
    key = os.environ.get("OPENALEX_API_KEY")
    if key:
        p["api_key"] = key
    contact = http._settings.contact
    if contact and "@" in contact:
        p["mailto"] = contact
    try:
        return _net.get_object(f"{OPENALEX}/{path}", p, delay=0.12, cache=True)
    except http.SourceError as e:
        if "429" not in str(e):
            raise
        what = (
            "the daily budget of your key is spent"
            if key
            else "the free daily budget, shared by everyone on your network, is spent. Get a free key at "
            "https://openalex.org/settings/api and set OPENALEX_API_KEY"
        )
        raise http.SourceError(
            f"OpenAlex refused the request (HTTP 429): {what}. The answers already received are kept: "
            "run the same step again and it goes on from there."
        ) from e


def _any_of(values: Iterable[str]) -> str:
    """Join filter values with "or"; one with a comma (some DOIs) is quoted, as commas separate filters."""
    return "|".join(f'"{v}"' if "," in v else v for v in values)


def _pmcid(v: Any) -> str | None:
    short = _short(v)
    return "PMC" + short.removeprefix("PMC") if short else None


def _paper_row(w: Mapping[str, Any], when: str) -> dict[str, Any]:
    loc = w.get("primary_location") or {}
    src = loc.get("source") or {}
    topic = w.get("primary_topic") or {}
    oa = w.get("open_access") or {}
    ids = w.get("ids") or {}
    auths = w.get("authorships") or []
    countries = sorted({c for a in auths for c in (a.get("countries") or [])})
    return {
        "doi": _doi(w.get("doi")),
        "openalex_id": _short(w.get("id")),
        "pmid": _short(ids.get("pmid")),
        "pmcid": _pmcid(ids.get("pmcid")),
        "title": w.get("display_name") or w.get("title"),
        "abstract": reconstruct_abstract(w.get("abstract_inverted_index")),
        "publication_date": w.get("publication_date"),
        "year": w.get("publication_year"),
        "type": w.get("type"),
        "language": w.get("language"),
        "journal": src.get("display_name"),
        "journal_type": src.get("type"),
        "publisher": src.get("host_organization_name"),
        "field": (topic.get("field") or {}).get("display_name"),
        "subfield": (topic.get("subfield") or {}).get("display_name"),
        "topic": topic.get("display_name"),
        "n_authors": len(auths),
        "countries": " ".join(countries) or None,
        "is_oa": oa.get("is_oa"),
        "oa_status": oa.get("oa_status"),
        "cited_by_count": w.get("cited_by_count"),
        "fwci": w.get("fwci"),
        "is_retracted": w.get("is_retracted"),
        "funders": "; ".join(f["display_name"] for f in w.get("funders") or [] if f.get("display_name"))
        or None,
        "funder_ids": " ".join(_short(f.get("id")) or "" for f in w.get("funders") or []).strip() or None,
        "awards": " ".join(
            f"{_short(a.get('funder_id'))}:{a.get('funder_award_id')}"
            for a in w.get("awards") or []
            if a.get("funder_award_id")
        )
        or None,
        "retrieved_at": when,
    }


def _arxiv_doi(arxiv_id: str) -> str:
    return f"10.48550/arxiv.{arxiv_id.lower()}"


def papers(
    dois: Iterable[str] = (), *, pmids: Iterable[str] = (), arxiv: Iterable[str] = (), batch: int = 50
) -> pd.DataFrame:
    """Describe works from OpenAlex, one row per work found.

    Parameters
    ----------
    dois, pmids, arxiv
        Identifiers, as :func:`science_links` gives them. arXiv identifiers
        are looked up by their DataCite DOI (``10.48550/arxiv.<id>``).
    batch
        Identifiers per request (OpenAlex accepts up to 100).

    Returns
    -------
    pandas.DataFrame
        ``doi``, ``openalex_id``, ``pmid``, ``title``, ``abstract``,
        ``publication_date``, ``year``, ``type``, ``language``, ``journal``,
        ``journal_type``, ``publisher``, ``field``, ``subfield``, ``topic``,
        ``n_authors``, ``countries``, ``is_oa``, ``oa_status``,
        ``cited_by_count``, ``fwci``, ``is_retracted``, ``funders`` (names,
        separated by ``"; "``), ``funder_ids`` (OpenAlex ids), ``awards``
        (``<funder id>:<award id>``; for EU programmes the award id is the
        CORDIS project number) and ``retrieved_at``.
        Identifiers OpenAlex does not know are left out.

    """
    when = _now()
    wanted_dois = list(dict.fromkeys(filter(None, (_doi(d) for d in dois))))
    wanted_dois += [d for d in dict.fromkeys(_arxiv_doi(a) for a in arxiv if a) if d not in wanted_dois]
    wanted_pmids = list(dict.fromkeys(str(p).strip() for p in pmids if str(p).strip()))
    rows: list[dict[str, Any]] = []
    for key, values in (("doi", wanted_dois), ("pmid", wanted_pmids)):
        for i in range(0, len(values), batch):
            chunk = values[i : i + batch]
            # Room for more than one work per DOI, which OpenAlex sometimes has.
            data = _openalex("works", {"filter": f"{key}:" + _any_of(chunk), "per_page": 200})
            rows += [_paper_row(w, when) for w in data.get("results") or []]
    out = pd.DataFrame(rows, columns=PAPER_COLUMNS)
    return out.drop_duplicates("openalex_id").reset_index(drop=True)


def _date(parts: Sequence[Any] | None) -> str | None:
    ps = [p for p in (parts or []) if p is not None]
    if not ps:
        return None
    return "-".join([str(ps[0]), *(f"{int(p):02d}" for p in ps[1:])])


def paper_updates(dois: Iterable[str]) -> pd.DataFrame:
    """Notices that update each DOI in Crossref: retractions, corrections, expressions of concern...

    Returns one row per notice: ``doi`` (the updated work), ``update_type``
    (``retraction``, ``correction``, ``expression_of_concern``, ``erratum``,
    ``withdrawal``...), ``notice_doi``, ``update_date`` and ``source``
    (``publisher`` or ``retraction-watch``, as Crossref records it).
    """
    rows = []
    failed = []
    for d in dict.fromkeys(filter(None, (_doi(x) for x in dois))):
        try:
            data = _net.get_object(
                f"{CROSSREF}/works", {"filter": f"updates:{d}", "rows": 100}, delay=0.1, cache=True
            )
        except http.SourceError:  # one unreachable answer must not stop a study; it is reported
            failed.append(d)
            continue
        for item in (data.get("message") or {}).get("items") or []:
            for up in item.get("update-to") or []:
                if _doi(up.get("DOI")) != d:
                    continue
                rows.append(
                    {
                        "doi": d,
                        "update_type": str(up.get("type") or "").replace("-", "_") or None,
                        "notice_doi": _doi(item.get("DOI")),
                        "update_date": _date(((up.get("updated") or {}).get("date-parts") or [[None]])[0]),
                        "source": up.get("source") or "publisher",
                    }
                )
    if failed:
        warnings.warn(
            f"Crossref did not answer for {len(failed)} DOI(s) (e.g. {failed[0]}): their retractions and "
            "corrections are unknown. Run again later; answers already received are cached.",
            stacklevel=2,
        )
    return pd.DataFrame(rows, columns=UPDATE_COLUMNS)


def _first(updates: pd.DataFrame, kinds: Sequence[str]) -> pd.Series:
    u = updates[updates["update_type"].isin(kinds)]
    return u.groupby("doi")["update_date"].min()


def cited_research(
    posts: pd.DataFrame,
    *,
    updates: bool = True,
    abstracts: bool = True,
    links: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Join posts and the works they point to, one row per post and work.

    Parameters
    ----------
    posts
        A post table.
    updates
        Also look up retractions and corrections in Crossref (one request per
        DOI, cached).
    abstracts
        Keep the abstract of each work (needed by :func:`code_fidelity`).
    links
        The long table of :func:`science_links` (``long=True``), if already made.

    Returns
    -------
    pandas.DataFrame
        The post's ``unit_id``, ``platform``, ``author_handle``,
        ``created_at`` and ``text``, the identifier found (``id_type``,
        ``id``), the work (columns of :func:`papers`), and:

        * ``lag_days``: days from the work's publication to the post (negative
          when a post announces a work before its official date);
        * ``retracted``: OpenAlex or Crossref mark the work as retracted or
          withdrawn; ``retraction_date``;
        * ``after_retraction``: the post was published after the retraction;
        * ``corrected``: there is a correction, erratum or expression of
          concern; ``correction_date``.

        Identifiers not found in OpenAlex keep their row, with empty work columns.

    """
    ids = links if links is not None else science_links(posts, long=True)
    ids = ids[ids["id_type"].isin(["doi", "arxiv", "pmid"])].copy()
    pairs = list(zip(ids["id_type"], ids["id"], strict=True))
    ids["doi"] = [i if t == "doi" else _arxiv_doi(i) if t == "arxiv" else None for t, i in pairs]
    ids["pmid"] = [i if t == "pmid" else None for t, i in pairs]
    works = papers(ids["doi"].dropna(), pmids=ids["pmid"].dropna())
    if not abstracts:
        works = works.drop(columns="abstract")
    by_doi = works.dropna(subset=["doi"]).drop_duplicates("doi").set_index("doi")
    by_pmid = works.dropna(subset=["pmid"]).drop_duplicates("pmid").set_index("pmid")
    rows = []
    for r in ids.to_dict("records"):
        w: Mapping[str, Any] = {}
        if r["doi"] is not None and r["doi"] in by_doi.index:
            w = {"doi": r["doi"], **by_doi.loc[r["doi"]].to_dict()}
        elif r["pmid"] is not None and r["pmid"] in by_pmid.index:
            w = {"pmid": r["pmid"], **by_pmid.loc[r["pmid"]].to_dict()}
        else:
            w = {"doi": r["doi"], "pmid": r["pmid"]}
        rows.append({"unit_id": r["unit_id"], "id_type": r["id_type"], "id": r["id"], **w})
    cols = ["unit_id", "id_type", "id", *(c for c in works.columns)]
    out = pd.DataFrame(rows).reindex(columns=cols)
    keep = [c for c in ("unit_id", "platform", "author_handle", "created_at", "text") if c in posts]
    out = (
        posts[keep]
        .drop_duplicates("unit_id")
        .astype({"unit_id": object})
        .merge(out.astype({"unit_id": object}), on="unit_id", how="inner")
    )

    published = pd.to_datetime(out["publication_date"], errors="coerce", utc=True)
    posted = pd.to_datetime(
        out["created_at"] if "created_at" in out else pd.Series(None, index=out.index),
        errors="coerce",
        utc=True,
        format="mixed",
    )
    out["lag_days"] = (posted - published).dt.total_seconds() / 86400
    out["lag_days"] = out["lag_days"].round(1)

    retracted_at = pd.Series(dtype=object)
    corrected_at = pd.Series(dtype=object)
    if updates:
        ups = paper_updates(out["doi"].dropna())
        retracted_at = _first(ups, ["retraction", "withdrawal", "removal"])
        corrected_at = _first(ups, ["correction", "erratum", "corrigendum", "expression_of_concern"])
    out["retraction_date"] = out["doi"].map(retracted_at)
    out["retracted"] = (
        out["is_retracted"].map(lambda v: v is True or v == 1.0) | out["retraction_date"].notna()
    )
    when = pd.to_datetime(out["retraction_date"], errors="coerce", utc=True)
    out["after_retraction"] = (posted > when) & when.notna()
    out["correction_date"] = out["doi"].map(corrected_at)
    out["corrected"] = out["correction_date"].notna()
    return out.reset_index(drop=True)


def diffusion(cited: pd.DataFrame) -> pd.DataFrame:
    """Summarise each work's life on social media, one row per work.

    Parameters
    ----------
    cited
        The table of :func:`cited_research`.

    Returns
    -------
    pandas.DataFrame
        ``doi``, ``title``, ``journal``, ``publication_date``, ``posts``,
        ``accounts``, ``platforms`` (names), ``first_post``, ``last_post``,
        ``first_lag_days`` (publication to first post), ``median_lag_days``,
        ``span_days`` (first to last post), ``retracted``,
        ``posts_after_retraction`` and ``corrected``; most posted first.

    """
    d = cited.dropna(subset=["openalex_id"]).copy()
    if d.empty:
        return pd.DataFrame(
            columns=["doi", "title", "journal", "publication_date", "posts", "accounts", "platforms",
                     "first_post", "last_post", "first_lag_days", "median_lag_days", "span_days",
                     "retracted", "posts_after_retraction", "corrected"]
        )  # fmt: skip
    d["_t"] = pd.to_datetime(
        d["created_at"] if "created_at" in d else pd.Series(None, index=d.index),
        errors="coerce",
        utc=True,
        format="mixed",
    )
    rows = []
    for _, g in d.groupby("openalex_id", sort=False):
        first = g.iloc[0]
        t = g["_t"].dropna()
        rows.append(
            {
                "doi": first.get("doi"),
                "title": first.get("title"),
                "journal": first.get("journal"),
                "publication_date": first.get("publication_date"),
                "posts": g["unit_id"].nunique(),
                "accounts": g["author_handle"].nunique() if "author_handle" in g else np.nan,
                "platforms": " ".join(sorted(g["platform"].dropna().unique())) if "platform" in g else None,
                "first_post": t.min().strftime("%Y-%m-%d") if len(t) else None,
                "last_post": t.max().strftime("%Y-%m-%d") if len(t) else None,
                "first_lag_days": g["lag_days"].min(),
                "median_lag_days": g["lag_days"].median(),
                "span_days": round((t.max() - t.min()).total_seconds() / 86400, 1) if len(t) else np.nan,
                "retracted": bool(g["retracted"].any()),
                "posts_after_retraction": int(g["after_retraction"].sum()),
                "corrected": bool(g["corrected"].any()),
            }
        )
    return pd.DataFrame(rows).sort_values("posts", ascending=False, kind="stable").reset_index(drop=True)


def _work_id(d: pd.DataFrame) -> pd.Series:
    """The DOI of each row's work, or its OpenAlex id when it has no DOI."""
    doi = d["doi"] if "doi" in d else pd.Series(None, index=d.index, dtype=object)
    oa = d["openalex_id"] if "openalex_id" in d else pd.Series(None, index=d.index, dtype=object)
    return doi.astype(object).where(doi.notna(), oa.astype(object))
