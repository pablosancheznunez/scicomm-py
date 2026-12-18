"""A small corpus to practise with, offline."""

from __future__ import annotations

import gzip
import json
from importlib import resources

import pandas as pd

from .schema import conform

__all__ = ["example_posts"]


def example_posts() -> pd.DataFrame:
    """Return 360 invented posts and news items about five real studies, to practise with.

    The posts are made up: no real account wrote them, and their counts of
    views and likes are drawn at random. The studies, their DOIs and links are
    real (the AlphaFold paper, the Pfizer vaccine trial, the Reproducibility
    Project, the spread of false news on Twitter, and the retracted Wakefield
    paper), so :func:`scicomm.cited_research` finds them in OpenAlex. They
    come from YouTube, Bluesky, Mastodon, TikTok and news sites, in Spanish and
    English, during 2025. Use them to learn the tools, never as data.

    Examples
    --------
    >>> import scicomm
    >>> posts = scicomm.example_posts()
    >>> len(posts), sorted(posts["platform"].unique())[:2]
    (360, ['bluesky', 'mastodon'])

    """
    path = resources.files("scicomm") / "data" / "example_posts.json.gz"
    with gzip.open(str(path), "rt", encoding="utf-8") as f:
        posts = conform(pd.DataFrame(json.load(f)))
    posts.attrs["provenance"] = {
        "source": "scicomm.example_posts()",
        "note": "Invented posts about real studies, for practice.",
    }
    return posts
