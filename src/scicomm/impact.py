# ruff: noqa: E501
"""What happens to studies after the news: retractions and citations.

* :func:`retraction_status` tells, per DOI, whether the work was retracted,
  corrected or received an expression of concern, and when (Crossref, which
  includes the Retraction Watch database).
* :func:`after_retraction` finds the pieces that cite a retracted study, and
  whether those published after the retraction say so: retracted science
  keeps circulating in the news and on social media.
* :func:`citation_trajectory` gives the citations of each work by year
  (OpenAlex), and :func:`attention_and_citations` puts them beside the
  attention each work had in releases, news and social media, to study
  whether coverage goes with later citations (Phillips et al., 1991; Fanelli,
  2013). Correlation, not causation: covered studies differ in many ways.
"""

from __future__ import annotations

import warnings
from collections.abc import Iterable

import numpy as np
import pandas as pd

from . import research
from ._core import http
from .reproducibility import _fold, _work_id

__all__ = ["after_retraction", "attention_and_citations", "citation_trajectory", "retraction_status"]


def retraction_status(dois: Iterable[str]) -> pd.DataFrame:
    """Per DOI: ``retracted``, ``retraction_date``, ``expression_of_concern``, ``corrected``, ``notices``.

    Built on :func:`scicomm.paper_updates` (Crossref and Retraction Watch).
    """
    keys = list(dict.fromkeys(str(d).lower().strip() for d in dois if isinstance(d, str) and d.strip()))
    up = research.paper_updates(keys)
    rows = []
    for d in keys:
        u = up[up["doi"] == d] if len(up) else up
        types = u["update_type"].astype(object).fillna("").astype(str) if len(u) else pd.Series([], dtype=str)
        retr = u[types.str.contains("retraction|withdrawal|removal", regex=True)] if len(u) else u
        rows.append(
            {
                "doi": d,
                "retracted": bool(len(retr)),
                "retraction_date": retr["update_date"].dropna().min() if len(retr) else None,
                "expression_of_concern": bool(len(u)) and bool(types.str.contains("concern").any()),
                "corrected": bool(len(u))
                and bool(types.str.contains("correction|erratum|corrigendum").any()),
                "notices": " ".join(sorted(set(u["notice_doi"].dropna()))) if len(u) else None,
            }
        )
    return pd.DataFrame(
        rows, columns=["doi", "retracted", "retraction_date", "expression_of_concern", "corrected", "notices"]
    )


_SAYS_RETRACTED = (
    r"\bretract\w*|\bretirad[oa]\b|\bretira(?:do|da|ron)\b|\bretractad\w*|\bretratad\w*|\bretractat\w*|"
    r"\bwithdrawn\b|\bfraude?\b|\bfraudulent\b|\bdesacreditad\w*|\bdiscredited\b|\bdebunked\b|\bfalsead\w*"
)


def after_retraction(
    cited: pd.DataFrame,
    status: pd.DataFrame | None = None,
    *,
    text: str = "text",
) -> pd.DataFrame:
    """Pieces citing retracted studies, and whether they say the study was retracted.

    Parameters
    ----------
    cited
        :func:`scicomm.cited_research` (one row per piece and work, with
        ``doi``, ``created_at`` and the piece's text).
    status
        :func:`retraction_status` of the works; looked up if not given.
    text
        Column with the piece's text.

    Returns
    -------
    pandas.DataFrame
        One row per piece and retracted work: ``unit_id``, ``doi``,
        ``created_at``, ``retraction_date``, ``days_after`` (negative: before
        the retraction), ``after`` (published after it), ``says_retracted``
        and ``platform``. Pieces after the retraction that do not say so
        spread retracted science as if it stood.

    """
    c = cited.copy()
    c["doi"] = c["doi"].astype("string").str.lower()
    st = status if status is not None else retraction_status(c["doi"].dropna().unique())
    st = st[st["retracted"].eq(True).fillna(False).astype(bool)].astype({"doi": str})
    d = c.merge(st[["doi", "retraction_date"]], on="doi", how="inner")
    cols = [
        "unit_id",
        "doi",
        "platform",
        "created_at",
        "retraction_date",
        "days_after",
        "after",
        "says_retracted",
    ]
    if d.empty:
        return pd.DataFrame(columns=cols)
    when = pd.to_datetime(d["created_at"], utc=True, errors="coerce")
    retr = pd.to_datetime(d["retraction_date"], utc=True, errors="coerce")
    d["days_after"] = ((when - retr).dt.total_seconds() / 86400).round(1)
    d["after"] = d["days_after"] > 0
    body = (
        d[text].astype(object).fillna("").astype(str)
        if text in d
        else pd.Series([""] * len(d), index=d.index)
    )
    d["says_retracted"] = body.map(_fold).str.contains(_SAYS_RETRACTED, regex=True)
    if "platform" not in d:
        d["platform"] = None
    return d[cols].drop_duplicates(["unit_id", "doi"]).reset_index(drop=True)


