"""Check that every source still answers, and answers in the shape scicomm expects.

Platforms, news sites and press offices change their interfaces and move their
feeds without notice. This script makes one small request to each source,
including every feed of ``scicomm.FEEDS`` and ``scicomm.PRESS_OFFICES``, and
checks that rows come back with the fields that matter. It runs every week on
GitHub Actions and opens an issue when something breaks. A dead feed is fixed
by editing ``src/scicomm/data/feeds.json`` on the main branch: users get the
fix with ``scicomm.update_catalogs()``, without a new release.

Run it by hand with

    python validation/live_check.py [REPORT.md]

YouTube is checked only when YOUTUBE_API_KEY is set, and Bluesky (whose search
needs a session) only when BLUESKY_HANDLE and BLUESKY_APP_PASSWORD are set.
"""

from __future__ import annotations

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

Check = tuple[Callable[[], pd.DataFrame], tuple[str, ...]]


def _feed(spec: dict[str, str], key: str) -> Check:
    return (lambda: sc.read_feed(spec["url"], source=key, lang=spec["lang"]), ("url", "title"))


CHECKS: dict[str, Check] = {
    "bluesky": (
        lambda: (sc.bluesky_login(), sc.bluesky_search("science", max_results=5))[1],
        ("url", "text", "created_at"),
    ),
    "mastodon": (lambda: sc.mastodon_hashtag("science", max_results=5), ("url", "text", "created_at")),
    "youtube": (lambda: sc.youtube_search("science", max_results=5), ("url", "title", "created_at")),
    "gdelt": (lambda: sc.gdelt_news("vaccine", timespan="7d"), ("url", "title")),
    "google_news": (lambda: sc.google_news("ciencia"), ("url", "title")),
    "eurekalert": (lambda: sc.eurekalert(WEEK_AGO), ("url", "title")),
    "telegram": (lambda: sc.telegram_channel("durov", max_results=5), ("url", "text")),
    "crossref (retractions)": (lambda: sc.retraction_status([DOI]), ("retracted",)),
    "wikipedia (pageviews)": (
        lambda: sc.wikipedia_pageviews(pd.DataFrame({"page": ["NumPy"], "lang": ["en"]}), WEEK_AGO),
        ("views",),
    ),
}
CHECKS.update({f"feed: {k}": _feed(v, k) for k, v in sc.FEEDS.items()})
CHECKS.update({f"press office: {k}": _feed(v, k) for k, v in sc.PRESS_OFFICES.items()})

KEYS = {"youtube": ("YOUTUBE_API_KEY",), "bluesky": ("BLUESKY_APP_PASSWORD",)}


def run() -> pd.DataFrame:
    """Ask every source once and return one row per source with its status."""
    sc.configure(contact=CONTACT, progress=False, timeout=15)
    rows = []
    for name, (fn, fields) in CHECKS.items():
        if name in KEYS and not any(os.environ.get(k) for k in KEYS[name]):
            skipped = {"source": name, "status": "skipped", "rows": 0, "seconds": 0, "problem": "no API key"}
            rows.append(skipped)
            continue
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
        rows.append({"source": name, "status": status, "rows": n, "seconds": seconds, "problem": problem})
        print(f"{name}: {status} ({n} rows, {seconds} s) {problem}", file=sys.stderr, flush=True)
    return pd.DataFrame(rows)


def main() -> int:
    """Print the report (and write it to the file named on the command line); fail if a source broke."""
    report = run()
    bad = report[report["status"].isin(["broken", "changed"])]
    lines = [
        f"Live check of scicomm {sc.__version__}: {len(bad)} of {len(report)} sources need attention.",
        "",
        "| Source | Status | Rows | Seconds | Problem |",
        "| --- | --- | --- | --- | --- |",
    ]
    lines += [
        f"| {r.source} | {r.status} | {r.rows} | {r.seconds} | {str(r.problem).replace('|', '/')} |"
        for r in pd.concat([bad, report.drop(bad.index)]).itertuples(index=False)
    ]
    text = "\n".join(lines) + "\n"
    print(text)
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(text, encoding="utf-8")
    return 1 if len(bad) else 0


if __name__ == "__main__":
    sys.exit(main())
