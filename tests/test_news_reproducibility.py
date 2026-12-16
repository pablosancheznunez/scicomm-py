"""News sources and reproducibility in science communication.

Feeds, pages and API answers are written here in the formats the services
use (RSS 2.0, Atom, Google News RSS, GDELT DOC 2.0, JATS from PubMed Central,
OpenAlex), so that no outlet's text is copied into the repository.
"""

from __future__ import annotations

import json

import pandas as pd

import scicomm as sc
from scicomm._core import http
from scicomm.reproducibility import _fold

RSS = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:dc="http://purl.org/dc/elements/1.1/"
     xmlns:content="http://purl.org/rss/1.0/modules/content/">
<channel><title>Agencia de prueba</title>
<item><title>Un fármaco reduce la migraña</title>
<link>https://agencia.example/n/1</link><guid>https://agencia.example/n/1</guid>
<pubDate>Wed, 16 Dec 2026 11:01:53 +0100</pubDate><dc:creator>Ana Pérez</dc:creator>
<category>Salud</category>
<description><![CDATA[<p>Un <b>ensayo</b> con 1.200 pacientes.</p>]]></description></item>
<item><title>Glaciares</title><link>https://agencia.example/n/2</link>
<pubDate>Tue, 15 Dec 2026 09:00:00 GMT</pubDate><description>Resumen.</description></item>
</channel></rss>"""

ATOM = """<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom"><title>Outlet</title>
<entry><title>Black holes</title><link rel="alternate" href="https://outlet.example/a"/>
<id>tag:outlet,1</id><published>2026-12-14T10:00:00Z</published>
<author><name>Lee</name></author><summary>Short.</summary></entry></feed>"""

GOOGLE = """<?xml version="1.0"?><rss version="2.0"><channel><title>Google News</title>
<item><title>Estudio sobre el café - El Diario</title><link>https://news.google.com/rss/articles/X1</link>
<pubDate>Wed, 16 Dec 2026 09:46:00 GMT</pubDate><description>Estudio sobre el café El Diario</description>
<source url="https://www.eldiario.example">El Diario</source></item></channel></rss>"""

PAGE = """<html><head><meta property="og:title" content="Título de la página">
<script type="application/ld+json">{"@context":"https://schema.org","@graph":[{"@type":"NewsArticle",
"headline":"Un fármaco reduce la migraña","datePublished":"2026-12-16T10:00:00+01:00",
"articleBody":"El ensayo aleatorizado, prerregistrado en ClinicalTrials.gov, incluyó a 1.200 pacientes. Los datos están disponibles en abierto en Zenodo. Los autores advierten de que los resultados deben ser replicados en otras poblaciones."}]}
</script></head><body><nav><p>Menú de navegación con muchas palabras que no son la noticia.</p></nav>
<article><p>El ensayo aleatorizado incluyó a 1.200 pacientes y se publica en la revista The Lancet.</p>
<p><a href="https://doi.org/10.1016/S0140-6736(26)01234-5">Estudio</a> y <a href="https://otra.example">otra</a>.</p>
</article><footer><p>Aviso legal y otras cosas del pie de página de la web.</p></footer></body></html>"""


def test_feeds_rss_and_atom_into_the_post_table():
    with http.use_transport({"https://agencia.example/rss": RSS, "https://outlet.example/atom": ATOM}):
        rss = sc.read_feed("https://agencia.example/rss", source="agencia", lang="es")
        atom = sc.read_feed("https://outlet.example/atom")
    assert list(rss.columns) == list(sc.COLUMNS)
    assert rss["platform"].eq("news").all() and rss["kind"].eq("article").all()
    assert rss.loc[0, "unit_id"] == "news:https://agencia.example/n/1"
    assert rss.loc[0, "created_at"] == "2026-12-16T10:01:53Z"  # converted to UTC
    assert rss.loc[0, "text"] == "Un ensayo con 1.200 pacientes."  # tags removed
    assert rss.loc[0, "author_handle"] == "agencia" and rss.loc[0, "hashtags"] == "salud"
    assert json.loads(rss.loc[0, "source_record"])["byline"] == "Ana Pérez"
    assert (
        atom.loc[0, "url"] == "https://outlet.example/a" and atom.loc[0, "author_handle"] == "outlet.example"
    )
    assert atom.loc[0, "created_at"] == "2026-12-14T10:00:00Z"


def test_news_feeds_select_by_language_country_and_kind_and_skip_broken_feeds():
    es_papers = [k for k, f in sc.FEEDS.items() if f["country"] == "ES" and f["kind"] == "newspaper"]
    assert {"elpais_ciencia", "abc_ciencia", "lavanguardia_ciencia"} <= set(es_papers)
    assert {f["kind"] for f in sc.FEEDS.values()} >= {"agency", "newspaper", "magazine", "press_release"}
    feeds = {
        sc.FEEDS["sinc"]["url"]: RSS,
        sc.FEEDS["smc_es"]["url"]: RSS.replace("agencia.example", "smc.example"),
    }
    with http.use_transport(feeds):
        d = sc.news_feeds(["sinc", "smc_es", "abc_ciencia"])  # abc gives 404 here: skipped with a warning
    assert set(d["author_handle"]) == {"sinc", "smc_es"} and len(d) == 4
    assert sc.outlets(d).set_index("author_handle").loc["sinc", "kind"] == "agency"


def test_google_news_keeps_each_headline_outlet():
    with http.use_transport({"https://news.google.com/rss/search": GOOGLE}):
        d = sc.google_news("café estudio")
    assert d.loc[0, "author_handle"] == "El Diario" and d.loc[0, "author_id"] == "www.eldiario.example"
    assert d["text"].isna().all()


def test_gdelt_news_reads_articles_and_outlets():
    answer = {
        "articles": [
            {
                "url": "https://www.periodico.example/ciencia/1",
                "title": "Un estudio publicado en la revista Nature",
                "seendate": "20261216T094500Z",
                "domain": "periodico.example",
                "language": "Spanish",
                "sourcecountry": "Spain",
            }
        ]
    }
    with http.use_transport({sc.news.GDELT: answer}):
        d = sc.gdelt_news('"publicado en la revista"', lang="spanish", timespan="7d")
    assert d.loc[0, "author_handle"] == "periodico.example"
    assert d.loc[0, "created_at"] == "2026-12-16T09:45:00Z"
    assert "sourcelang:spanish" in d.loc[0, "query"]


def test_article_text_reads_the_body_links_and_structured_data():
    articles = pd.DataFrame(
        {"unit_id": ["news:1"], "url": ["https://agencia.example/n/1"], "text": ["Resumen."]}
    )
    d = sc.article_text(articles, fetch=lambda url: PAGE)
    body = d.loc[0, "text"]
    assert "prerregistrado" in body and "Menú" not in body and "Aviso legal" not in body
    assert d.loc[0, "fetched"]
    assert d.loc[0, "links"].split() == [
        "https://doi.org/10.1016/S0140-6736(26)01234-5",
        "https://otra.example",
    ]
    assert d.loc[0, "title"] == "Título de la página"
    assert d.loc[0, "created_at"] == "2026-12-16T09:00:00Z"
    unread = sc.article_text(articles, fetch=lambda url: None)
    assert unread.loc[0, "text"] == "Resumen." and not unread.loc[0, "fetched"]


def test_read_articles_from_addresses_and_media_cloud_exports(tmp_path):
    d = sc.read_articles(["https://www.diario.example/a/1"], fetch_text=False)
    assert d.loc[0, "author_handle"] == "www.diario.example" and d.loc[0, "platform"] == "news"
    f = tmp_path / "mc.csv"
    pd.DataFrame(
        {
            "id": ["9"],
            "title": ["T"],
            "url": ["https://m.example/x"],
            "publish_date": ["2026-12-01 10:00:00"],
            "media_name": ["m.example"],
            "media_url": ["m.example"],
            "language": ["es"],
        }
    ).to_csv(f, index=False)
    mc = sc.read_posts(f, preset="mediacloud")
    assert mc.loc[0, "platform"] == "news" and mc.loc[0, "author_handle"] == "m.example"


TEXTS = pd.DataFrame(
    {
        "unit_id": ["a", "b", "c", "d", "e"],
        "title": None,
        "text": [
            # Spanish, very transparent
            "El ensayo aleatorizado, prerregistrado en ClinicalTrials.gov, incluyó a 1.200 pacientes. Los datos "
            "están disponibles en abierto en Zenodo y el código en GitHub. El trabajo, todavía un preprint en "
            "medRxiv que no ha sido revisado por pares, deberá ser replicado en otras poblaciones, advierte "
            "María Gil, que no ha participado en el estudio. El intervalo de confianza del 95 % fue amplio. "
            "Una limitación es que fue financiado por la farmacéutica.",
            # English, hype and nothing else
            "Breakthrough! For the first time, scientists found coffee prevents dementia.",
            # Viral replication is not research replication
            "El virus se replica en las células del pulmón más rápido de lo que se pensaba.",
            # Failed replication and the crisis
            "Other teams failed to replicate the famous finding, a sign of psychology's replication crisis.",
            # Peer reviewed, in mice, with a journal
            "The peer-reviewed study in mice was published in the journal Cell.",
        ],
    }
)


def test_reproducibility_mentions_in_spanish_and_english():
    m = sc.reproducibility_mentions(TEXTS).set_index("unit_id")
    a = m.loc["a"]
    for col in (
        "preregistration",
        "open_data",
        "open_code",
        "preprint",
        "replication_needed",
        "replication",
        "independent_expert",
        "uncertainty",
        "limitations",
        "funding_conflicts",
        "study_design",
        "sample_size",
    ):
        assert a[col], col
    assert a["review_status"] == "preprint" and a["design_type"] == "trial" and a["sample_n"] == 1200
    assert a["open_practices"] == "preregistration open_data open_code"
    assert a["transparency"] >= 0.8
    assert json.loads(a["evidence"])["open_data"][0].count("Zenodo") == 1  # original text, with accents
    b = m.loc["b"]
    assert b["novelty_claim"] and not b["replication_any"] and b["transparency"] == 0
    assert not m.loc["c", "replication"]  # a virus replicating
    d = m.loc["d"]
    assert d["replication_failed"] and d["replication"] and d["reproducibility_debate"]
    e = m.loc["e"]
    assert e["review_status"] == "peer_reviewed" and e["design_type"] == "animal" and e["source_cited"]


def test_links_to_the_study_count_as_citing_the_source():
    d = pd.DataFrame(
        {"unit_id": ["x"], "text": ["Un estudio nuevo."], "links": ["https://doi.org/10.1234/abc"]}
    )
    assert sc.reproducibility_mentions(d).loc[0, "source_cited"]


def test_fold_keeps_positions():
    s = "Él publicó en la revista Ñandú"
    assert len(_fold(s)) == len(s) and _fold(s) == "el publico en la revista nandu"


def test_profile_by_outlet():
    posts = TEXTS.assign(author_handle=["sinc", "x", "x", "sinc", "x"])
    p = sc.reproducibility_profile(posts).set_index("author_handle")
    assert p.loc["sinc", "units"] == 2 and p.loc["sinc", "pct_replication_any"] == 1.0
    assert p.loc["x", "pct_novelty_claim"] == round(1 / 3, 3)
    assert p.loc["sinc", "transparency"] > p.loc["x", "transparency"]


def test_availability_rules():
    a = sc.availability(
        {
            "open": "Data availability: the data are deposited in Zenodo (10.5281/zenodo.123). Code is on github.com/x/y.",
            "request": "The data that support the findings are available from the corresponding author upon "
            "reasonable request.",
            "none": "We studied mice.",
            "trial": "The trial was registered (NCT01234567).",
        }
    ).set_index("key")
    assert a.loc["open", "data"] == "open" and a.loc["open", "code"] == "open"
    assert a.loc["request", "data"] == "on_request" and a.loc["none", "data"] == "none"
    assert a.loc["trial", "registered"] == "clinicaltrials_gov"


JATS = """<?xml version="1.0"?><pmc-articleset><article><front><article-meta><title-group>
<article-title>A trial</article-title></title-group></article-meta></front>
<body><sec sec-type="methods"><title>Methods</title><p>The trial was preregistered (NCT01234567) and
randomised 300 patients.</p></sec></body>
<back><sec sec-type="data-availability"><title>Data availability</title><p>All data are deposited in
Zenodo (10.5281/zenodo.999).</p></sec><sec><title>Code availability</title><p>Code is available at
https://github.com/lab/trial.</p></sec></back></article></pmc-articleset>"""