def citation_trajectory(dois: Iterable[str]) -> pd.DataFrame:
    """Citations of each work by year (OpenAlex): ``doi``, ``publication_year``, ``year``, ``citations``, ``years_since``.

    Set ``OPENALEX_API_KEY`` for a steady daily budget. Works OpenAlex cannot
    find are left out.
    """
    keys = list(dict.fromkeys(str(d).lower().strip() for d in dois if isinstance(d, str) and d.strip()))
    rows = []
    missing, reason = 0, ""
    for i in range(0, len(keys), 50):
        chunk = keys[i : i + 50]
        try:
            data = research._openalex(
                "works",
                {
                    "filter": "doi:" + research._any_of(chunk),
                    "per-page": 200,
                    "select": "doi,publication_year,counts_by_year,cited_by_count",
                },
            )
        except http.SourceError as e:
            reason = str(e)
            if "429" in reason:  # the daily budget is spent: the rest would fail too
                missing += len(keys) - i
                break
            missing += len(chunk)
            continue
        for w in data.get("results") or []:
            doi = str(w.get("doi") or "").lower().removeprefix("https://doi.org/")
            py = w.get("publication_year")
            for c in w.get("counts_by_year") or []:
                rows.append(
                    {
                        "doi": doi,
                        "publication_year": py,
                        "year": c.get("year"),
                        "citations": c.get("cited_by_count", 0),
                        "years_since": (c.get("year") - py) if py and c.get("year") else None,
                    }
                )
    if missing:
        warnings.warn(
            f"The citations of {missing} works are missing because OpenAlex did not answer. {reason}",
            stacklevel=2,
        )
    out = pd.DataFrame(rows, columns=["doi", "publication_year", "year", "citations", "years_since"])
    return out.sort_values(["doi", "year"]).reset_index(drop=True)


def attention_and_citations(
    cited: pd.DataFrame,
    trajectory: pd.DataFrame,
    *,
    years: int = 2,
) -> pd.DataFrame:
    """Attention to each work (releases, news, social posts) beside its citations in its first ``years`` years.

    ``cited`` is :func:`scicomm.cited_research` (``doi``, ``platform``,
    ``kind``) and ``trajectory`` :func:`citation_trajectory`. Returns one row
    per work: ``n_release``, ``n_news``, ``n_social``, ``attention`` (all),
    ``citations`` (from the publication year to ``years`` after) and
    ``log_citations``. ``attrs["spearman"]`` holds the rank correlation of
    each kind of attention with citations.
    """
    c = cited.assign(work=_work_id(cited))
    c["doi"] = c["doi"].astype("string").str.lower()
    kind = np.where(
        c.get("kind", pd.Series(index=c.index, dtype=object)).astype(str) == "press_release",
        "release",
        np.where(c["platform"].astype(str).isin(["news", "podcast"]), "news", "social"),
    )
    c["stage"] = kind
    att = c.groupby(["doi", "stage"])["unit_id"].nunique().unstack(fill_value=0)
    for s in ("release", "news", "social"):
        if s not in att:
            att[s] = 0
    att = att[["release", "news", "social"]].add_prefix("n_")
    att["attention"] = att.sum(axis=1)
    t = trajectory[(trajectory["years_since"] >= 0) & (trajectory["years_since"] <= years)]
    cites = t.groupby("doi")["citations"].sum()
    out = att.reset_index()
    out["citations"] = out["doi"].map(cites).fillna(0).astype(int)
    out["log_citations"] = np.log1p(out["citations"]).round(3)
    out.attrs["spearman"] = {
        col: round(float(out[col].rank().corr(out["citations"].rank())), 3) if len(out) > 2 else None
        for col in ("n_release", "n_news", "n_social", "attention")
    }
    return out
