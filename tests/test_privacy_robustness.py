"""Pseudonyms that hide every trace of an account, and sources that refuse part of the data."""

import pandas as pd
import pytest

import scicomm as sc
from scicomm import research, sources
from scicomm._core import http
from scicomm.schema import conform, pseudonymise_results

POSTS = conform([
    {"platform": "bluesky", "unit_id": "p1", "author_handle": "Ana.bsky.social", "author_id": "did:plc:abc",
     "author_name": "Ana", "title": "Hi @ana.bsky.social", "text": "Thanks @ana.bsky.social. And @luis@fedi.org!",
     "query": "author:ana.bsky.social", "url": "https://bsky.app/profile/ana.bsky.social/post/1",
     "links": "https://bsky.app/profile/ana.bsky.social https://doi.org/10.1/a",
     "media_urls": "https://cdn.bsky.app/img/did:plc:abc/x.jpg"},
    {"platform": "bluesky", "unit_id": "p2", "author_handle": "who.int", "author_id": "did:plc:who",
     "author_name": "WHO", "text": "By @who.int.", "query": "author:who.int", "url": "https://who.int/1"},
])  # fmt: skip


def test_no_trace_of_the_account_is_left():
    d = sc.pseudonymise(POSTS, salt="s", keep=["who.int"])
    row = d.iloc[0]
    everything = " ".join(str(v) for v in row.tolist()).lower()
    assert "ana" not in everything and "did:plc:abc" not in everything and "luis" not in everything
    code = row["author_handle"]
    assert row["text"].startswith(f"Thanks @{code}. And @acct_") and row["text"].endswith("!")
    assert row["title"] == f"Hi @{code}" and row["query"] == f"author:{code}"
    assert row["links"] == "https://doi.org/10.1/a"
    assert d.loc[1, ["author_handle", "text", "query"]].tolist() == [
        "who.int",
        "By @who.int.",
        "author:who.int",
    ]


def test_result_tables_take_the_same_pseudonyms():
    tables = {"by_account": pd.DataFrame({"author_handle": ["Ana.bsky.social", "who.int"], "posts": [1, 1]}),
              "note": "text"}  # fmt: skip
    out = pseudonymise_results(tables, POSTS, salt="s", keep=["who.int"])
    code = sc.pseudonymise(POSTS, salt="s").loc[0, "author_handle"]
    assert out["by_account"]["author_handle"].tolist() == [code, "who.int"] and out["note"] == "text"


def test_refused_comments_are_reported(monkeypatch):
    def refuse(*args, **kwargs):
        raise http.SourceError("HTTP 403")

    monkeypatch.setattr(sources._net, "get_json", refuse)
    with pytest.warns(UserWarning, match="abcdefghijk"):
        assert sc.youtube_comments(["abcdefghijk"], api_key="k").empty


def test_a_doi_with_a_comma_is_quoted():
    assert research._any_of(["10.1/a,b", "10.1/c"]) == '"10.1/a,b"|10.1/c'
