# ruff: noqa: E501
"""Do outlets correct their science news? Revisit articles and compare versions.

:func:`revisit` reads again articles collected before (with
:func:`scicomm.collect_news` or :func:`scicomm.article_text`) and compares
the text then and now: whether it changed, how much, which sentences were
added or removed, whether a correction or update note appears, and whether
the article was taken down. Run it weeks after collection, and again after a
study is retracted or fails to replicate, to see whether coverage followed.
:func:`revisit_corpus` does it for a corpus folder and keeps every check.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from datetime import datetime, timezone
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

import pandas as pd

from ._core import http
from .news import _extract, load_news
from .reproducibility import _fold

__all__ = ["CORRECTION_NOTES", "revisit", "revisit_corpus"]

CORRECTION_NOTES = re.compile(
    r"\bfe de (?:errores|erratas|errates)\b|\bcorreccion:|\bnota (?:de la redaccion|del editor|de redaccion)\b|"
    r"\b(?:este|esta) (?:articulo|noticia|informacion) (?:ha sido|fue) (?:corregid|actualizad|modificad|rectificad)\w*|"
    r"\brectificacion\b|\bse ha corregido\b|\bhemos corregido\b|\bactualizad[oa] (?:el|a las|el dia)\b|"
    r"\bcorrection:|\bcorrections? (?:was|were|has been) made\b|\bthis (?:article|story) (?:was|has been) "
    r"(?:amended|corrected|updated)\b|\beditor'?s note\b|\bclarification:|\bwe have corrected\b|"
    r"\bupdated on\b|\bcorrigid[oa]\b|\bnota da redacao\b|\bcorreccio\b"
)
_SENT = re.compile(r"(?<=[.!?…])\s+(?=[A-ZÁÉÍÓÚÑ¿¡«“\"])")


def _sentences(text: str) -> list[str]:
    return [s.strip() for s in _SENT.split(text or "") if len(s.strip()) > 20]


def _compare(old: str, new: str) -> dict[str, Any]:
    a, b = _sentences(old), _sentences(new)
    sa, sb = set(a), set(b)
    added = [s for s in b if s not in sa]
    removed = [s for s in a if s not in sb]
    ratio = SequenceMatcher(None, old or "", new or "", autojunk=False).ratio() if (old or new) else 1.0
    note_now = bool(CORRECTION_NOTES.search(_fold(new or "")))
    note_before = bool(CORRECTION_NOTES.search(_fold(old or "")))
    return {
        "changed": (old or "").strip() != (new or "").strip(),
        "similarity": round(ratio, 3),
        "added": " | ".join(added[:5]) or None,
        "removed": " | ".join(removed[:5]) or None,
        "n_added": len(added),
        "n_removed": len(removed),
        "correction_note": note_now and not note_before,
    }


def revisit(
    articles: pd.DataFrame,
    *,
    fetch: Callable[[str], tuple[int, str | None]] | None = None,
) -> pd.DataFrame:
    """Read the articles again and compare them with the text collected before.

    Parameters
    ----------
    articles
        Articles with ``unit_id``, ``url`` and the ``text`` read before.
    fetch
        A function ``url -> (status, html)`` to use instead of the network.

    Returns
    -------
    pandas.DataFrame
        One row per article: ``unit_id``, ``url``, ``checked_at``, ``status``
        (HTTP status), ``gone`` (404 or 410: taken down), ``changed``,
        ``similarity`` (0 to 1, of the texts), ``added`` and ``removed``
        (up to five sentences each), their counts, ``correction_note`` (a
        correction or update note appeared) and ``text_now``.
        Pages that now fail for other reasons (paywall, blocking) are
        ``changed`` ``None``.

    """

    def get(url: str) -> tuple[int, str | None]:
        res = http.get(url, delay=1.0, headers={"Accept": "text/html"})
        return (res.status or 0), (http.decode(res) if res.ok else None)

    reader = fetch or get
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    rows = []
    for r in articles.to_dict("records"):
        url = r.get("url")
        if not isinstance(url, str):
            continue
        status, html = reader(url)
        row: dict[str, Any] = {"unit_id": r.get("unit_id"), "url": url, "checked_at": now, "status": status}
        row["gone"] = status in (404, 410)
        body = _extract(html)[0] if html else None
        old = r.get("text")
        if body and isinstance(old, str) and old.strip():
            row.update(_compare(old, body))
        else:
            row.update({"changed": True if row["gone"] else None,  # nothing to compare
                        "similarity": None, "added": None,
                        "removed": None, "n_added": 0, "n_removed": 0, "correction_note": False})  # fmt: skip
        row["text_now"] = body
        rows.append(row)
    if not rows and len(articles.columns):
        blank = pd.DataFrame({"unit_id": [""], "url": [""], "text": [""]})
        return revisit(blank, fetch=lambda url: (0, None)).head(0)
    return pd.DataFrame(rows)


def revisit_corpus(
    folder: str | Path,
    *,
    older_than_days: float = 30,
    only: pd.Series | None = None,
    fetch: Callable[[str], tuple[int, str | None]] | None = None,
) -> pd.DataFrame:
    """Revisit the corpus' articles older than ``older_than_days`` and keep the result in ``revisions-<time>.jsonl.gz``.

    ``only`` restricts it to some ``unit_id`` (for example, articles about
    studies retracted since). Each run appends its checks to the file, so the
    history of every article is kept; returns this run's checks.
    """
    out = Path(folder)
    d = load_news(out)
    if only is not None:
        d = d[d["unit_id"].isin(set(only))]
    when = pd.to_datetime(d["created_at"], utc=True, errors="coerce")
    d = d[when <= pd.Timestamp.now(tz="UTC") - pd.Timedelta(days=older_than_days)]
    checks = revisit(d, fetch=fetch)
    if len(checks):
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        checks.to_json(out / f"revisions-{stamp}.jsonl.gz", orient="records", lines=True, force_ascii=False)
    return checks
