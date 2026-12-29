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
* :func:`translated_reuse` finds the sentences of a piece that say what a
  sentence of the release says, also across languages (an English release
  translated into a Spanish story), with a multilingual encoder.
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

from ._core.columns import said
from .links import science_links
from .nlp import Encoder, tfidf_encoder
from .reproducibility import _fold

__all__ = [
    "chain_mentions",
    "chain_summary",
    "churnalism",
    "release_coverage",
    "text_reuse",
    "timeline",
    "translated_reuse",
]

_WORD = re.compile(r"\w+", re.UNICODE)


def _text(r: Any) -> str:
    return " ".join(said(r.get(c)) for c in ("title", "text")).strip()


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
    encoder: Encoder | None = None,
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
    encoder
        Encoder for the texts, such as :func:`scicomm.st_encoder` (a
        multilingual model links an English release with a Spanish story);
        TF-IDF by default, which only links texts in the same language. With
        sentence embeddings, similarities run higher: raise
        ``min_similarity`` (around 0.8 for E5 models) and check a sample.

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
        enc = encoder or tfidf_encoder(texts_r + texts_p, languages=("en", "es"))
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


def chain_mentions(
    coverage: pd.DataFrame, mentions: pd.DataFrame, *, aspects: Sequence[str] | None = None
) -> pd.DataFrame:
    """For each link of release and piece, whether each aspect is kept, dropped, added or absent.

    ``mentions`` is :func:`scicomm.reproducibility_mentions` of releases and
    pieces together, or any table of ``True``/``False`` columns per
    ``unit_id`` (join :func:`scicomm.claim_strength` to follow advice,
    animal-to-human claims or boosters, and name them in ``aspects``). One row per link and aspect:
    ``in_release``,
    ``in_piece`` and ``status``: ``kept`` (in both), ``dropped`` (in the
    release, not in the piece), ``added`` (in the piece only) or ``absent``.
    """
    m = mentions.astype({"unit_id": str}).drop_duplicates("unit_id").set_index("unit_id")
    aspects = [a for a in (aspects or _ASPECTS) if a in m.columns]
    rows = []
    for r in coverage.to_dict("records"):
        rid, uid = str(r["release_id"]), str(r["unit_id"])
        if rid not in m.index or uid not in m.index:
            continue
        for a in aspects:
            x, y = (
                bool(m.at[rid, a] is True or m.at[rid, a] == 1),
                bool(m.at[uid, a] is True or m.at[uid, a] == 1),
            )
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
    d = chain.assign(
        in_release=chain["in_release"].eq(True).fillna(False).astype(bool),
        in_piece=chain["in_piece"].eq(True).fillna(False).astype(bool),
    )
    keys = ["aspect"]
    if coverage is not None and by:
        d = d.astype({"release_id": str, "unit_id": str}).merge(
            coverage[["release_id", "unit_id", by]].astype({"release_id": str, "unit_id": str}),
            on=["release_id", "unit_id"],
        )
        keys = [by, "aspect"]
    d = d.dropna(subset=keys)
    if d.empty:
        return pd.DataFrame(columns=[*keys, "links", "in_release", "pct_kept", "pct_added"])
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
    kind = d.get("kind", pd.Series(None, index=d.index)).astype(object).fillna("")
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
        none = pd.Series(pd.NaT, index=out.index, dtype="datetime64[ns, UTC]")
        out[f"first_{s}"] = first.get(s, none)
        out[f"n_{s}"] = count[s].fillna(0).astype(int) if s in count else 0

    def hours(a: str, b: str) -> pd.Series:
        return ((out[b] - out[a]).dt.total_seconds() / 3600).round(1)

    out["release_to_news_h"] = hours("first_release", "first_news")
    out["news_to_social_h"] = hours("first_news", "first_social")
    out["release_to_social_h"] = hours("first_release", "first_social")
    return out.reset_index()


_SENTENCE = re.compile(r"(?<=[.!?…])\s+")


def translated_reuse(
    coverage: pd.DataFrame,
    releases: pd.DataFrame,
    pieces: pd.DataFrame,
    encoder: Encoder,
    *,
    threshold: float = 0.85,
) -> pd.DataFrame:
    """Sentences of each piece that say what a sentence of the release says, in any language.

    Each sentence of the piece is matched with its most similar sentence of
    the release (cosine of ``encoder``'s vectors; use a multilingual
    :func:`scicomm.st_encoder`). Adds to ``coverage`` ``piece_sentences``,
    ``reused_sentences`` (best match at or above ``threshold``),
    ``reused_share`` and ``example`` (the closest pair). Close paraphrase and
    translation are reuse too, which word sequences
    (:func:`churnalism`) do not see. Check the threshold on a sample.
    """
    rel = {str(r["unit_id"]): _text(r) for r in releases.to_dict("records")}
    pcs = {str(r["unit_id"]): _text(r) for r in pieces.to_dict("records")}
    split = {k: [s for s in _SENTENCE.split(v) if len(s.split()) >= 5] for k, v in {**rel, **pcs}.items()}
    rows: list[dict[str, Any]] = []
    for rid, uid in zip(coverage["release_id"].astype(str), coverage["unit_id"].astype(str), strict=True):
        a, b = split.get(rid, []), split.get(uid, [])
        if not a or not b:
            rows.append(
                {"piece_sentences": len(b), "reused_sentences": 0, "reused_share": 0.0, "example": None}
            )
            continue
        sim = _unit(np.asarray(encoder(b), dtype=float)) @ _unit(np.asarray(encoder(a), dtype=float)).T
        best = sim.max(axis=1)
        hit = best >= threshold
        top = int(best.argmax())
        rows.append(
            {
                "piece_sentences": len(b),
                "reused_sentences": int(hit.sum()),
                "reused_share": round(float(hit.mean()), 3),
                "example": f"{b[top]} <> {a[int(sim[top].argmax())]}" if hit.any() else None,
            }
        )
    return pd.concat([coverage.reset_index(drop=True), pd.DataFrame(rows)], axis=1)
