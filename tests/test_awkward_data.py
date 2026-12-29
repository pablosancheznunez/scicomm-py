"""Data and answers as they come: blanks, repeated rows and servers that fail."""

import io
import json

import numpy as np
import pandas as pd
import pytest

import scicomm as sc
from scicomm import codebooks, news
from scicomm._core import http
from scicomm.studio.exports import posts_html, to_excel


def test_timeline_with_only_one_kind_of_piece():
    cited = pd.DataFrame(
        {"unit_id": ["a"], "doi": ["10.1/x"], "platform": ["news"], "created_at": ["2026-01-02T00:00:00Z"]}
    )
    row = sc.timeline(cited).iloc[0]
    assert row["n_news"] == 1 and row["n_release"] == 0 and pd.isna(row["release_to_news_h"])


def test_nothing_found_gives_empty_tables():
    posts = sc.example_posts().head(0)
    assert sc.cited_research(posts).empty
    chain = sc.chain_mentions(
        pd.DataFrame(columns=["release_id", "unit_id"]), pd.DataFrame(columns=["unit_id"])
    )
    assert list(sc.chain_summary(chain).columns) == ["aspect", "links", "in_release", "pct_kept", "pct_added"]
    pairs = pd.DataFrame(columns=["unit_id", "text", "title", "abstract", "doi", "journal", "year"])
    codes = sc.code_fidelity(pairs, codebooks.fidelity(), ask=lambda *a, **k: {})
    assert codes.empty and {"post_unit_id", "work"} <= set(codes.columns)
    with pytest.raises(ValueError, match="no groups"):
        sc.compare(pd.DataFrame({"g": [None], "m": [1]}), "m", "g")


def test_repeated_mentions_and_blank_flags():
    m = pd.DataFrame({"unit_id": ["r", "r", "p"], "sample_size": [True, True, False]})
    cover = pd.DataFrame({"release_id": ["r"], "unit_id": ["p"]})
    chain = sc.chain_mentions(cover, m, aspects=["sample_size"])
    assert chain["status"].tolist() == ["dropped"]
    blank = chain.astype({"in_piece": object}).assign(in_piece=None)
    assert sc.chain_summary(blank)["pct_kept"].tolist() == [0]


def test_validation_sample_with_repeated_posts():
    posts = sc.example_posts()
    twice = pd.concat([posts, posts])
    out = sc.validation_sample(twice, sc.reproducibility_mentions(twice), n=5)
    assert out["unit_id"].is_unique


@pytest.mark.parametrize("body", [b"", b"[]", b"<html><body>Down</body>"])
def test_a_feed_that_is_not_a_feed(body):
    with http.use_transport({"https://a.org/f": body}), pytest.raises(http.SourceError, match="feed"):
        sc.read_feed("https://a.org/f")


@pytest.mark.parametrize("body", [b"null", b"[]"])
def test_answers_without_the_expected_shape(body):
    def answer(url, headers, timeout):
        return http.Response(url, 200, body)

    with http.use_transport(answer):
        for call in (
            lambda: sc.papers(["10.1/x"]),
            lambda: sc.bluesky_author("a.b"),
            lambda: sc.mastodon_account("a"),
            lambda: sc.youtube_videos(["x"], api_key="k"),
        ):
            with pytest.raises(http.SourceError, match="expected"):
                call()


def test_gdelt_answer_cut_short_is_asked_again():
    asked = []

    def answer(url, headers, timeout):
        asked.append(url)
        return http.Response(url, 200, b'{"articles": [' if len(asked) == 1 else b'{"articles": []}')

    with http.use_transport(answer):
        assert news._gdelt_get("https://api.gdeltproject.org/x") == {"articles": []}


def test_funders_without_a_name():
    work = {
        "id": "https://openalex.org/W1",
        "doi": "https://doi.org/10.1/x",
        "funders": [{"display_name": None}],
    }

    def answer(url, headers, timeout):
        return http.Response(url, 200, json.dumps({"results": [work]}).encode())

    with http.use_transport(answer):
        assert sc.papers(["10.1/x"])["funders"].isna().all()


