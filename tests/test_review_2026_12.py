"""Bugs found by reading the modules again (December 2026)."""

import importlib

import numpy as np
import pandas as pd
import pytest

import scicomm as sc
from scicomm import fidelity, news, pictures, pressreleases
from scicomm._core import http

voices = importlib.import_module("scicomm.voices")  # the package also has a function of that name


def test_similar_leaves_the_text_itself_out():
    t = pd.DataFrame({"unit_id": ["a", "b", "c"], "text": ["cancer risk mice", "cancer drug", "black hole"]})
    out = sc.embed_texts(t, text="text").similar("a", k=10)
    assert out["unit_id"].tolist() == ["b", "c"] and np.isfinite(out["similarity"]).all()


@pytest.mark.parametrize(
    ("role", "voice"),
    [
        ("an epidemiologist who studies influenza", "expert"),
        ("investigadora de esa universidad", "expert"),
        ("spokesperson for the WHO", "official"),
        ("ingeniera de la ESA", "official"),
        ("portavoz de la OMS", "official"),
    ],
)
def test_agencies_and_the_words_written_like_them(role, voice):
    assert voices._voice(role) == voice


def test_fidelity_pairs_without_text_or_with_years_as_decimals():
    cited = pd.DataFrame(
        {"unit_id": ["a", "b"], "text": [np.nan, "x"], "title": ["T", "U"], "abstract": ["A", "B"],
         "doi": ["10.1/a", "10.1/b"], "openalex_id": ["W1", "W2"], "journal": ["N", "N"], "year": [2024.0, np.nan]}
    )  # fmt: skip
    a, b = fidelity.fidelity_pairs(cited)["text"]
    assert "nan" not in a and "(N, 2024)" in a and "(N)" in b


def test_atom_entry_links_to_the_post_not_to_its_comments():
    feed = (
        b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>1</id><title>t</title>'
        b'<link rel="replies" href="https://b/comments"/><link rel="alternate" href="https://b/post"/></entry></feed>'
    )
    assert news._parse_feed(feed, "b", "en", "q")[0]["url"] == "https://b/post"


def test_media_rss_does_not_hide_the_text():
    feed = (
        b'<rss xmlns:media="http://search.yahoo.com/mrss/" xmlns:content="http://purl.org/rss/1.0/modules/content/">'
        b"<channel><item><title>t</title><link>https://b/1</link><description>short</description>"
        b'<media:content url="x.jpg"><media:credit>EFE</media:credit></media:content>'
        b"<content:encoded>The whole text</content:encoded></item></channel></rss>"
    )
    row = news._parse_feed(feed, "b", "en", "q")[0]
    assert row["text"] == "The whole text" and row["url"] == "https://b/1"


def test_article_in_latin_1(tmp_path, monkeypatch):
    monkeypatch.setattr(http._settings, "cache", tmp_path)
    text = "La investigaci\u00f3n espa\u00f1ola avanz\u00f3 seg\u00fan el m\u00e9dico del hospital."
    page = f"<head><meta charset='iso-8859-1'></head><article><p>{text}</p></article>".encode("latin-1")
    with http.use_transport({"https://a.org/1": page}):
        assert sc.read_articles(["https://a.org/1"])["text"].iloc[0] == text


def test_article_without_closing_tags_and_with_an_aside_inside_a_block():
    one, two = (
        "First paragraph with enough words to count here.",
        "Second paragraph with enough words to count.",
    )
    body = news._extract(f"<body><article><p>{one}<p>{two}</article><p>{one} Footer.</body>")[0]
    assert body == f"{one}\n\n{two}"
    aside = f"<article><blockquote>{one}<aside><p>Advert</p></aside> {two}</blockquote></article>"
    assert news._extract(aside)[0] == f"{one} {two}"


def test_gdelt_until_without_since():
    asked = []

    def answer(url, headers, timeout):
        asked.append(url)
        return http.Response(url, 200, b'{"articles": []}')

    with http.use_transport(answer):
        sc.gdelt_news("x", until="2026-10-01")
    assert "enddatetime=20261001000000" in asked[0] and "startdatetime=20260703" in asked[0]


def test_podcast_feed_with_a_blank_line_first():
    feed = b'\n<?xml version="1.0"?><rss><channel><title>B</title><item><title>a&nbsp;b</title></item></channel></rss>'
    with http.use_transport({"https://p.org/f": feed}):
        assert len(sc.podcast_episodes("https://p.org/f")) == 1


def test_telegram_since_with_a_time_zone():
    with http.use_transport({}):
        assert sc.telegram_channel("x", since=pd.Timestamp("2026-01-01", tz="UTC")).empty


def test_press_release_title_has_no_html_entities():
    html = "<b>Article Title</b> <p>Cats &amp; dogs</p>"
    assert pressreleases._labelled(html, "Article Title") == "Cats & dogs"


def test_revisit_an_article_that_had_no_text():
    html = "<article><p>A sentence that is long enough to be a paragraph.</p></article>"
    old = pd.DataFrame({"unit_id": ["a"], "url": ["https://a"], "text": [np.nan]})
    row = sc.revisit(old, fetch=lambda url: (200, html)).iloc[0]
    assert pd.isna(row["changed"]) and row["n_added"] == 0 and row["text_now"]


@pytest.mark.parametrize(
    ("caption", "credit", "kind"),
    [
        ("El jefe del laboratorio en la universidad", None, "research"),
        ("Investigadores del CSIC, una referencia", None, "research"),
        ("Fotograf\u00eda: Ana P\u00e9rez", "Ana P\u00e9rez", "unknown"),
        ("Cr\u00e9dito: Ana P\u00e9rez", "Ana P\u00e9rez", "unknown"),
        ("Imagen: EFE", "EFE", "stock_or_agency"),
    ],
)
def test_credits_of_pictures(caption, credit, kind):
    html = f'<figure><img src="https://a/x.jpg"><figcaption>{caption}</figcaption></figure>'
    row = pictures.images_from_html(html)[0]
    assert (row["credit"], row["source_kind"]) == (credit, kind)


def test_costs_in_symbols_and_years_in_catalan():
    texts = ["Vale 30 \u20ac al mes.", "It sells at $30.", "Fa tres anys que ho estudien.", "Sense dades."]
    out = sc.health_news_criteria(pd.DataFrame({"unit_id": list("abcd"), "text": texts}))
    assert out["costs"].tolist() == [True, True, False, False] and not out["availability"].any()


@pytest.mark.parametrize(
    ("text", "level", "advice"),
    [
        ("El aumento del riesgo de c\u00e1ncer preocupa.", "none", False),
        ("Muri\u00f3 a causa de un c\u00e1ncer.", "none", False),
        ("El l\u00edmite de velocidad y la salud.", "none", False),
        ("El paciente est\u00e1 en coma.", "none", False),
        ("El tabaco causa c\u00e1ncer.", "causal", False),
        ("El tratamiento aument\u00f3 el riesgo.", "causal", False),
        ("Coma fruta y limite la sal por su salud.", "none", True),
    ],
)
def test_nouns_written_like_verbs(text, level, advice):
    row = sc.claim_strength(pd.DataFrame({"unit_id": ["a"], "text": [text]})).iloc[0]
    assert (row["claim_level"], row["advice"]) == (level, advice)
