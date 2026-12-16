"""From study to press release to news to social media: coverage, copying and what is lost on the way.

* :func:`release_coverage` links each press release to the news items and
  posts that follow it: by the DOI they share or, when the piece cites no
  study, by the similarity of their texts within a window of days.
* :func:`churnalism` measures how much of each piece is copied from the
  release (shared word sequences, as in studies of "churnalism": Lewis,
  Williams & Franklin, 2008; Davies, 2008): the share of the piece copied, the
  share of the release used, and the longest copied passage.
* :func:`chain_mentions` follows each aspect of reproducibility and open
  science (:func:`scicomm.reproducibility_mentions`) along each link: kept,
  dropped, added or absent; :func:`chain_summary` says where information is
  lost.
* :func:`timeline` gives, for each work, when its first release, news item
  and post appeared.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from difflib import SequenceMatcher
from typing import Any

import numpy as np
import pandas as pd

from .links import science_links
from .nlp import tfidf_encoder
from .reproducibility import _fold

__all__ = ["chain_mentions", "chain_summary", "churnalism", "release_coverage", "text_reuse", "timeline"]

_WORD = re.compile(r"\w+", re.UNICODE)


def _text(r: Any) -> str:
    return " ".join(str(r.get(c) or "") for c in ("title", "text")).strip()


def _dois(table: pd.DataFrame) -> dict[str, set[str]]:
    sl = science_links(table.assign(unit_id=table["unit_id"].astype(str)))
    out = {
        u: set(str(d).split()) for u, d in zip(sl["unit_id"], sl["dois"], strict=True) if isinstance(d, str)
    }
    if "doi" in table:
        for u, d in zip(table["unit_id"].astype(str), table["doi"], strict=True):
            if isinstance(d, str) and d:
                out.setdefault(u, set()).add(d.lower())
    return out


def _unit(v: np.ndarray) -> np.ndarray:
    n = np.linalg.norm(v, axis=1, keepdims=True)
    return v / np.where(n == 0, 1, n)


def release_coverage(
    releases: pd.DataFrame,
    pieces: pd.DataFrame,
    *,
    window_days: float = 14,
    min_similarity: float = 0.35,
    text_match: bool = True,
) -> pd.DataFrame:
    """Link press releases to the news items and posts that cover them.

    Parameters
    ----------
    releases
        Press releases (from :func:`scicomm.eurekalert`,
        :func:`scicomm.press_office_releases` or any feed): ``unit_id``,
        ``created_at``, ``title``, ``text``, ``links`` and, if known, ``doi``.
    pieces
        News items and posts.
    window_days
        A piece covers a release if it appears from one day before (embargoed
        news may come first) to ``window_days`` after it.
    min_similarity
        Lowest cosine similarity (TF-IDF over both sets of texts) for a link by
        text, when release and piece share no DOI.
    text_match
        Also link by text; with ``False``, only shared DOIs count.

    Returns
    -------
    pandas.DataFrame
        One row per release and piece: ``release_id``, ``unit_id``, ``link``
        (``doi``, ``text`` or ``doi+text``), ``similarity``, ``lag_hours``
        (from release to piece), ``platform``, ``kind`` and ``outlet`` of the
        piece.

    """
    rel = releases.astype({"unit_id": str}).drop_duplicates("unit_id").reset_index(drop=True)
    pcs = pieces.astype({"unit_id": str}).drop_duplicates("unit_id").reset_index(drop=True)
    pcs = pcs[~pcs["unit_id"].isin(rel["unit_id"])].reset_index(drop=True)
    cols = ["release_id", "unit_id", "link", "similarity", "lag_hours", "platform", "kind", "outlet"]
    if rel.empty or pcs.empty:
        return pd.DataFrame(columns=cols)
    t_rel = pd.to_datetime(rel["created_at"], utc=True, errors="coerce")
    t_pcs = pd.to_datetime(pcs["created_at"], utc=True, errors="coerce")
    epoch = pd.Timestamp("1970-01-01", tz="UTC")
    h_rel = ((t_rel - epoch).dt.total_seconds() / 3600).to_numpy(dtype=float, na_value=np.nan)
    h_pcs = ((t_pcs - epoch).dt.total_seconds() / 3600).to_numpy(dtype=float, na_value=np.nan)
    lag = h_pcs[None, :] - h_rel[:, None]
    in_window = (lag >= -24) & (lag <= window_days * 24)
    in_window |= np.isnan(lag)  # undated pieces are kept, linked only by DOI below
    sim = np.zeros(lag.shape)
    if text_match:
        texts_r = [_text(r) for r in rel.to_dict("records")]
        texts_p = [_text(r) for r in pcs.to_dict("records")]
        enc = tfidf_encoder(texts_r + texts_p, languages=("en", "es"))
        a, b = _unit(enc(texts_r)), _unit(enc(texts_p))
        sim = a @ b.T
    d_rel, d_pcs = _dois(rel), _dois(pcs)
    rows = []
    for i, rid in enumerate(rel["unit_id"]):
        mine = d_rel.get(rid, set())
        for j, uid in enumerate(pcs["unit_id"]):
            by_doi = bool(mine & d_pcs.get(uid, set())) and (np.isnan(lag[i, j]) or lag[i, j] >= -24 * 7)
            by_text = (
                text_match
                and bool(in_window[i, j])
                and not np.isnan(lag[i, j])
                and sim[i, j] >= min_similarity
            )
            if not (by_doi or by_text):
                continue
            p = pcs.iloc[j]
            rows.append(
                {
                    "release_id": rid,
                    "unit_id": uid,
                    "link": "doi+text" if by_doi and by_text else "doi" if by_doi else "text",
                    "similarity": round(float(sim[i, j]), 3),
                    "lag_hours": None if np.isnan(lag[i, j]) else round(float(lag[i, j]), 1),
                    "platform": p.get("platform"),
                    "kind": p.get("kind"),
                    "outlet": p.get("author_handle"),
                }
            )
    return pd.DataFrame(rows, columns=cols)


def _tokens(text: str) -> list[str]:
    return _WORD.findall(_fold(text))


def _shingles(tokens: Sequence[str], k: int) -> set[tuple[str, ...]]:
    return {tuple(tokens[i : i + k]) for i in range(len(tokens) - k + 1)}


def text_reuse(source: str, piece: str, *, k: int = 5) -> dict[str, Any]:
    """How much of ``piece`` repeats ``source``: shared word ``k``-grams and the longest common passage."""
    a, b = _tokens(source or ""), _tokens(piece or "")
    sa, sb = _shingles(a, k), _shingles(b, k)
    shared = sa & sb
    covered = np.zeros(len(b), dtype=bool)
    for i in range(len(b) - k + 1):
        if tuple(b[i : i + k]) in shared:
            covered[i : i + k] = True
    m = (
        SequenceMatcher(None, a, b, autojunk=False).find_longest_match(0, len(a), 0, len(b))
        if a and b
        else None
    )
    return {
        "piece_words": len(b),
        "copied_share": round(float(covered.mean()), 3) if len(b) else 0.0,
        "release_used": round(len(shared) / len(sa), 3) if sa else 0.0,
        "longest_copy": int(m.size) if m else 0,
    }


def churnalism(
    coverage: pd.DataFrame,
    releases: pd.DataFrame,
    pieces: pd.DataFrame,
    *,
    k: int = 5,
) -> pd.DataFrame:
    """How much each piece copies the release it covers.

    Adds to :func:`release_coverage` ``piece_words``, ``copied_share`` (share
    of the piece's words inside word sequences of length ``k`` also in the
    release), ``release_used`` (share of the release's sequences that the
    piece repeats), ``longest_copy`` (words of the longest passage copied) and
    ``reuse``: ``copy`` (half or more copied), ``heavy`` (a fifth or more),
    ``light`` (some passages) or ``original``.
    """
    rel = {str(r["unit_id"]): _text(r) for r in releases.to_dict("records")}
    pcs = {str(r["unit_id"]): _text(r) for r in pieces.to_dict("records")}
    rows = [
        text_reuse(rel.get(str(r), ""), pcs.get(str(u), ""), k=k)
        for r, u in zip(coverage["release_id"], coverage["unit_id"], strict=True)
    ]
    m = pd.DataFrame(
        rows, index=coverage.index, columns=["piece_words", "copied_share", "release_used", "longest_copy"]
    )
    out = pd.concat([coverage, m], axis=1)
    out["reuse"] = np.select(
        [out["copied_share"] >= 0.5, out["copied_share"] >= 0.2, out["longest_copy"] >= 12],
        ["copy", "heavy", "light"],
        default="original",
    )
    return out


_ASPECTS = [
    "replication_any",
    "preregistration",
    "open_data",
    "open_code",
    "open_access",
    "preprint",
    "peer_reviewed",
    "study_design",
    "sample_size",
    "limitations",
    "uncertainty",
    "independent_expert",
    "funding_conflicts",
    "novelty_claim",
    "source_cited",
]


def chain_mentions(coverage: pd.DataFrame, mentions: pd.DataFrame) -> pd.DataFrame:
    """For each link of release and piece, whether each aspect is kept, dropped, added or absent.

    ``mentions`` is :func:`scicomm.reproducibility_mentions` of releases and
    pieces together. One row per link and aspect: ``in_release``,
    ``in_piece`` and ``status``: ``kept`` (in both), ``dropped`` (in the
    release, not in the piece), ``added`` (in the piece only) or ``absent``.
    """
    m = mentions.astype({"unit_id": str}).set_index("unit_id")
    aspects = [a for a in _ASPECTS if a in m.columns]
    rows = []
    for r in coverage.to_dict("records"):
        rid, uid = str(r["release_id"]), str(r["unit_id"])
        if rid not in m.index or uid not in m.index:
            continue
        for a in aspects:
            x, y = bool(m.at[rid, a]), bool(m.at[uid, a])
            status = "kept" if x and y else "dropped" if x else "added" if y else "absent"
            rows.append(
                {
                    "release_id": rid,
                    "unit_id": uid,
                    "aspect": a,
                    "in_release": x,
                    "in_piece": y,
                    "status": status,
                }
            )
    return pd.DataFrame(rows, columns=["release_id", "unit_id", "aspect", "in_release", "in_piece", "status"])


def chain_summary(
    chain: pd.DataFrame, coverage: pd.DataFrame | None = None, *, by: str | None = None
) -> pd.DataFrame:
    """Per aspect (and group, such as ``outlet`` of :func:`release_coverage`): links, shares kept and added.

    ``pct_kept`` is the share of links where the release had the aspect and
    the piece kept it; ``pct_added`` the share where the release lacked it and
    the piece added it (for ``novelty_claim``, exaggeration added by the news).
    """
    d = chain
    keys = ["aspect"]
    if coverage is not None and by:
        d = d.merge(
            coverage[["release_id", "unit_id", by]].astype({"release_id": str, "unit_id": str}),
            on=["release_id", "unit_id"],
        )
        keys = [by, "aspect"]
    g = d.groupby(keys)
    out = pd.DataFrame(
        {
            "links": g.size(),
            "in_release": g["in_release"].sum(),
            "pct_kept": g.apply(
                lambda x: x.loc[x["in_release"], "in_piece"].mean() if x["in_release"].any() else np.nan
            ),
            "pct_added": g.apply(
                lambda x: x.loc[~x["in_release"], "in_piece"].mean() if (~x["in_release"]).any() else np.nan
            ),
        }
    )
    return out.round(3).reset_index()


def timeline(cited: pd.DataFrame) -> pd.DataFrame:
    """When each work reached press releases, news and social media.

    ``cited`` is :func:`scicomm.cited_research` of releases, news and posts
    together (``platform`` and ``kind`` tell them apart). One row per work:
    publication date, first release, first news item and first post, the
    hours between them, and how many of each.
    """
    from .research import _work_id

    d = cited.copy()
    d["work"] = _work_id(d)
    d = d.dropna(subset=["work"])
    d["t"] = pd.to_datetime(d["created_at"], utc=True, errors="coerce")
    kind = d.get("kind", pd.Series(None, index=d.index)).fillna("")
    d["stage"] = np.where(
        kind == "press_release", "release", np.where(d["platform"] == "news", "news", "social")
    )
    first = d.pivot_table(index="work", columns="stage", values="t", aggfunc="min")
    count = d.pivot_table(index="work", columns="stage", values="unit_id", aggfunc="nunique")
    out = pd.DataFrame(index=first.index)
    if "publication_date" in d:
        out["published"] = pd.to_datetime(
            d.groupby("work")["publication_date"].first(), utc=True, errors="coerce"
        )
    for s in ("release", "news", "social"):
        out[f"first_{s}"] = first.get(s, pd.NaT)
        out[f"n_{s}"] = count[s].fillna(0).astype(int) if s in count else 0

    def hours(a: str, b: str) -> pd.Series:
        return ((out[b] - out[a]).dt.total_seconds() / 3600).round(1)

    out["release_to_news_h"] = hours("first_release", "first_news")
    out["news_to_social_h"] = hours("first_news", "first_social")
    out["release_to_social_h"] = hours("first_release", "first_social")
    return out.reset_index()
