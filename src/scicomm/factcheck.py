"""Have the claims in posts already been checked? Google Fact Check Tools.

Fact-checkers (members of the IFCN and others) publish their verdicts with
ClaimReview markup, which Google's Fact Check Tools API makes searchable.
:func:`fact_checks` searches it; :func:`match_claims` searches it for every
sentence that :func:`scicomm.claims` finds, so that posts repeating a claim
already rated can be identified.

The API needs a free key from Google Cloud (enable *Fact Check Tools API*),
in ``FACTCHECK_API_KEY`` (or ``GOOGLE_API_KEY``). A match means that a
similar claim was checked, not that the post says the same thing: read the
review before coding a post as repeating it.
"""

from __future__ import annotations

import os
from collections.abc import Iterable
from typing import Any

import pandas as pd

from . import _net
from .schema import utc_now

__all__ = ["fact_checks", "match_claims"]

FACTCHECK = "https://factchecktools.googleapis.com/v1alpha1/claims:search"
COLUMNS = [
    "query", "claim", "claimant", "claim_date", "publisher", "publisher_site", "review_url",
    "review_title", "rating", "review_date", "review_language", "retrieved_at",
]  # fmt: skip


def _key(api_key: str | None) -> str:
    key = api_key or os.environ.get("FACTCHECK_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not key:
        raise ValueError(
            "Google Fact Check Tools needs an API key: api_key= or FACTCHECK_API_KEY "
            "(Google Cloud Console, enable 'Fact Check Tools API')."
        )
    return key


def fact_checks(
    queries: str | Iterable[str],
    *,
    language: str | None = None,
    max_per_query: int = 20,
    max_age_days: int | None = None,
    publisher: str | None = None,
    api_key: str | None = None,
) -> pd.DataFrame:
    """Search published fact-checks, one row per review found.

    Parameters
    ----------
    queries
        Text to search for: a claim, a few keywords.
    language
        Language of the reviews (``"es"``, ``"en"``...); all by default.
    max_per_query
        Reviews kept per query.
    max_age_days
        Only reviews of claims made at most this many days ago.
    publisher
        Only reviews by this site (``"maldita.es"``, ``"newtral.es"``...).
    api_key
        Key; by default ``FACTCHECK_API_KEY`` or ``GOOGLE_API_KEY``.

    Returns
    -------
    pandas.DataFrame
        ``query``, ``claim``, ``claimant``, ``claim_date``, ``publisher``,
        ``publisher_site``, ``review_url``, ``review_title``, ``rating`` (the
        fact-checker's own words: "False", "Engañoso"...), ``review_date``,
        ``review_language`` and ``retrieved_at``.

    """
    key = _key(api_key)
    rows: list[dict[str, Any]] = []
    for q in [queries] if isinstance(queries, str) else list(queries):
        q = " ".join(str(q).split())
        if not q:
            continue
        found, token = 0, None
        while found < max_per_query:
            params = {
                "query": q,
                "languageCode": language,
                "maxAgeDays": max_age_days,
                "reviewPublisherSiteFilter": publisher,
                "pageSize": min(50, max_per_query - found),
                "pageToken": token,
                "key": key,
            }
            data = _net.get_object(FACTCHECK, params, delay=0.5, cache=True)
            claims = data.get("claims") or []
            for c in claims:
                for r in c.get("claimReview") or []:
                    pub = r.get("publisher") or {}
                    rows.append(
                        {
                            "query": q,
                            "claim": c.get("text"),
                            "claimant": c.get("claimant"),
                            "claim_date": c.get("claimDate"),
                            "publisher": pub.get("name"),
                            "publisher_site": pub.get("site"),
                            "review_url": r.get("url"),
                            "review_title": r.get("title"),
                            "rating": r.get("textualRating"),
                            "review_date": r.get("reviewDate"),
                            "review_language": r.get("languageCode"),
                            "retrieved_at": utc_now(),
                        }
                    )
            found += len(claims)
            token = data.get("nextPageToken")
            if not token or not claims:
                break
    return pd.DataFrame(rows, columns=COLUMNS)


def match_claims(
    claims: pd.DataFrame,
    *,
    language: str | None = None,
    max_per_claim: int = 5,
    max_words: int = 12,
    api_key: str | None = None,
) -> pd.DataFrame:
    """Search fact-checks for every claim sentence, one row per claim and review.

    Parameters
    ----------
    claims
        The table of :func:`scicomm.claims` (``unit_id`` and ``sentence``).
    language
        Language of the reviews.
    max_per_claim
        Reviews kept per sentence.
    max_words
        Sentences are shortened to their first words (long queries find
        nothing): links, mentions and hashtags are removed first.
    api_key
        As in :func:`fact_checks`.

    Returns
    -------
    pandas.DataFrame
        ``unit_id`` and ``sentence`` of the claim, and the columns of
        :func:`fact_checks`.

    """
    import re

    if not {"unit_id", "sentence"} <= set(claims.columns):
        raise ValueError("match_claims() needs the table of claims(): unit_id and sentence.")
    out = []
    for r in claims[["unit_id", "sentence"]].drop_duplicates().to_dict("records"):
        text = re.sub(r"https?://\S+|[@#]\w+", " ", str(r["sentence"]))
        words = re.findall(r"[\w'%.,-]+", text)[:max_words]
        if len(words) < 3:
            continue
        found = fact_checks(" ".join(words), language=language, max_per_query=max_per_claim, api_key=api_key)
        if len(found):
            out.append(found.assign(unit_id=r["unit_id"], sentence=r["sentence"]))
    if not out:
        return pd.DataFrame(columns=["unit_id", "sentence", *COLUMNS])
    res = pd.concat(out, ignore_index=True)
    return res[["unit_id", "sentence", *COLUMNS]]