def _works() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "doi": ["10.1234/trial", "10.1234/mice", "10.1234/pre"],
            "openalex_id": ["W1", "W2", "W3"],
            "pmcid": ["PMC111", None, None],
            "title": ["A randomized controlled trial", "Gut bacteria in mice", "A survey"],
            "abstract": [
                "We randomised 300 patients.",
                "In mice fed a fatty diet (n = 40), weight gain fell.",
                "An online survey of 2,000 adults.",
            ],
            "is_oa": [True, False, True],
            "oa_status": ["gold", "closed", "green"],
            "type": ["article", "article", "preprint"],
            "journal_type": ["journal", "journal", "repository"],
            "is_retracted": [False, True, False],
        }
    )


def _openalex_answers() -> dict[str, object]:
    base = "https://api.openalex.org/works?filter=cites%3A"
    return {
        base + "W1%2Ctitle_and_abstract.search%3Areplication": {
            "meta": {"count": 2},
            "results": [{"publication_year": 2026, "display_name": "A replication of the trial"}],
        },
        base + "W1%2Ctitle_and_abstract.search%3A%22failed": {"meta": {"count": 1}, "results": []},
        base + "W2": {"meta": {"count": 0}, "results": []},
        base + "W3": {"meta": {"count": 0}, "results": []},
        sc.reproducibility.EUTILS: JATS,
    }