def test_dates_with_a_time_zone():
    since = pd.Timestamp("2026-01-01", tz="Europe/Madrid")
    with http.use_transport(lambda url, headers, timeout: http.Response(url, 200, b"[]")):
        assert sc.mastodon_hashtag("x", since=since).empty


def test_columns_without_any_value():
    posts = sc.example_posts().assign(text=np.nan)
    sc.reproducibility_mentions(posts)
    sc.health_news_criteria(posts)


def test_excel_takes_any_text(tmp_path):
    posts = sc.example_posts().head(3).assign(text="a\x0bb", title=None)
    book = to_excel({"Posts": posts, "posts": posts})
    assert len(pd.read_excel(io.BytesIO(book), sheet_name=None)) == 2
    sc.coding_sheet(posts, codebooks.fidelity(), tmp_path / "s.xlsx")
    assert pd.read_excel(tmp_path / "s.xlsx")["text"].tolist() == ["a b"] * 3


def test_posts_without_text_author_or_date_are_drawn():
    posts = pd.DataFrame(
        {"platform": ["news", np.nan], "text": np.nan, "title": np.nan, "created_at": np.nan}
    )
    assert "nan" not in posts_html(posts, {})


def test_a_missing_text_is_not_the_word_nan():
    posts = pd.DataFrame({"unit_id": ["a"], "title": [np.nan], "text": [np.nan]})
    prompts = []
    sc.code_texts(posts, codebooks.fidelity(), ask=lambda prompt, *a: prompts.append(prompt) or {})
    assert prompts[0].endswith("Text:\n")
    row = sc.claim_strength(posts.assign(text="Smoking causes cancer.")).iloc[0]
    assert row["title_level"] is None and row["evidence"] == "Smoking causes cancer."


def test_tables_without_rows_keep_their_columns():
    posts = sc.example_posts()
    works = pd.DataFrame({"doi": ["10.1/x"], "title": ["t"], "abstract": ["a"]})
    book = codebooks.fidelity()
    for f in (
        sc.text_features,
        sc.claim_strength,
        sc.science_links,
        lambda t: sc.revisit(t.assign(url="https://a.org"), fetch=lambda url: (0, None)),
        lambda t: sc.code_texts(t, book, ask=lambda *a: {}),
    ):
        assert list(f(posts.head(0)).columns) == list(f(posts.head(2)).columns)
    none = sc.study_practices(works.head(0), full_text=False, replication=False)
    assert "design_type" in none and none.empty
    codes = sc.code_texts(posts.head(0), book, ask=lambda *a: {})
    assert "alpha" in sc.reliability(codes) and "alpha" in sc.stability(codes)


def test_codebooks_and_codes_saved_by_excel(tmp_path):
    rows = pd.DataFrame({"variable": "v", "question": "?", "category": ["sí", "NA"], "definition": None})
    rows.to_csv(tmp_path / "b.csv", sep=";", index=False, encoding="cp1252")
    rows.to_excel(tmp_path / "b.xlsx", index=False)
    for name in ("b.csv", "b.xlsx"):
        assert sc.codebook(tmp_path / name)["v"].categories == ["sí", "NA"]
    (tmp_path / "c.csv").write_text("unit_id;v\n1;NA\n", "utf-16")
    codes = sc.read_codes(tmp_path / "c.csv")
    assert codes[["unit_id", "value"]].values.tolist() == [["1", "NA"]]


@pytest.mark.parametrize(
    "name, text", [("a.csv", ""), ("a.xlsx", "x"), ("a.json", "[1]"), ("a.csv", "x\n1\n")]
)
def test_files_of_another_kind_are_said_to_be_so(tmp_path, name, text):
    (tmp_path / name).write_text(text)
    for read in (sc.codebook, sc.read_codes, *([sc.read_posts] if name == "a.json" else [])):
        with pytest.raises(ValueError, match=r"cannot be read|is not|need|does not hold"):
            read(tmp_path / name)
