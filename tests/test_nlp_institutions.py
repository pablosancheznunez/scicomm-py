"""Language processing and institutions (SINC, ERC, MSCA...).

OpenAlex and Bluesky responses are real, recorded by tests/fixtures/record.py;
models and embedding servers are replaced by functions.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import scicomm as sc
from scicomm._core import http

FIX = Path(__file__).parent / "fixtures"


def _replay(name: str):
    return http.use_transport(json.loads((FIX / f"{name}.json").read_text("utf-8")))


POSTS = pd.DataFrame(
    {
        "unit_id": [f"p:{i}" for i in range(12)],
        "title": None,
        "text": [
            "New vaccine trial shows strong immune response in adults",
            "Vaccine booster protects older adults against severe disease",
            "mRNA vaccine immune response lasts longer than expected",
            "Vacuna de ARNm genera una respuesta inmune duradera",
            "Glaciers are melting faster as the climate warms",
            "Climate change accelerates glacier loss in the Alps",
            "Sea ice and glaciers shrink under record warming climate",
            "El cambio climático acelera el deshielo de los glaciares",
            "Black hole image reveals the shadow of a giant galaxy core",
            "Telescope captures black hole jets in a distant galaxy",
            "Astronomers find galaxy with a hungry black hole",
            "Un telescopio observa un agujero negro en otra galaxia",
        ],
    }
)


# Embeddings, search and topics -------------------------------------------------------------


def test_tfidf_embeddings_search_and_similar():
    emb = sc.embed_texts(POSTS)
    assert len(emb) == 12 and emb.model.startswith("tfidf:")
    assert np.allclose(np.linalg.norm(emb.vectors, axis=1), 1, atol=1e-5)
    hits = sc.semantic_search(POSTS, "black hole galaxy", k=3, embeddings=emb)
    assert set(hits["unit_id"]) <= {"p:8", "p:9", "p:10", "p:11"} and "text" in hits
    near = emb.similar("p:4", k=2)
    assert set(near["unit_id"]) <= {"p:5", "p:6", "p:7"}
    assert emb.to_frame().shape == (12, 2 + emb.vectors.shape[1])
    with pytest.raises(KeyError):
        emb.similar("nope")


def test_topics_find_the_three_subjects_and_label_them():
    seen = []

    def label(prompt, schema, image):
        seen.append(prompt)
        return {"label": "Tema", "description": "Descripción.", "rationale": "r"}

    english = POSTS[POSTS.index % 4 != 3]  # TF-IDF is lexical: one language per topic test
    assign, tops = sc.topics(english, k=(2, 3, 4), label=label, language="es")
    assert len(tops) == tops["topic"].nunique()
    assert tops.attrs["silhouette"] is not None and tops["size"].sum() == 9
    groups = (
        assign.assign(subject=assign["unit_id"].str[2:].astype(int) // 4)
        .groupby("subject")["topic"]
        .nunique()
    )
    assert len(tops) == 3 and (groups == 1).all()  # each subject is one topic
    assert all(t for t in tops["keywords"]) and (tops["label"] == "Tema").all()
    assert "Write in Spanish." in seen[0] and "Distinctive words:" in seen[0]
    with pytest.raises(ValueError):
        sc.topics(POSTS.head(2))


def test_custom_and_ollama_encoders(monkeypatch):
    import requests

    def post(url, json, headers, timeout):
        class R:
            def raise_for_status(self):
                pass

            def json(self):
                return {
                    "data": [{"index": i, "embedding": [len(t), 1.0]} for i, t in enumerate(json["input"])]
                }

        assert url == "http://localhost:11434/v1/embeddings" and json["model"] == "bge-m3"
        return R()

    monkeypatch.setattr(requests, "post", post)
    emb = sc.embed_texts(POSTS.head(3), encoder=sc.ollama_encoder("bge-m3"))
    assert emb.model == "bge-m3" and emb.vectors.shape == (3, 2)
    custom = sc.embed_texts(POSTS.head(2), encoder=lambda ts: np.ones((len(ts), 4)))
    assert custom.model == "custom"


# Claim support and extraction ----------------------------------------------------------------


def test_claim_support_flags_sentences_the_abstract_does_not_make():
    cited = pd.DataFrame(
        {
            "unit_id": ["p:1"],
            "doi": ["10.1234/x"],
            "text": [
                "Drinking coffee was linked to lower dementia risk in older adults. "
                "Everyone should drink five cups a day starting tomorrow morning! https://doi.org/10.1234/x"
            ],
            "abstract": [
                "In a cohort of older adults, coffee drinking was associated with a lower risk of dementia. "
                "Confounding cannot be excluded."
            ],
        }
    )
    out = sc.claim_support(cited, threshold=0.3)
    assert len(out) == 2 and out["work"].eq("10.1234/x").all()
    first, second = out.iloc[0], out.iloc[1]
    assert first["similarity"] > second["similarity"]
    assert not first["unsupported"] and second["unsupported"]
    assert sc.claim_support(cited.assign(abstract=None)).empty


def test_extract_structured_information():
    def ask(prompt, schema, image):
        assert set(schema["required"]) >= {"scientists", "funders", "rationale"}
        if "Ana Pérez" in prompt:
            return {
                "scientists": ["Ana Pérez"],
                "institutions": ["CSIC"],
                "funders": ["ERC"],
                "journals": [],
                "numbers": ["40% lower risk"],
                "health_advice": [],
                "rationale": "r",
                "_model": "m",
            }
        raise RuntimeError("boom")

    table = pd.DataFrame(
        {"unit_id": ["a", "b"], "text": ["Ana Pérez (CSIC), ERC grant, 40% lower risk", "x"]}
    )
    out = sc.extract(table, ask=ask)
    assert out.loc[0, "funders"] == "ERC" and out.loc[0, "scientists"] == "Ana Pérez"
    assert out.loc[0, "status"] == "ok" and out.loc[0, "model_reported"] == "m"
    assert out.loc[1, "status"].startswith("error: RuntimeError") and pd.isna(out.loc[1, "funders"])
    own = sc.extract(
        table.head(1), {"grant": "Grant names."}, ask=lambda p, s, i: {"grant": ["ERC"], "rationale": ""}
    )
    assert list(own.columns) == ["unit_id", "grant", "status", "model_reported"]
    with pytest.raises(ValueError):
        sc.extract(table, {"Bad Name": "x"}, ask=ask)


# Institutions and funding ------------------------------------------------------------------------


def test_institution_posts_from_recorded_sinc_feed():
    with _replay("sinc"):
        t = sc.institution_posts("sinc", max_results=3)
    assert len(t) == 3 and (t["institution"] == "sinc").all()
    assert (t["author_handle"] == "agenciasinc.es").all() and (
        t["institution_kind"] == "science news agency"
    ).all()
    with pytest.raises(KeyError, match="Unknown institutions"):
        sc.institution_posts("nope")


def test_institution_posts_warns_and_goes_on():
    with http.use_transport({}), pytest.warns(UserWarning, match="could not read"):
        t = sc.institution_posts(["erc"], extra={"mine": {"bluesky": []}})
    assert t.empty and "institution" in t


def test_funded_works_from_recorded_openalex():
    with _replay("funded"):
        w = sc.funded_works("erc", since="2025-01-01", until="2025-12-31", country="ES", max_results=3)
    assert len(w) == 3
    erc = set(sc.INSTITUTIONS["erc"]["funders"])
    assert w["funder_ids"].map(lambda v: bool(erc & set(str(v).split()))).all()
    assert w["cordis_urls"].dropna().str.startswith("https://cordis.europa.eu/project/id/").all()
    with pytest.raises(ValueError, match="no OpenAlex funder"):
        sc.funded_works("sinc")


def test_funded_by_marks_cited_research():
    with _replay("research"):
        c = sc.cited_research(pd.read_csv(FIX / "research_posts.csv"))
    marked = sc.funded_by(c, "erc")
    assert marked["funded_erc"].dtype == bool
    assert (
        marked.loc[marked["doi"] == "10.48550/arxiv.1706.03762", "funded_erc"].all()
        or marked["funded_erc"].any()
    )
    assert sc.funded_by(c, ["F0000"], column="x")["x"].sum() == 0


def test_institutional_and_stance_codebooks():
    inst = sc.codebooks.institutional()
    assert "funding_mentioned" in inst.names and "call" in inst["purpose"].categories
    st = sc.codebooks.stance("nuclear energy")
    assert "nuclear energy" in st["stance"].question and st.title == "Stance towards nuclear energy"
