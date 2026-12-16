"""Record real API responses for the tests: ``python tests/fixtures/record.py``.

Each recording is a JSON file ``{url: body}`` that the tests replay with
``scicomm._core.http.use_transport``, so that a change in a platform's format
shows up as a failing test after re-recording. Only institutional accounts and
published works are recorded; bodies are trimmed to the fields scicomm reads.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parents[1] / "src"))

import scicomm as sc  # noqa: E402
from scicomm._core import http  # noqa: E402

KEEP_WORK = {
    "id", "doi", "display_name", "title", "publication_year", "publication_date", "type", "language",
    "primary_location", "primary_topic", "open_access", "ids", "cited_by_count", "fwci", "is_retracted",
    "abstract_inverted_index", "authorships", "funders", "awards",
}  # fmt: skip


def _trim(url: str, body: object) -> object:
    if "api.openalex.org" in url and isinstance(body, dict):
        for w in body.get("results", []):
            for k in list(w):
                if k not in KEEP_WORK:
                    del w[k]
            w["authorships"] = [{"countries": a.get("countries", [])} for a in w.get("authorships", [])[:5]]
            if w.get("abstract_inverted_index"):  # first 60 words are enough for the tests
                w["abstract_inverted_index"] = {
                    k: [p for p in v if p < 60]
                    for k, v in w["abstract_inverted_index"].items()
                    if min(v) < 60
                }
    return body


def record(name: str, action) -> None:
    calls: dict[str, object] = {}
    real = http._requests_transport

    def recording(url, headers, timeout):
        res = real(url, headers, timeout)
        if res.ok:
            calls[url] = _trim(url, json.loads(res.body))
        return res

    previous = http._settings.transport
    http._settings.transport = recording
    try:
        action()
    finally:
        http._settings.transport = previous
    (HERE / f"{name}.json").write_text(json.dumps(calls, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(f"{name}: {len(calls)} responses")


POSTS = pd.DataFrame(
    {
        "unit_id": ["t:1", "t:2", "t:3", "t:4"],
        "platform": ["x", "bluesky", "bluesky", "youtube"],
        "author_handle": ["a", "b", "c", "a"],
        "created_at": [
            "2011-03-01T10:00:00Z",
            "2024-05-01T00:00:00Z",
            "2024-05-03T00:00:00Z",
            "2024-06-01T00:00:00Z",
        ],
        "text": [
            "Vaccines and autism https://doi.org/10.1016/S0140-6736(97)11096-0",
            "New paper doi:10.1038/s41586-021-03819-2 AlphaFold",
            "Attention: arXiv:1706.03762 and https://doi.org/10.1038/s41586-021-03819-2",
            "PMID: 31978945",
        ],
    }
)

if __name__ == "__main__":
    import tempfile

    http.configure(cache=tempfile.mkdtemp())  # empty cache: every response is fetched and recorded
    record("research", lambda: sc.cited_research(POSTS))
    record("mastodon", lambda: sc.mastodon_account("ec_euclid", max_results=3))
    record("bluesky", lambda: sc.bluesky_author("newscientist.com", max_results=3))
    record(
        "funded",
        lambda: sc.funded_works("erc", since="2025-01-01", until="2025-12-31", country="ES", max_results=3),
    )
    record("sinc", lambda: sc.institution_posts("sinc", max_results=3))
    POSTS.to_csv(HERE / "research_posts.csv", index=False)
