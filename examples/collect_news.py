r"""Collect science news every day, to build a corpus over months.

Run it once a day from a scheduler. On Windows (PowerShell):

    schtasks /Create /TN scicomm-news /SC DAILY /ST 08:00 /TR "python C:\dir\collect_news.py C:\dir\corpus"

On Linux or macOS, with cron (``crontab -e``):

    0 8 * * * python /path/to/collect_news.py /path/to/corpus

Each run adds the new articles of the feeds in scicomm.FEEDS (Spanish ones by
default; ``--all`` for every feed) and of GDELT searches, with their texts, and
writes a line per outlet to collect_log.csv. With ``--report``, it then rebuilds
the observatory (``scicomm.observatory``): indicators, report and manifest. The corpus holds full texts: keep
it private. Read it with ``scicomm.load_news(folder)``.
"""

from __future__ import annotations

import argparse
import warnings

import scicomm as sc

SEARCHES = ['"publicado en la revista"', '"published in the journal"']


def main() -> None:
    """Collect once and report what was added."""
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("folder", help="Folder of the corpus")
    p.add_argument("--all", action="store_true", help="Every feed in scicomm.FEEDS, not only Spanish ones")
    p.add_argument("--no-gdelt", action="store_true", help="Do not search GDELT")
    p.add_argument("--contact", default=None, help="Contact (email) added to scicomm's requests")
    p.add_argument(
        "--report", action="store_true", help="Rebuild the observatory (indicators, report) afterwards"
    )
    a = p.parse_args()
    if a.contact:
        sc.configure(contact=a.contact)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        new = sc.collect_news(
            a.folder,
            country=None if a.all else "ES",
            gdelt=() if a.no_gdelt else SEARCHES,
        )
    for w in caught:
        print("warning:", w.message)
    print(f"{len(new)} new articles; corpus: {len(sc.load_news(a.folder))}")
    if a.report:
        tables = sc.observatory(a.folder)
        print(
            f"observatory: {len(tables['codes'])} pieces coded, report in {a.folder}/observatory/report.html"
        )


if __name__ == "__main__":
    main()
