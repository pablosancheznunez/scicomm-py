"""Exaggeration, health news criteria, retractions and citations, equity, images, cross-language reuse,
the observatory, the open dataset and validation by people. Texts are written here; answers of services
are replayed in their formats."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

import scicomm as sc
from scicomm._core import http

PIECES = pd.DataFrame(
    {
        "unit_id": list("abcdefg"),
        "title": [
            "El café previene la demencia",
            "El café se asocia a menos demencia",
            "Un fármaco podría frenar el alzhéimer",
            "Coffee linked to lower dementia risk",
            "Exercise cuts the risk of heart disease by 30%",
            "Nuevo fármaco frena el alzhéimer",
            None,
        ],
        "text": [
            "Un estudio observacional con 1.200 personas. Se recomienda tomar dos tazas al día.",
            "Los autores advierten de que el estudio no prueba causalidad.",
            "En ratones, el fármaco redujo las placas.",
            "The study suggests a link.",
            "That means 3 in 1,000 fewer cases in the study. People should walk more.",
            "El estudio se hizo en ratones y demuestra que el fármaco funciona.",
            "El Gobierno reduce el gasto y evita la crisis, según el ministro.",
        ],
    }
)


def test_claim_strength_levels_advice_animals_and_risks():
    cs = sc.claim_strength(PIECES).set_index("unit_id")
    assert cs["claim_level"].to_dict() == {
        "a": "causal",
        "b": "correlational",
        "c": "causal",  # the hedged headline, but "redujo" in mice in the text
        "d": "correlational",
        "e": "causal",
        "f": "causal",
        "g": "none",  # politics, not research: not counted
    }
    assert cs.loc["a", "advice"] and cs.loc["e", "advice"] and not cs.loc["b", "advice"]
    assert (
        cs.loc["f", "animal_to_human"]
        and cs.loc["c", "animal_to_human"]
        and not cs.loc["a", "animal_to_human"]
    )
    assert cs.loc["e", "relative_risk"] and cs.loc["e", "absolute_risk"] and not cs.loc["e", "relative_only"]
    assert cs.loc["f", "booster"] and cs.loc["d", "hedge"] and cs.loc["a", "title_level"] == "causal"
    assert cs.loc["c", "title_level"] == "hedged"
    assert "previene" in cs.loc["a", "evidence"]


def test_exaggeration_against_the_release_and_overclaiming_against_the_study():
    releases = pd.DataFrame(
        {"unit_id": ["r"], "title": ["Coffee linked to lower dementia risk"], "text": ["In a cohort."]}
    )
    pieces = pd.DataFrame(
        {"unit_id": ["p"], "title": ["El café previene la demencia"], "text": ["Tome café a diario."]}
    )
    cov = pd.DataFrame({"release_id": ["r"], "unit_id": ["p"]})
    ex = sc.exaggeration(cov, sc.claim_strength(pd.concat([releases, pieces]))).iloc[0]
    assert ex["release_level"] == "correlational" and ex["piece_level"] == "causal"
    assert ex["stronger"] and ex["advice_added"] and ex["exaggerated"] and not ex["weaker"]
    cited = pd.DataFrame({"unit_id": ["a", "f"], "doi": ["10.1/obs", "10.1/mice"]})
    practices = pd.DataFrame({"work": ["10.1/obs", "10.1/mice"], "design_type": ["observational", "animal"]})
    oc = sc.overclaiming(cited, sc.claim_strength(PIECES), practices).set_index("unit_id")
    assert (
        oc.loc["a", "causal_from_observational"]
        and oc.loc["f", "human_from_animal"]
        and oc["overclaim"].all()
    )


def test_health_news_criteria():
    x = pd.DataFrame(
        {
            "unit_id": ["h"],
            "text": [
                "El ensayo aleatorizado con 3.000 pacientes redujo los ingresos un 50%, de 4 de cada 100 a 2 de cada 100. "
                "Entre los efectos secundarios hubo fiebre. Tiene limitaciones: duró seis meses. El tratamiento cuesta "
                "300 euros y aún no está aprobado por la EMA. Frente al tratamiento habitual, mejora poco. "
                "«Es prometedor, pero hay que esperar a más datos», explica Ana Ruiz, investigadora del CSIC que no ha participado en el estudio. "
                "Financiado por la farmacéutica X."
            ],
        }
    )
    hn = sc.health_news_criteria(x).iloc[0]
    for c in (
        "costs",
        "benefits_quantified",
        "harms",
        "evidence_quality",
        "independent_sources",
        "conflicts",
        "alternatives",
        "availability",
    ):
        assert hn[c], c
    assert hn["beyond_release"] is None and hn["n_met"] == 8 and hn["share_met"] == 1.0


def test_retraction_status_and_pieces_after_the_retraction():
    crossref = {
        "message": {
            "items": [
                {
                    "DOI": "10.1/notice",
                    "update-to": [
                        {"DOI": "10.1/bad", "type": "retraction", "updated": {"date-parts": [[2020, 6, 1]]}}
                    ],
                }
            ]
        }
    }
    with http.use_transport({"https://api.crossref.org/works": crossref}):
        st = sc.retraction_status(["10.1/BAD"])
    assert (
        st.loc[0, "retracted"]
        and st.loc[0, "retraction_date"] == "2020-06-01"
        and st.loc[0, "notices"] == "10.1/notice"
    )
    cited = pd.DataFrame(
        {
            "unit_id": ["before", "after_silent", "after_told"],
            "doi": ["10.1/bad"] * 3,
            "platform": ["news", "bluesky", "news"],
            "created_at": ["2020-05-01T00:00:00Z", "2021-01-01T00:00:00Z", "2021-02-01T00:00:00Z"],
            "text": ["A study shows X.", "This study shows X!", "The study, since retracted, claimed X."],
        }
    )
    a = sc.after_retraction(cited, st).set_index("unit_id")
    assert (
        not a.loc["before", "after"]
        and a.loc["after_silent", "after"]
        and not a.loc["after_silent", "says_retracted"]
    )
    assert a.loc["after_told", "says_retracted"] and a.loc["after_told", "days_after"] > 200


def test_citations_by_year_and_attention():
    oa = {
        "results": [
            {
                "doi": "https://doi.org/10.1/a",
                "publication_year": 2020,
                "counts_by_year": [
                    {"year": 2021, "cited_by_count": 10},
                    {"year": 2020, "cited_by_count": 5},
                    {"year": 2019, "cited_by_count": 1},
                ],
            },
            {
                "doi": "https://doi.org/10.1/b",
                "publication_year": 2020,
                "counts_by_year": [{"year": 2021, "cited_by_count": 1}],
            },
            {"doi": "https://doi.org/10.1/c", "publication_year": 2020, "counts_by_year": []},
        ]
    }
    with http.use_transport({"https://api.openalex.org/works": oa}):
        t = sc.citation_trajectory(["10.1/a", "10.1/b", "10.1/c"])
    assert t[t["doi"] == "10.1/a"]["citations"].sum() == 16
    cited = pd.DataFrame(
        {
            "unit_id": ["r1", "n1", "n2", "s1", "n3"],
            "doi": ["10.1/a", "10.1/a", "10.1/a", "10.1/a", "10.1/b"],
            "platform": ["news", "news", "news", "bluesky", "news"],
            "kind": ["press_release", "article", "article", "post", "article"],
        }
    )
    at = sc.attention_and_citations(cited, t).set_index("doi")
    assert (
        at.loc["10.1/a", "n_release"] == 1
        and at.loc["10.1/a", "n_news"] == 2
        and at.loc["10.1/a", "n_social"] == 1
    )
    assert at.loc["10.1/a", "citations"] == 15  # the 2019 citation came before publication
    assert "attention" in at.attrs["spearman"]


def test_speaker_gender_balance_and_institutions():
    q = pd.DataFrame(
        {
            "unit_id": ["a", "a", "a", "b"],
            "speaker": ["Ana Pérez", "Ana Pérez", "Luis Gómez", "Alex Kim"],
            "role": ["investigadora del CSIC", None, "catedrático de la Universidad de Sevilla", None],
            "voice": ["expert", "expert", "expert", "unknown"],
        }
    )
    g = sc.speaker_gender(q, names={"Alex": "male"})
    assert g["gender"].tolist() == ["female", "female", "male", "male"]
    assert g["gender_cue"].tolist() == ["role", "same speaker", "role", "name"]
    bal = sc.gender_balance(g, by=None).iloc[0]
    assert bal["sources"] == 3 and bal["women"] == 1 and bal["share_women"] == round(1 / 3, 3)
    x = pd.DataFrame(
        {
            "unit_id": ["a"],
            "text": [
                "Investigadores de la Universidad de Granada, del Instituto de Astrofísica de Canarias (IAC) y de la "
                "Universidad de Harvard, con el CSIC y el Hospital Clínic de Barcelona, lo publican."
            ],
        }
    )
    inst = sc.named_institutions(x).set_index("institution")
    assert inst.loc["Universidad de Granada", "region"] == "Andalucía"
    assert inst.loc["Instituto de Astrofísica de Canarias (IAC)", "region"] == "Canarias"
    assert not inst.loc["Universidad de Harvard", "spanish"]
    assert inst.loc["CSIC", "spanish"] and inst.loc["CSIC", "kind"] == "csic"
    assert inst.loc["Hospital Clínic de Barcelona", "region"] == "Cataluña"
    o = sc.research_origin(pd.DataFrame({"countries": ["ES; US", "US", "ES", None]}))
    assert (
        o["domestic"].tolist()[:3] == [True, False, True]
        and o["international"].tolist()[0]
        and o["domestic"].isna().iloc[3]
    )


PAGE = """<html><head><meta property="og:image" content="https://cdn.example/lead.jpg">
<script type="application/ld+json">{"@type":"NewsArticle","image":{"url":"https://cdn.example/lead.jpg"}}</script></head>
<body><figure><img src="/img/fig1.jpg" alt="Células al microscopio"><figcaption>Imagen: Universidad de Granada</figcaption></figure>
<figure><img data-src="https://cdn.example/stock.jpg" alt="Pastillas"><figcaption>Foto: Getty Images</figcaption></figure>
<figure><img src="https://cdn.example/logo.svg"></figure></body></html>"""


def test_article_images_with_captions_credits_and_sources():
    arts = pd.DataFrame({"unit_id": ["a"], "url": ["https://news.example/story"]})
    im = sc.article_images(arts, fetch=lambda u: PAGE)
    assert im["image_url"].tolist() == [
        "https://cdn.example/lead.jpg",
        "https://news.example/img/fig1.jpg",
        "https://cdn.example/stock.jpg",
    ]
    assert im["role"].tolist() == ["lead", "figure", "figure"]
    assert im.loc[1, "credit"] == "Universidad de Granada" and im.loc[1, "source_kind"] == "research"
    assert im.loc[2, "source_kind"] == "stock_or_agency" and im.loc[2, "alt"] == "Pastillas"
    assert [v.name for v in sc.codebooks.news_images().variables] == ["image_kind"]


def test_translated_reuse_finds_paraphrase_across_languages():
    meaning = {
        "The vaccine halved hospital admissions in older adults.": [1, 0, 0],
        "La vacuna redujo a la mitad los ingresos hospitalarios en mayores.": [0.98, 0.1, 0],
        "The trial was funded by the national agency.": [0, 1, 0],
        "Otros expertos piden prudencia con estos datos.": [0, 0, 1],
    }

    def encoder(texts):
        return np.array([meaning.get(t.strip(), [0.3, 0.3, 0.3]) for t in texts], dtype=float)

    rel = pd.DataFrame(
        {
            "unit_id": ["r"],
            "text": [
                "The vaccine halved hospital admissions in older adults. The trial was funded by the national agency."
            ],
        }
    )
    pcs = pd.DataFrame(
        {
            "unit_id": ["p"],
            "text": [
                "La vacuna redujo a la mitad los ingresos hospitalarios en mayores. Otros expertos piden prudencia con estos datos."
            ],
        }
    )
    out = sc.translated_reuse(pd.DataFrame({"release_id": ["r"], "unit_id": ["p"]}), rel, pcs, encoder).iloc[
        0
    ]
    assert out["piece_sentences"] == 2 and out["reused_sentences"] == 1 and out["reused_share"] == 0.5
    assert out["example"].startswith("La vacuna")


def test_feed_origin_and_new_feeds():
    x = pd.DataFrame({"unit_id": ["1", "2"], "author_handle": ["folha_ciencia", "someone"]})
    o = sc.feed_origin(x)
    assert o["country"].tolist() == ["BR", None] and o.loc[0, "feed_lang"] == "pt"
    assert {"AR", "CL", "MX", "BR", "AT", "FR", "IT"} <= {f["country"] for f in sc.FEEDS.values()}


def _corpus(tmp_path):
    rows = pd.DataFrame(
        {
            "unit_id": [f"news:{i}" for i in range(6)],
            "platform": "news",
            "kind": "article",
            "url": [f"https://d.example/{i}" for i in range(6)],
            "author_handle": ["sinc", "sinc", "ara", "ara", "folha_ciencia", "sinc"],
            "created_at": ["2026-11-02T10:00:00Z"] * 3 + ["2026-12-02T10:00:00Z"] * 3,
            "title": [
                "El café previene la demencia",
                "Un estudio vincula el sueño con la memoria",
                "Nou fàrmac",
                "Política",
                "Estudo em ratos",
                "Vacuna",
            ],
            "text": [
                "El estudio observacional, publicado en la revista Neurology, con 1.200 personas. «Es un buen trabajo», "
                "explica Ana Pérez, investigadora del CSIC que no ha participado en el estudio.",
                "Los datos son abiertos. Investigadores de la Universidad de Granada lo publican.",
                "L'estudi, que encara no s'ha revisat per experts, caldrà replicar-lo.",
                "El Govern aprova els pressupostos.",
                "O estudo, em ratos, demonstra que o fármaco reduz o tumor.",
                "La vacuna reduce un 50% el riesgo de hospitalización, según un ensayo aleatorizado.",
            ],
        }
    )
    rows.to_json(tmp_path / "news-1.jsonl.gz", orient="records", lines=True, force_ascii=False)
    return rows


def test_observatory_and_open_dataset(tmp_path):
    rows = _corpus(tmp_path)
    r = sc.observatory(tmp_path)
    codes = r["codes"].set_index("unit_id")
    assert len(codes) == 6 and "text" not in codes and codes.loc["news:0", "claim_level"] == "causal"
    assert codes.loc["news:0", "independent"] and codes.loc["news:0", "women_sources"] == 1
    assert codes.loc["news:1", "regions"] == "Andalucía" and codes.loc["news:4", "country"] == "BR"
    assert r["by_month"]["month"].tolist() == ["2026-11", "2026-12"] and r["by_month"]["pieces"].sum() == 6
    assert set(r["by_country"]["country"]) == {"ES", "BR"}
    html = (tmp_path / "observatory" / "report.html").read_text("utf-8")
    assert "Indicators by month" in html and "<script" not in html
    assert (
        json.loads((tmp_path / "observatory" / "manifest.json").read_text("utf-8"))["tables"]["codes"][
            "units"
        ]
        == 6
    )
    out = sc.open_dataset(tmp_path, tmp_path / "dataset", codes=r["codes"])
    shared = pd.read_csv(out / "codes.csv")
    assert len(shared) == 6 and "text" not in shared and "title" not in shared
    assert set(pd.read_csv(out / "columns.csv")["column"]) == set(shared.columns)
    assert rows.loc[0, "text"] not in (out / "codes.csv").read_text("utf-8")


def test_validation_kit_and_rule_accuracy(tmp_path):
    rows = _corpus(tmp_path)
    kit = sc.validation_kit(rows, tmp_path / "kit", n=6, coders=["ana", "luis"])
    assert len(kit["sample"]) == 6 and set(kit["rules"]["variable"]) >= {"claim_level", "advice", "open_data"}
    rules = kit["rules"]
    for coder, sheet in kit["sheets"].items():
        s = pd.read_csv(sheet, dtype=str)
        assert {"unit_id", "claim_level", "open_data"} <= set(s.columns) and len(s) == 6
        for var in ("claim_level", "advice", "open_data"):
            mine = rules[rules["variable"] == var].set_index("unit_id")["value"]
            s[var] = s["unit_id"].map(mine)
        if coder == "luis":  # one disagreement
            s.loc[0, "advice"] = "yes" if s.loc[0, "advice"] == "no" else "no"
        s.to_csv(sheet, index=False)
    acc = sc.rule_accuracy(tmp_path / "kit")
    assert {"agreement", "accuracy"} <= set(acc) and (tmp_path / "kit" / "accuracy.json").exists()
    a = acc["accuracy"].set_index("variable")
    assert a.loc["claim_level", "accuracy"] == 1.0


def test_a_spent_openalex_budget_is_explained_and_never_silent(monkeypatch):
    refusal = http.Response("x", 429, b"", {}, "HTTP 429 (the source asks to wait 2 h 57 min)")
    monkeypatch.delenv("OPENALEX_API_KEY", raising=False)
    with http.use_transport({"https://api.openalex.org/": refusal}):
        with pytest.warns(UserWarning, match="citations of 60 works are missing.*OPENALEX_API_KEY"):
            t = sc.citation_trajectory([f"10.1/{i}" for i in range(60)])
        assert t.empty
        with pytest.raises(http.SourceError, match="shared by everyone on your network"):
            sc.papers(["10.1/a"])
        monkeypatch.setenv("OPENALEX_API_KEY", "secret-key")
        with pytest.raises(http.SourceError, match="budget of your key is spent") as e:
            sc.papers(["10.1/a"])
    assert "secret-key" not in str(e.value)


def test_long_waits_are_reported_at_once(monkeypatch):
    calls, waits = [], []

    def busy(url, headers, timeout):
        calls.append(url)
        return http.Response(url, 429, b"", {"Retry-After": "10617"})

    monkeypatch.setattr(http, "_requests_transport", busy)
    monkeypatch.setattr(http.time, "sleep", waits.append)
    r = http.get("https://quota.example.org/a", delay=0)
    assert len(calls) == 1 and not any(w > 1 for w in waits)
    assert "2 h 57 min" in r.error


@pytest.mark.parametrize(
    ("headline", "level"),
    [
        ("Coffee prevents dementia", "causal"),
        ("Coffee may prevent dementia", "hedged"),
        ("Chocolate reduces blood pressure", "causal"),
        ("Aspirin prevents heart attacks", "causal"),
        ("La aspirina previene el ictus", "causal"),
        ("Government prevents strike", "none"),
        ("Minister cuts taxes", "none"),
    ],
)
def test_health_headlines_count_in_both_languages(headline, level):
    t = sc.claim_strength(pd.DataFrame({"unit_id": ["a"], "title": [headline], "text": [headline]}))
    assert t["title_level"].iloc[0] == level
