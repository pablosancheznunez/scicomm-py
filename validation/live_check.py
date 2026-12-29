"""Check that every source still answers, and answers in the shape scicomm expects.

Platforms, news sites and press offices change their interfaces and move their
feeds without notice. This script makes one small request to each source,
including every feed of ``scicomm.FEEDS`` and ``scicomm.PRESS_OFFICES``, and
checks that rows come back with the fields that matter. It runs every week on
GitHub Actions and opens an issue when something breaks. A dead feed is fixed
by editing ``src/scicomm/data/feeds.json`` on the main branch: users get the
fix with ``scicomm.update_catalogs()``, without a new release.

Run it by hand with

    python validation/live_check.py [REPORT.md [STATE.json]]

YouTube is checked only when YOUTUBE_API_KEY is set, and Bluesky (whose search
needs a session) only when BLUESKY_HANDLE and BLUESKY_APP_PASSWORD are set.

A source that fails is asked again a minute later. STATE.json keeps the names
that failed, and the script exits with 1 only when a source fails in two
checks in a row, so a site that is down for a day opens no issue.
"""

from __future__ import annotations

import json
import os
import sys
import time
import traceback
import warnings
from collections.abc import Callable
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

import scicomm as sc

CONTACT = "https://github.com/pablosancheznunez/scicomm-py"
DOI = "10.1038/s41586-020-2649-2"  # Harris et al. (2020), Array programming with NumPy
WEEK_AGO = (date.today() - timedelta(days=7)).isoformat()
YEAR_AGO = (date.today() - timedelta(days=365)).isoformat()

Check = tuple[Callable[[], pd.DataFrame], tuple[str, ...]]


def _feed(spec: dict[str, str], key: str) -> Check:
    def read() -> pd.DataFrame:
        t = sc.read_feed(spec["url"], source=key, lang=spec["lang"])
        newest = str(t["created_at"].dropna().max())[:10]
        if newest[:2] == "20" and newest < YEAR_AGO:  # it answers, but not with news
            raise ValueError(f"nothing new since {newest}")
        return t

    return read, ("url", "title")


CHECKS: dict[str, Check] = {
    "bluesky": (
        lambda: (sc.bluesky_login(), sc.bluesky_search("science", max_results=5))[1],
        ("url", "text", "created_at"),
    ),
    "mastodon": (lambda: sc.mastodon_hashtag("science", max_results=5), ("url", "text", "created_at")),
    "youtube": (lambda: sc.youtube_search("science", max_results=5), ("url", "title", "created_at")),
    "gdelt": (lambda: sc.gdelt_news("vaccine", timespan="7d"), ("url", "title")),
    "google_news": (lambda: sc.google_news("ciencia"), ("url", "title")),
    "eurekalert": (lambda: sc.eurekalert(WEEK_AGO, max_results=5), ("url", "title")),
    "telegram": (lambda: sc.telegram_channel("durov", max_results=5), ("url", "text")),
    "crossref (retractions)": (lambda: sc.retraction_status([DOI]), ("retracted",)),
    "wikipedia (pageviews)": (
        lambda: sc.wikipedia_pageviews(pd.DataFrame({"page": ["NumPy"], "lang": ["en"]}), WEEK_AGO),
        ("views",),
    ),
}
CHECKS.update({f"feed: {k}": _feed(v, k) for k, v in sc.FEEDS.items()})
CHECKS.update({f"press office: {k}": _feed(v, k) for k, v in sc.PRESS_OFFICES.items()})

BAD = ("broken", "changed")
KEYS = {"youtube": ("YOUTUBE_API_KEY",), "bluesky": ("BLUESKY_APP_PASSWORD",)}


def ask(name: str) -> dict[str, object]:
    """Ask one source and return its row of the report."""
    fn, fields = CHECKS[name]
    if name in KEYS and not any(os.environ.get(k) for k in KEYS[name]):
        return {"source": name, "status": "skipped", "rows": 0, "seconds": 0, "problem": "no API key"}
    start = time.monotonic()
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            t = fn()
        empty = [f for f in fields if f not in t.columns or t[f].isna().all()]
        if t.empty:
            status, problem = "broken", "no rows"
        elif empty:
            status, problem = "changed", "empty: " + ", ".join(empty)
        else:
            status, problem = "ok", ""
        n = len(t)
    except Exception as e:  # report every failure, then carry on
        status, problem, n = "broken", f"{type(e).__name__}: {e}"[:300], 0
        traceback.print_exc()
    seconds = round(time.monotonic() - start, 1)
    print(f"{name}: {status} ({n} rows, {seconds} s) {problem}", file=sys.stderr, flush=True)
    return {"source": name, "status": status, "rows": n, "seconds": seconds, "problem": problem}


def run(wait: float = 60) -> pd.DataFrame:
    """Ask every source, and once more (after ``wait`` seconds) those that failed."""
    sc.configure(contact=CONTACT, progress=False, timeout=15)
    rows = {name: ask(name) for name in CHECKS}
    failed = [name for name, row in rows.items() if row["status"] in BAD]
    if failed:
        time.sleep(wait)
        rows.update({name: ask(name) for name in failed})
    return pd.DataFrame(rows.values())


def compare(report: pd.DataFrame, before: list[str]) -> tuple[list[str], list[str]]:
    """Split the sources that fail now into those that also failed in the last check and the new ones."""
    failing = report.loc[report["status"].isin(BAD), "source"].tolist()
    return [s for s in failing if s in before], [s for s in failing if s not in before]


def main() -> int:
    """Write the report and the list of failures; return 1 only if a source fails twice in a row."""
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    state = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    before = json.loads(state.read_text(encoding="utf-8")) if state and state.is_file() else []
    report = run()
    lasting, recent = compare(report, before)
    first = report["source"].isin(lasting + recent)
    lines = [
        f"Live check of scicomm {sc.__version__}, {len(report)} sources.",
        "",
        f"Failing in two checks in a row: {', '.join(lasting) or 'none'}.",
        f"Failing only in this one (often passing): {', '.join(recent) or 'none'}.",
        "",
        "| Source | Status | Rows | Seconds | Problem |",
        "| --- | --- | --- | --- | --- |",
    ]
    lines += [
        f"| {r.source} | {r.status} | {r.rows} | {r.seconds} | {str(r.problem).replace('|', '/')} |"
        for r in pd.concat([report[first], report[~first]]).itertuples(index=False)
    ]
    text = "\n".join(lines) + "\n"
    print(text)
    if out:
        out.write_text(text, encoding="utf-8")
    if state:
        state.write_text(json.dumps(lasting + recent), encoding="utf-8")
    return 1 if lasting else 0


if __name__ == "__main__":
    sys.exit(main())