def test_study_practices_from_metadata_full_text_and_later_works():
    with http.use_transport(_openalex_answers()):
        p = sc.study_practices(_works()).set_index("work")
    t = p.loc["10.1234/trial"]
    assert t["full_text"] and t["data"] == "open" and t["code"] == "open"
    assert "clinicaltrials_gov" in t["registered"] and t["design_type"] == "trial" and t["sample_n"] == 300
    assert t["replication_citing"] == 2 and t["failed_replication_citing"] == 1
    assert "A replication of the trial" in t["replication_titles"]
    m = p.loc["10.1234/mice"]
    assert m["data"] == "unknown" and m["design_type"] == "animal" and m["sample_n"] == 40 and m["retracted"]
    assert p.loc["10.1234/pre", "preprint"] and p.loc["10.1234/pre", "sample_n"] == 2000


def test_reproducibility_gap_between_studies_and_news():
    with http.use_transport(_openalex_answers()):
        practices = sc.study_practices(_works())
    cited = pd.DataFrame(
        {"unit_id": ["a", "b", "e"], "doi": ["10.1234/trial", "10.1234/mice", "10.1234/mice"]}
    )
    mentions = sc.reproducibility_mentions(TEXTS)
    gap = sc.reproducibility_gap(cited, mentions, practices)
    status = gap.set_index(["unit_id", "practice"])["status"]
    assert status["a", "open_data"] == "reported" and status["a", "open_code"] == "reported"
    assert status["a", "preregistration"] == "reported" and status["a", "replication"] == "reported"
    assert status["a", "open_access"] == "unreported"
    assert (
        status["a", "preprint"] == "claimed"
    )  # the piece calls it a preprint; the work is a journal article
    assert status["b", "open_data"] == "unknown" and status["b", "retraction"] == "unreported"
    assert status["e", "study_design"] == "reported"
    wide = sc.reproducibility_gap(cited, mentions, practices, long=False)
    assert {"open_data", "retraction"} <= set(wide.columns) and len(wide) == 3
    summary = sc.gap_summary(gap).set_index("practice")
    assert summary.loc["retraction", "studies_did"] == 2 and summary.loc["retraction", "pct_reported"] == 0


def test_replications_survive_an_openalex_refusal():
    refusal = http.Response("x", 429, b"", {}, "Too many requests")
    with http.use_transport({"https://api.openalex.org/": refusal}):
        import warnings

        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            r = sc.replications(["W9", "W8"])
    assert r.empty and any("OpenAlex did not answer" in str(x.message) for x in w)


def test_reproducibility_codebook():
    book = sc.codebooks.reproducibility()
    names = {v.name: v for v in book.variables}
    assert {"replication", "review_status", "open_data", "preregistration", "overall"} <= set(names)
    assert "needs_replication" in names["replication"].categories
    assert len(book.examples) == 2
