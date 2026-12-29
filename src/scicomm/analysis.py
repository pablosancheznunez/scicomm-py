"""Engagement, change over time and comparison of groups of posts."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import pandas as pd

__all__ = ["cliffs_delta", "compare", "engagement", "over_time"]


def engagement(posts: pd.DataFrame) -> pd.DataFrame:
    """Engagement of each post, comparable within a platform.

    Returns ``unit_id``, ``platform``, ``interactions`` (likes + shares +
    replies + quotes), ``per_view`` (interactions per 1,000 views),
    ``per_follower`` (per 1,000 followers) and ``percentile`` (rank of
    interactions among the posts of the same platform, 0-100). Platforms count
    differently, so compare percentiles across platforms, not raw numbers.
    """
    d = posts.copy()
    parts = [pd.to_numeric(d[c], errors="coerce") for c in ("likes", "shares", "replies", "quotes") if c in d]
    inter = pd.concat(parts, axis=1).sum(axis=1, min_count=1) if parts else pd.Series(np.nan, index=d.index)
    views = pd.to_numeric(d["views"], errors="coerce") if "views" in d else pd.Series(np.nan, index=d.index)
    fol = (
        pd.to_numeric(d["author_followers"], errors="coerce")
        if "author_followers" in d
        else pd.Series(np.nan, index=d.index)
    )
    out = pd.DataFrame(
        {
            "unit_id": d["unit_id"],
            "platform": d.get("platform"),
            "interactions": inter,
            "per_view": (1000 * inter / views.where(views > 0)).round(2),
            "per_follower": (1000 * inter / fol.where(fol > 0)).round(2),
        }
    )
    out["percentile"] = (out.groupby("platform", dropna=False)["interactions"].rank(pct=True) * 100).round(1)
    return out


def over_time(
    posts: pd.DataFrame, *, freq: str = "MS", by: str | None = None, measure: str | None = None
) -> pd.DataFrame:
    """Posts per period (``freq``: ``D``, ``W``, ``MS``, ``QS``, ``YS``), optionally by group.

    With ``measure`` (a numeric column, such as one from :func:`engagement`
    merged into the posts) also gives its median per period.
    """
    d = posts.copy()
    d["_t"] = pd.to_datetime(d["created_at"], errors="coerce", utc=True).dt.tz_localize(None)
    d = d.dropna(subset=["_t"])
    keys: list[pd.Grouper | str] = [pd.Grouper(key="_t", freq=freq)]
    if by:
        keys.append(by)
    g = d.groupby(keys, dropna=False)
    out = g.size().rename("posts").to_frame()
    if measure:
        out["median_" + measure] = g[measure].median()
    out = out.reset_index().rename(columns={"_t": "period"})
    return out


def cliffs_delta(a: Sequence[float] | pd.Series, b: Sequence[float] | pd.Series) -> float:
    """Cliff's delta: P(a > b) - P(a < b), from -1 to 1; robust to skewed counts such as likes."""
    x = np.asarray(pd.Series(a).dropna(), dtype=float)
    y = np.asarray(pd.Series(b).dropna(), dtype=float)
    if not len(x) or not len(y):
        return float("nan")
    ys = np.sort(y)
    greater = np.searchsorted(ys, x, side="left").sum()
    less = (len(ys) - np.searchsorted(ys, x, side="right")).sum()
    return float((greater - less) / (len(x) * len(y)))


def compare(table: pd.DataFrame, measure: str, by: str, *, reference: str | None = None) -> pd.DataFrame:
    """Compare a measure across groups: n, median, mean, and Cliff's delta of each group against a reference.

    The reference is ``reference`` or the largest group. Cliff's delta reads
    as negligible below 0.147, small below 0.33, medium below 0.474 and large
    above (Romano et al., 2006).
    """
    d = table[[by, measure]].copy()
    d[measure] = pd.to_numeric(d[measure], errors="coerce")
    sizes = d.groupby(by)[measure].count()
    if sizes.empty:
        raise ValueError(f"There are no groups to compare in {by!r}.")
    ref = reference if reference is not None else sizes.idxmax()
    base = d.loc[d[by] == ref, measure]
    rows = []
    for grp, g in d.groupby(by):
        delta = cliffs_delta(g[measure], base) if grp != ref else 0.0
        mag = abs(delta)
        rows.append(
            {
                by: grp,
                "n": int(g[measure].count()),
                "median": g[measure].median(),
                "mean": round(float(g[measure].mean()), 3),
                "delta_vs_ref": round(delta, 3),
                "magnitude": "negligible"
                if mag < 0.147
                else "small"
                if mag < 0.33
                else "medium"
                if mag < 0.474
                else "large",
            }
        )
    out = pd.DataFrame(rows)
    out.attrs["reference"] = ref
    return out
