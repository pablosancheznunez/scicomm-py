"""Press releases, the chain from release to news, voices, revisions, more channels, report and manifest.

Answers are written here in the formats the services use (EurekAlert's
sitemap and page data, Crossref, Telegram's preview, podcast RSS, Wikipedia
and Wikimedia), so that no outlet's text is copied into the repository.
"""

from __future__ import annotations

import json

import pandas as pd

import scicomm as sc
from scicomm._core import http

SITEMAP = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">
<url><loc>https://www.eurekalert.org/news-releases/100</loc><news:news>
<news:publication><news:name>EurekAlert</news:name><news:language>en</news:language></news:publication>
<news:genres>PressRelease</news:genres><news:publication_date>2026-12-10</news:publication_date>
<news:title>Vaccine trial protects older adults</news:title>
<news:keywords>/Health and medicine/Clinical medicine/Preventive medicine/Vaccination, /Social sciences/Aging</news:keywords>
</news:news></url>
<url><loc>https://www.eurekalert.org/news-releases/101</loc><news:news>
<news:publication><news:name>EurekAlert</news:name><news:language>en</news:language></news:publication>
<news:publication_date>2026-12-11</news:publication_date><news:title>Black holes merge</news:title>
<news:keywords>/Physical sciences/Astronomy</news:keywords></news:news></url>
</urlset>"""

RELEASE_PAGE = """<html><head><script>dataLayer = ({"page":{"pageInfo":{"author":"Universidad de Ejemplo"}},
"ea_report":{"headline":"Vaccine trial protects older adults","release_category":"Peer-Reviewed Publication",
"owner_name":"Universidad de Ejemplo","journal_name":"The Lancet Example","meeting_name":"",
"public_release_date":"2026-12-10 09:00:00","embargo_status":"public"}});</script></head>
<body><article><p>The randomised trial of 3,000 adults over 65 found that the new vaccine cut hospital admissions by half,
researchers at the Universidad de Ejemplo report in The Lancet Example.</p>
<p>The study was preregistered and its data are openly available in Zenodo, and the authors say it must be replicated
in other countries before policy changes.</p></article>
<div><strong>Journal</strong><p>The Lancet Example</p></div>
<div><h4>Method of Research</h4><p>Randomized controlled/clinical trial</p></div>
<div><h4>Subject of Research</h4><p>People</p></div>
<div><h4>Article Title</h4><p>A vaccine for older adults: a randomised trial</p></div>
<div><h4>Article Publication Date</h4><p>9-Dec-2026</p></div>
<div><h4>COI Statement</h4><p>The authors declare no competing interests.</p></div>
</body></html>"""

CROSSREF = {
    "message": {
        "items": [
            {
                "DOI": "10.1016/EXAMPLE.2026.1",
                "title": ["A vaccine for older adults: a randomised trial"],
                "container-title": ["The Lancet Example"],
            }
        ]
    }
}


def test_eurekalert_sitemap_pages_and_doi_by_title():
    answers = {
        "https://www.eurekalert.org/sitemap/2026-12/sitemap.xml": SITEMAP,
        "https://www.eurekalert.org/news-releases/100": RELEASE_PAGE,
        "https://www.eurekalert.org/news-releases/101": "<html><body><p>Short.</p></body></html>",
        "https://api.crossref.org/works": CROSSREF,
    }
    with http.use_transport(answers):
        d = sc.eurekalert("2026-12-01", "2026-12-31", subjects="vaccination")
    assert len(d) == 1
    r = d.iloc[0]
    assert r["kind"] == "press_release" and r["platform"] == "news"
    assert r["author_handle"] == "Universidad de Ejemplo" and r["journal"] == "The Lancet Example"
    assert r["release_category"] == "Peer-Reviewed Publication" and r["method"].startswith("Randomized")
    assert r["article_date"] == "2026-12-09T00:00:00Z" and r["release_time"] == "2026-12-10T14:00:00Z"
    assert r["coi_statement"] == "The authors declare no competing interests."
    assert r["doi"] == "10.1016/example.2026.1"  # not on the page: found in Crossref by title and journal
    assert "preregistered" in r["text"] and "Vaccination" in r["subjects"]
    with http.use_transport(answers):
        everything = sc.eurekalert("2026-12-01", "2026-12-31", details=False)
    assert len(everything) == 2 and everything["institution"].isna().all()


def test_doi_from_title_needs_a_close_title_and_the_same_journal():
    with http.use_transport({"https://api.crossref.org/works": CROSSREF}):
        assert sc.doi_from_title("A vaccine for older adults: a randomised trial", "Lancet Example")
        assert sc.doi_from_title("Something else entirely about vaccines", None) is None
        assert sc.doi_from_title("A vaccine for older adults: a randomised trial", "Nature") is None


RELEASES = pd.DataFrame(
    {
        "unit_id": ["r1", "r2"],
        "platform": "news",
        "kind": "press_release",
        "author_handle": ["Universidad de Ejemplo", "Observatorio"],
        "created_at": ["2026-12-10T09:00:00Z", "2026-12-11T09:00:00Z"],
        "title": ["Vaccine trial protects older adults", "Two black holes merge in a distant galaxy"],
        "text": [
            "The randomised trial of 3,000 adults over 65 found that the new vaccine cut hospital admissions by "
            "half. The study was preregistered and its data are openly available in Zenodo. The authors say it "
            "must be replicated in other countries before policy changes.",
            "Astronomers observed two black holes merging in a distant galaxy using gravitational waves detected "
            "by the observatory network last spring.",
        ],
        "links": [None, None],
        "doi": ["10.1016/example.2026.1", None],
    }
)
NEWS = pd.DataFrame(
    {
        "unit_id": ["n1", "n2", "n3", "n4"],
        "platform": ["news", "news", "bluesky", "news"],
        "kind": ["article", "article", "post", "article"],
        "author_handle": ["diario", "revista", "someone", "diario"],
        "created_at": [
            "2026-12-10T12:00:00Z",
            "2026-12-12T08:00:00Z",
            "2026-12-10T10:00:00Z",
            "2026-12-30T08:00:00Z",
        ],
        "title": [
            "A breakthrough vaccine for older adults",
            "Black holes merge far away",
            None,
            "Black holes again",
        ],
        "text": [
            # copies the release almost word for word, drops the caveats, adds hype
            "For the first time, the randomised trial of 3,000 adults over 65 found that the new vaccine cut "
            "hospital admissions by half.",
            "Astronomers say two black holes merged in a distant galaxy, detected through gravitational waves.",
            "New vaccine halves admissions in older people https://doi.org/10.1016/example.2026.1",
            "Astronomers observed two black holes merging in a distant galaxy using gravitational waves.",
        ],
        "links": [None, None, None, None],
    }
)


def test_release_coverage_by_doi_and_by_text_within_a_window():
    cov = sc.release_coverage(RELEASES, NEWS, min_similarity=0.3)
    pairs = {(r, u): link for r, u, link in zip(cov["release_id"], cov["unit_id"], cov["link"], strict=True)}
    assert pairs[("r1", "n3")] == "doi"  # the post links the study
    assert pairs[("r1", "n1")] == "text" and pairs[("r2", "n2")] == "text"
    assert ("r2", "n4") not in pairs  # 19 days later: outside the window
    assert cov.set_index("unit_id").loc["n1", "lag_hours"] == 3.0
    only_doi = sc.release_coverage(RELEASES, NEWS, text_match=False)
    assert set(only_doi["unit_id"]) == {"n3"}


def test_churnalism_measures_copied_text():
    reuse = sc.text_reuse(RELEASES.loc[0, "text"], NEWS.loc[0, "text"])
    assert reuse["copied_share"] > 0.8 and reuse["longest_copy"] >= 15 and 0 < reuse["release_used"] < 0.6
    assert (
        sc.text_reuse("one two three four five six", "seven eight nine ten eleven twelve")["copied_share"]
        == 0
    )
    cov = sc.churnalism(sc.release_coverage(RELEASES, NEWS, min_similarity=0.3), RELEASES, NEWS)
    by = cov.set_index("unit_id")["reuse"]
    assert by["n1"] == "copy" and by["n2"] in ("original", "light")


def test_chain_mentions_show_what_is_lost_and_added():
    cov = sc.release_coverage(RELEASES, NEWS, min_similarity=0.3)
    m = sc.reproducibility_mentions(pd.concat([RELEASES, NEWS], ignore_index=True))
    chain = sc.chain_mentions(cov, m)
    s = chain[chain["unit_id"] == "n1"].set_index("aspect")["status"]
    assert (
        s["preregistration"] == "dropped"
        and s["open_data"] == "dropped"
        and s["replication_any"] == "dropped"
    )
    assert s["novelty_claim"] == "added" and s["sample_size"] == "kept"
    summary = sc.chain_summary(chain).set_index("aspect")
    assert (
        summary.loc["preregistration", "pct_kept"] == 0 and summary.loc["sample_size", "pct_kept"] == 0.5
    )  # the post drops it
    by_kind = sc.chain_summary(chain, cov, by="platform")
    assert set(by_kind["platform"]) == {"news", "bluesky"}


def test_timeline_from_release_to_news_and_social_media():
    cited = pd.DataFrame(
        {
            "unit_id": ["r1", "n1", "n3"],
            "platform": ["news", "news", "bluesky"],
            "kind": ["press_release", "article", "post"],
            "created_at": ["2026-12-10T09:00:00Z", "2026-12-10T12:00:00Z", "2026-12-11T09:00:00Z"],
            "doi": ["10.1/x", "10.1/x", "10.1/x"],
            "publication_date": ["2026-12-09"] * 3,
        }
    )
    t = sc.timeline(cited).iloc[0]
    assert t["n_release"] == 1 and t["n_news"] == 1 and t["n_social"] == 1
    assert t["release_to_news_h"] == 3.0 and t["news_to_social_h"] == 21.0


QUOTED = pd.DataFrame(
    {
        "unit_id": ["a", "b", "c"],
        "text": [
            "«Es un resultado prometedor, pero hay que replicarlo», explica Ana Pérez, investigadora del CSIC y "
            "autora principal del estudio. Luis Gómez, catedrático de la Universidad de Sevilla que no ha "
            "participado en el trabajo, advierte: «La muestra es pequeña y no permite concluir nada». "
            "“Seguiremos investigando en más pacientes”, añadió Pérez.",
            '"This could change how we treat migraine," said Dr. Jane Smith, chief executive of NeuroCo. '
            'According to Mark Lee, who was not involved in the research, "the trial was too short to judge safety."',
            "No quotes here, only a summary of the study.",
        ],
    }
)


def test_quotes_and_kinds_of_voice():
    q = sc.quotes(QUOTED)
    assert q["speaker"].tolist() == ["Ana Pérez", "Luis Gómez", "Ana Pérez", "Jane Smith", "Mark Lee"]
    assert q["voice"].tolist() == ["author", "independent", "author", "industry", "independent"]
    assert q["attribution"].tolist() == ["explicit", "explicit", "surname", "explicit", "explicit"]
    v = sc.voices(QUOTED, q).set_index("unit_id")
    assert v.loc["a", "n_quotes"] == 3 and v.loc["a", "n_speakers"] == 2
    assert v.loc["a", "author"] and v.loc["a", "independent"] and not v.loc["a", "only_authors"]
    assert v.loc["b", "industry"] and v.loc["c", "n_quotes"] == 0 and not v.loc["c", "independent"]


def test_quotes_with_long_roles_intermediate_phrases_and_continuations():
    text = (
        "La técnica no funciona en todos los casos. “Es poco sensible en las fases tempranas del cáncer”, dice en "
        "declaraciones a SMC España Olga Ruiz Piqueras, médica del Hospital Reina Sofía (Murcia), ajena al estudio. "
        "“Habrá que confirmarlo en más pacientes antes de usarlo”. Para Juan José Negro, experto de la Estación "
        "Biológica de Doñana (EBD-CSIC), que no ha participado en el estudio, esto refuerza una vieja idea: “Si el "
        "predador calcula mal, se queda con la cola de la mariposa”. “Nos sorprendió mucho el resultado final”, "
        "explica la autora principal del trabajo Yue Ni."
    )
    q = sc.quotes(pd.DataFrame({"unit_id": ["s"], "text": [text]}))
    assert q["speaker"].tolist() == ["Olga Ruiz Piqueras", "Olga Ruiz Piqueras", "Juan José Negro", "Yue Ni"]
    assert q["attribution"].tolist() == ["explicit", "continued", "sentence", "explicit"]
    assert q["voice"].tolist() == ["independent", "independent", "independent", "author"]


def test_revisit_finds_changes_corrections_and_removals():
    before = pd.DataFrame(
        {
            "unit_id": ["x", "y", "z"],
            "url": ["https://d.example/x", "https://d.example/y", "https://d.example/z"],
            "text": [
                "El estudio demuestra que el café previene la demencia. Los autores lo publican en Neurology.",
                "Un texto que no cambia nada de nada en absoluto.",
                "Una noticia que luego se borra de la web del medio.",
            ],
        }
    )
    pages = {
        "https://d.example/x": (
            200,
            "<article><p>El estudio sugiere que el café se asocia a menos demencia, sin probar causa.</p>"
            "<p>Los autores lo publican en Neurology.</p><p>Fe de errores: una versión anterior afirmaba que el "
            "café previene la demencia.</p></article>",
        ),
        "https://d.example/y": (
            200,
            "<article><p>Un texto que no cambia nada de nada en absoluto.</p></article>",
        ),
        "https://d.example/z": (404, None),
    }
    r = sc.revisit(before, fetch=lambda u: pages[u]).set_index("unit_id")
    assert r.loc["x", "changed"] and r.loc["x", "correction_note"] and r.loc["x", "n_added"] >= 1
    assert "previene" in r.loc["x", "removed"]
    assert not r.loc["y", "changed"] and r.loc["y", "similarity"] == 1.0
    assert r.loc["z", "gone"] and r.loc["z", "changed"]


def test_revisit_corpus_checks_old_articles_and_keeps_the_history(tmp_path):
    old = pd.DataFrame(
        {
            "unit_id": ["news:1"],
            "url": ["https://d.example/1"],
            "created_at": ["2026-01-01T00:00:00Z"],
            "text": ["Texto antiguo de la noticia."],
        }
    )
    old.to_json(tmp_path / "news-1.jsonl.gz", orient="records", lines=True)
    checks = sc.revisit_corpus(
        tmp_path, fetch=lambda u: (200, "<p>Texto nuevo de la noticia, ya actualizado por el medio.</p>")
    )
    assert checks.loc[0, "changed"] and len(list(tmp_path.glob("revisions-*.jsonl.gz"))) == 1


TELEGRAM = """<html><body>
<div class="tgme_widget_message_wrap js-widget_message_wrap"><div class="tgme_widget_message" data-post="canal/7">
<div class="tgme_widget_message_text js-message_text" dir="auto">Bulo desmentido: <a href="https://doi.org/10.1234/abc">el estudio</a> no dice eso.<br/>Más info.</div>
<span class="tgme_widget_message_views">12.5K</span><a class="tgme_widget_message_date" href="https://t.me/canal/7"><time datetime="2026-12-15T10:00:00+00:00" class="time">10:00</time></a></div></div>
<div class="tgme_widget_message_wrap js-widget_message_wrap"><div class="tgme_widget_message" data-post="canal/6">
<div class="tgme_widget_message_text js-message_text" dir="auto">Otro mensaje.</div>
<span class="tgme_widget_message_views">900</span><time datetime="2026-12-14T10:00:00+00:00" class="time">10:00</time></div></div>
</body></html>"""

PODCAST = """<?xml version="1.0"?><rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd">
<channel><title>Ciencia en voz alta</title><language>es</language>
<item><title>Vacunas y mayores</title><guid>ep-1</guid><pubDate>Mon, 14 Dec 2026 08:00:00 GMT</pubDate>
<description>Hablamos del ensayo.</description><enclosure url="https://audio.example/ep1.mp3" type="audio/mpeg"/>
<itunes:duration>00:25:30</itunes:duration></item></channel></rss>"""


def test_telegram_channel_and_podcast_episodes(tmp_path):
    with http.use_transport({"https://t.me/s/canal": TELEGRAM}):
        tg = sc.telegram_channel("@canal", max_results=10)
    assert tg["post_id"].tolist() == ["canal/7", "canal/6"] and tg.loc[0, "views"] == 12500
    assert tg.loc[0, "links"] == "https://doi.org/10.1234/abc" and "Más info" in tg.loc[0, "text"]
    assert tg.loc[0, "created_at"] == "2026-12-15T10:00:00Z" and tg.loc[0, "platform"] == "telegram"
    with http.use_transport(
        {"https://pod.example/feed": PODCAST, "https://audio.example/ep1.mp3": b"ID3audio"}
    ):
        eps = sc.podcast_episodes("https://pod.example/feed")
        saved = sc.download_episodes(eps, tmp_path)
    e = eps.iloc[0]
    assert (
        e["platform"] == "podcast"
        and e["duration_s"] == 1530
        and e["media_urls"] == "https://audio.example/ep1.mp3"
    )
    assert e["author_handle"] == "Ciencia en voz alta" and e["lang"] == "es"
    assert (tmp_path / saved.loc[0, "audio_file"].split("\\")[-1].split("/")[-1]).read_bytes() == b"ID3audio"


def test_wikipedia_citations_and_pageviews():
    search = {"query": {"search": [{"title": "AlphaFold"}, {"title": "Estructura terciaria"}]}}
    views = {"items": [{"views": 100}, {"views": 50}]}
    answers = {
        "https://es.wikipedia.org/w/api.php": search,
        "https://en.wikipedia.org/w/api.php": {"query": {"search": []}},
        "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/es.wikipedia/all-access/user/AlphaFold/": views,
    }
    with http.use_transport(answers):
        w = sc.wikipedia_citations(["10.1038/X"], languages=("es", "en"))
        pv = sc.wikipedia_pageviews(w, "2026-11-01", "2026-11-30")
    assert w["page"].tolist() == ["AlphaFold", "Estructura terciaria"] and (w["doi"] == "10.1038/x").all()
    assert w.loc[0, "url"] == "https://es.wikipedia.org/wiki/AlphaFold"
    assert pv["views"].tolist()[0] == 150 and pd.isna(pv["views"].tolist()[1])


def test_other_languages_in_reproducibility_rules():
    m = sc.reproducibility_mentions(
        [
            "L'estudi, que encara no s'ha revisat per experts, caldrà replicar-lo; les dades obertes són a Zenodo.",
            "O estudo, publicado na revista Nature, foi financiado pela FCT. Pela primeira vez, 1.200 pessoas.",
            "Lehen aldiz, datu irekiak argitaratu dituzte aldizkarian.",
        ]
    )
    assert m.loc[0, "preprint"] and m.loc[0, "replication_needed"] and m.loc[0, "open_data"]
    assert (
        m.loc[1, "source_cited"]
        and m.loc[1, "funding_conflicts"]
        and m.loc[1, "novelty_claim"]
        and m.loc[1, "sample_size"]
    )
    assert m.loc[2, "novelty_claim"] and m.loc[2, "open_data"] and m.loc[2, "source_cited"]
    langs = {f["lang"] for f in sc.FEEDS.values()}
    assert {"ca", "gl", "eu", "pt"} <= langs


def test_report_and_manifest(tmp_path):
    pieces = pd.concat([RELEASES, NEWS], ignore_index=True)
    m = sc.reproducibility_mentions(pieces)
    cov = sc.churnalism(sc.release_coverage(RELEASES, NEWS, min_similarity=0.3), RELEASES, NEWS)
    chain = sc.chain_mentions(cov, m)
    v = sc.voices(QUOTED)
    page = sc.report(
        pieces, tmp_path / "r.html", title="Prueba <1>", mentions=m, chain=chain, coverage=cov, voices=v
    )
    html = page.read_text("utf-8")
    assert "Prueba &lt;1&gt;" in html and "<script" not in html
    for heading in ("reproducibility", "copy press releases", "kept and lost"):
        assert heading in html
    info = sc.manifest(
        tmp_path / "m.json",
        {"pieces": pieces},
        codebooks=[sc.codebooks.reproducibility()],
        models={"rules": "scicomm rules"},
    )
    saved = json.loads((tmp_path / "m.json").read_text("utf-8"))
    assert saved["versions"]["scicomm"] == sc.__version__ and saved["tables"]["pieces"]["units"] == 6
    assert len(saved["tables"]["pieces"]["units_sha256"]) == 64 and "text" not in json.dumps(
        saved["tables"]["pieces"].get("queries", [])
    )
    assert saved["codebooks"][0]["title"].startswith("Reproducibility") and info["models"] == {
        "rules": "scicomm rules"
    }
