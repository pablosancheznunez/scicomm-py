"""Charts of scicomm studio, in Altair; platforms keep their colours everywhere."""

from __future__ import annotations

import altair as alt
import pandas as pd

from .theme import platform_scale

__all__ = ["bars", "engagement", "over_time", "shares"]


def _platforms(d: pd.DataFrame) -> list[str]:
    return sorted(d["platform"].dropna().astype(str).unique())


def _scale(d: pd.DataFrame) -> alt.Scale:
    """Colour scale that gives each platform of ``d`` its colour."""
    spec = platform_scale(_platforms(d))
    return alt.Scale(domain=spec["domain"], range=spec["range"])


def over_time(per_period: pd.DataFrame, *, y_title: str = "posts", freq: str = "MS") -> alt.Chart:
    """Stacked posts per period and platform, from :func:`scicomm.over_time` with ``by="platform"``."""
    d = per_period.copy()
    d["period"] = pd.to_datetime(d["period"])
    fmt = {"W": "%Y-%m-%d", "MS": "%Y-%m", "QS": "%Y-%m"}.get(freq, "%Y-%m-%d")
    d["label"] = d["period"].dt.strftime(fmt)
    if freq == "QS":
        d["label"] = d["period"].dt.year.astype(str) + " T" + d["period"].dt.quarter.astype(str)
    order = sorted(d["label"].unique())
    return (
        alt.Chart(d)
        .mark_bar()
        .encode(
            x=alt.X(
                "label:O", title=None, sort=order, axis=alt.Axis(labelAngle=-45 if len(order) > 14 else 0)
            ),
            y=alt.Y("posts:Q", title=y_title, stack=True),
            color=alt.Color("platform:N", scale=_scale(d), title=None),
            tooltip=["label:N", "platform:N", "posts:Q"],
        )
        .properties(height=280)
    )


def engagement(eng: pd.DataFrame, *, y_title: str = "interactions (log scale)") -> alt.Chart:
    """Interactions of each post, per platform, on a log scale: one dot per post and the median."""
    d = eng.dropna(subset=["interactions"]).copy()
    d = d[d["interactions"] > 0]
    scale = _scale(d)
    dots = (
        alt.Chart(d)
        .mark_circle(size=34, opacity=0.45)
        .encode(
            x=alt.X("platform:N", title=None, axis=alt.Axis(labelAngle=0)),
            xOffset=alt.XOffset("jitter:Q"),
            y=alt.Y(
                "interactions:Q",
                scale=alt.Scale(type="log"),
                title=y_title,
                axis=alt.Axis(values=[10**k for k in range(9)], format="~s"),
            ),
            color=alt.Color("platform:N", scale=scale, legend=None),
            tooltip=["unit_id", "interactions", "percentile"],
        )
        .transform_calculate(jitter="random()")
    )
    median = (
        alt.Chart(d)
        .mark_tick(thickness=3, size=46, color="#24163A")
        .encode(x="platform:N", y="median(interactions):Q")
    )
    return (dots + median).properties(height=300)


def bars(table: pd.DataFrame, x: str, y: str, *, title: str = "", x_title: str | None = None) -> alt.Chart:
    """Horizontal bars, longest on top; bars are coloured by platform when ``y`` is ``platform``."""
    enc: dict[str, object] = {
        "x": alt.X(f"{x}:Q", title=x_title if x_title is not None else x),
        "y": alt.Y(f"{y}:N", sort="-x", title=None, axis=alt.Axis(labelLimit=260)),
        "tooltip": [y, x],
    }
    if y == "platform":
        enc["color"] = alt.Color("platform:N", scale=_scale(table), legend=None)
    return alt.Chart(table).mark_bar().encode(**enc).properties(title=title, height=70 + 26 * len(table))


def shares(table: pd.DataFrame, category: str, *, by: str = "platform", x_title: str = "share") -> alt.Chart:
    """Share of each category within each group, as stacked bars that add up to 100 %."""
    d = table.groupby([by, category], dropna=False).size().rename("n").reset_index()
    d[category] = d[category].astype(str)
    return (
        alt.Chart(d)
        .mark_bar()
        .encode(
            y=alt.Y(f"{by}:N", title=None),
            x=alt.X("n:Q", stack="normalize", title=x_title, axis=alt.Axis(format="%")),
            color=alt.Color(f"{category}:N", title=None),
            tooltip=[by, category, "n"],
        )
        .properties(height=110 + 36 * d[by].nunique())
    )
