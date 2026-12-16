"""Research links, fidelity, Mastodon, fact-checks, video and model assistants.

Responses of OpenAlex, Crossref, Mastodon and Bluesky are real, recorded by
``tests/fixtures/record.py``; models are replaced by functions.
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


def _posts() -> pd.DataFrame:
    return pd.read_csv(FIX / "research_posts.csv")


# Research -------------------------------------------------------------------------------


def test_cited_research_from_recorded_openalex_and_crossref():
    with _replay("research"):
        c = sc.cited_research(_posts())
    assert len(c) == 5  # the AlphaFold DOI is cited twice, by t:2 and t:3
    wakefield = c[c["doi"] == "10.1016/s0140-6736(97)11096-0"].iloc[0]
    assert wakefield["journal"] == "The Lancet"
    assert wakefield["retracted"] and wakefield["retraction_date"].startswith("2010")
    assert wakefield["after_retraction"]  # posted in 2011
    assert wakefield["lag_days"] > 4000
    pmid = c[c["id_type"] == "pmid"].iloc[0]
    assert pmid["doi"] == "10.1056/nejmoa2001017"
    arxiv = c[c["id_type"] == "arxiv"].iloc[0]
    assert arxiv["doi"] == "10.48550/arxiv.1706.03762" and arxiv["year"] == 2017
    assert c["abstract"].notna().any()
    d = sc.diffusion(c)
    top = d.iloc[0]
    assert top["doi"] == "10.1038/s41586-021-03819-2" and top["posts"] == 2 and top["span_days"] == 2.0
    assert int(d["posts_after_retraction"].sum()) == 1


def test_papers_without_ids_and_unknown_ids():
    assert sc.papers([]).empty
    with http.use_transport({"https://api.openalex.org/works?": {"results": []}}):
        c = sc.cited_research(pd.DataFrame({"unit_id": ["p:1"], "text": ["doi:10.9999/none"]}), updates=False)
    assert len(c) == 1 and pd.isna(c.loc[0, "openalex_id"]) and not c.loc[0, "retracted"]
    assert sc.diffusion(c).empty


# Fidelity -------------------------------------------------------------------------------


def _fidelity_answer(prompt, schema, image):
    assert "Abstract:" in prompt and "Judge the post only against the abstract" in prompt
    answer = {k: schema["properties"][k]["enum"][0] for k in schema["required"] if k != "rationale"}
    return {**answer, "rationale": "test"}


def test_code_fidelity_pairs_posts_with_abstracts():
    with _replay("research"):
        c = sc.cited_research(_posts())
    pairs = sc.fidelity_pairs(c)
    assert set(pairs["post_unit_id"]) <= set(c["unit_id"])
    assert pairs["text"].str.contains("Post:\n").all() and pairs["text"].str.contains("Abstract:\n").all()
    codes = sc.code_fidelity(c, ask=_fidelity_answer, coder="m")
    assert set(codes["variable"]) == set(sc.codebooks.fidelity().names)
    assert (codes["status"] == "ok").all() and codes["post_unit_id"].notna().all()
    es = sc.code_fidelity(
        pairs.head(1),
        ask=lambda p, s, i: {
            **_fidelity_answer(
                p.replace(
                    "Juzga la publicación solo frente al resumen", "Judge the post only against the abstract"
                ),
                s,
                i,
            )
        },
        language="es",
    )
    assert len(es) == len(sc.codebooks.fidelity().names)


def test_fidelity_codebook_examples_are_valid_and_shown():
    book = sc.codebooks.fidelity()
    assert len(book.examples) == 2 and "Worked examples:" in book.prompt()
    assert book["overall"].level == "ordinal"


# Coding core: examples, language, cache, estimate -----------------------------------------


def test_codebook_examples_round_trip_and_validation(tmp_path):
    spec = {"frame": {"question": "Frame?", "categories": ["risk", "progress"]}}
    book = sc.codebook(spec, examples=[{"text": "A cure!", "codes": {"frame": "progress"}, "why": "hope"}])
    loaded = sc.codebook(book.save(tmp_path / "b.json"))
    assert loaded.examples == book.examples
    with pytest.raises(ValueError, match="not a category"):
        sc.codebook(spec, examples=[{"text": "x", "codes": {"frame": "other"}}])


def test_spanish_instructions_cache_and_estimate(tmp_path):
    table = pd.DataFrame({"unit_id": ["a", "b"], "text": ["Un estudio muestra algo.", "Hola"]})
    book = sc.codebook({"claim": {"question": "Claim?", "categories": ["yes", "no"]}})
    calls = []

    def ask(prompt, schema, image):
        calls.append(prompt)
        return {"claim": "yes", "rationale": "r"}

    first = sc.code_texts(table, book, ask=ask, coder="m", language="es", cache=tmp_path / "answers")
    assert calls[0].startswith("Estás codificando un texto")
    again = sc.code_texts(table, book, ask=ask, coder="m", language="es", cache=tmp_path / "answers")
    assert len(calls) == 2  # the second time every answer came from the cache
    assert not first["cached"].any() and again["cached"].all()
    assert again["value"].tolist() == first["value"].tolist()
    own = sc.code_texts(table.head(1), book, ask=ask, instructions="Custom.")
    assert calls[-1].startswith("Custom.\n\n") and own.loc[0, "value"] == "yes"
    with pytest.raises(ValueError, match="language"):
        sc.code_texts(table, book, ask=ask, language="fr")
    e = sc.estimate(table, book, runs=3, price_input=3.0, price_output=15.0)
    assert e["units"] == 2 and e["calls"] == 6 and e["input_tokens"] > 0 and e["cost"] >= 0


# Mastodon and Bluesky, recorded ------------------------------------------------------------


def test_mastodon_account_from_recorded_responses():
    with _replay("mastodon"):
        t = sc.mastodon_account("ec_euclid", max_results=3)
    assert len(t) == 3 and set(t["platform"]) == {"mastodon"}
    assert t["unit_id"].str.startswith("mastodon:").all()
    first = t.iloc[0]
    assert first["author_handle"] == "ec_euclid@mastodon.social" and first["author_followers"] > 0
    assert "<p>" not in first["text"] and "https://euclid-ec.net/prettypictures/" in first["text"]
    assert first["links"].startswith("https://euclid-ec.net/") and "science" in first["hashtags"]
    assert set(sc.COLUMNS) <= set(t.columns)


def test_mastodon_html_and_hashtag_paging():
    status = {
        "id": "2",
        "created_at": "2026-01-02T00:00:00Z",
        "content": '<p>Read <a href="https://doi.org/10.1234/x" class="">'
        '<span class="invisible">https://</span>doi.org/10.1234/x</a></p><p>by <a href="https://m/@a" '
        'class="u-url mention">@a</a> <a href="https://m/tags/sci" class="mention hashtag">#sci</a></p>',
        "account": {"acct": "bob", "display_name": "Bob"},
        "tags": [{"name": "sci"}],
        "reblogs_count": 1,
    }
    old = {**status, "id": "1", "created_at": "2020-01-01T00:00:00Z"}
    with http.use_transport({"https://fediscience.org/api/v1/timelines/tag/sci?": [status, old]}):
        t = sc.mastodon_hashtag("#sci", instance="https://fediscience.org/", since="2025-01-01")
    assert len(t) == 1  # the old post stops the paging
    row = t.iloc[0]
    assert row["text"] == "Read https://doi.org/10.1234/x\n\nby @a #sci"
    assert row["links"] == "https://doi.org/10.1234/x" and row["author_handle"] == "bob@fediscience.org"
    assert sc.science_links(t).loc[0, "dois"] == "10.1234/x"
    with pytest.raises(ValueError, match="token"):
        sc.mastodon_search("vaccine", token=None)


def test_mastodon_search_with_token(monkeypatch):
    monkeypatch.setenv("MASTODON_TOKEN", "T")
    seen = {}

    def fetch(url, headers, timeout):
        seen["auth"] = headers.get("Authorization")
        body = {"statuses": [{"id": "9", "content": "<p>mRNA</p>", "account": {"acct": "x@y.org"}}]}
        return http.Response(url, 200, json.dumps(body).encode(), {})

    with http.use_transport(fetch):
        t = sc.mastodon_search("mRNA")
    assert (
        seen["auth"] == "Bearer T" and t.loc[0, "text"] == "mRNA" and t.loc[0, "author_handle"] == "x@y.org"
    )


def test_bluesky_author_from_recorded_response():
    with _replay("bluesky"):
        t = sc.bluesky_author("newscientist.com", max_results=3)
    assert len(t) == 3 and (t["author_handle"] == "newscientist.com").all()
    assert t["links"].str.contains("newscientist.com").all()
    assert sc.science_links(t)["link_kinds"].notna().all()


# Fact-checks ------------------------------------------------------------------------------


def test_fact_checks_and_match_claims(monkeypatch):
    body = {
        "claims": [
            {
                "text": "Vaccines cause autism",
                "claimant": "Someone",
                "claimDate": "2021-01-01T00:00:00Z",
                "claimReview": [
                    {
                        "publisher": {"name": "Maldita", "site": "maldita.es"},
                        "url": "https://maldita.es/x",
                        "title": "No, las vacunas no causan autismo",
                        "textualRating": "Falso",
                        "languageCode": "es",
                    }
                ],
            }
        ]
    }
    with pytest.raises(ValueError, match="API key"):
        sc.fact_checks("vacunas")
    monkeypatch.setenv("FACTCHECK_API_KEY", "K")
    with http.use_transport({"https://factchecktools.googleapis.com/v1alpha1/claims:search?query=": body}):
        f = sc.fact_checks("vacunas autismo", language="es")
        claims = pd.DataFrame(
            {
                "unit_id": ["p:1", "p:2"],
                "sentence": ["Un estudio prueba que las vacunas causan autismo #ciencia", "Sí"],
            }
        )
        m = sc.match_claims(claims, language="es")
    assert f.loc[0, "rating"] == "Falso" and f.loc[0, "publisher_site"] == "maldita.es"
    assert m["unit_id"].tolist() == ["p:1"] and m.loc[0, "review_url"] == "https://maldita.es/x"


# Video -------------------------------------------------------------------------------------


def _jpegs(folder: Path, n: int) -> list[Path]:
    from PIL import Image

    files = []
    for i in range(n):
        f = folder / f"f{i}.jpg"
        Image.fromarray(np.full((90, 160, 3), 20 * i, dtype=np.uint8)).save(f)
        files.append(f)
    return files


def test_contact_sheet(tmp_path):
    from PIL import Image

    files = _jpegs(tmp_path, 5)
    table = pd.DataFrame({"file": [str(f) for f in files], "time_s": [0, 2, 4, 6, 8]})
    data = sc.contact_sheet(table, tmp_path / "sheet.jpg", columns=3, width=600)
    with Image.open(tmp_path / "sheet.jpg") as im:
        assert im.size == (600, 2 * round(90 * 200 / 160))
    assert data[:2] == b"\xff\xd8"
    with pytest.raises(ValueError):
        sc.contact_sheet([])


def test_code_video_sends_sheet_and_transcript(tmp_path, monkeypatch):
    from scicomm import media

    files = _jpegs(tmp_path, 4)

    def fake_frames(video, folder, *, every, max_frames, scene_threshold):
        Path(folder).mkdir(parents=True, exist_ok=True)
        return pd.DataFrame(
            {
                "unit_id": [f"v@{i}" for i in range(4)],
                "video": str(video),
                "time_s": [0.0, 5.0, 10.0, 15.0],
                "file": [str(f) for f in files],
            }
        )

    def fake_transcribe(video, *, model, language):
        return pd.DataFrame({"text": ["Hoy hablamos", "de vacunas."]})

    monkeypatch.setattr(media, "frames", fake_frames)
    monkeypatch.setattr(media, "transcribe", fake_transcribe)
    monkeypatch.setattr(media, "_duration", lambda src: 20.0)
    seen = {}

    def ask(prompt, schema, image):
        seen["prompt"], seen["image"] = prompt, image
        return {"scientist": "yes", "rationale": "r"}

    book = sc.codebook({"scientist": {"question": "Scientist shown?", "categories": ["yes", "no"]}})
    videos = pd.DataFrame({"unit_id": ["youtube:abc"], "file": ["clip.mp4"], "title": ["Vacunas"]})
    codes = sc.code_video(videos, book, folder=tmp_path / "out", n_frames=4, ask=ask, coder="vlm")
    assert codes.loc[0, "value"] == "yes" and codes.loc[0, "unit_id"] == "youtube:abc"
    assert "4 frames" in seen["prompt"] and "Transcript:\nHoy hablamos de vacunas." in seen["prompt"]
    assert "title: Vacunas" in seen["prompt"] and seen["image"][:2] == b"\xff\xd8"
    assert (tmp_path / "out" / "youtube_abc" / "contact_sheet.jpg").exists()
    assert (tmp_path / "out" / "youtube_abc" / "transcript.csv").exists()


# Assistants -------------------------------------------------------------------------------


def test_suggest_codebook_drafts_a_valid_codebook():
    posts = pd.DataFrame({"unit_id": list("abc"), "text": ["Vacunas seguras", "El estudio dice", None]})
    seen = {}

    def ask(prompt, schema, image):
        seen["prompt"] = prompt
        return {
            "variables": [
                {
                    "name": "Stance on vaccines",
                    "question": "¿Postura?",
                    "categories": [
                        {"name": "Favourable", "definition": "A favor."},
                        {"name": "against", "definition": "En contra."},
                        {"name": "neutral", "definition": "Ni una ni otra."},
                    ],
                },
                {"name": "useless", "question": "?", "categories": [{"name": "only", "definition": "x"}]},
            ],
            "rationale": "r",
        }

    book = sc.suggest_codebook(posts, "¿Cómo se habla de vacunas?", ask=ask, language="es")
    assert book.version == "draft" and book.names == ["stance_on_vaccines"]
    assert book["stance_on_vaccines"].categories == ["favourable", "against", "neutral"]
    assert "Spanish" in seen["prompt"] and "[2]" in seen["prompt"] and "[3]" not in seen["prompt"]
    with pytest.raises(RuntimeError):
        sc.suggest_codebook(posts, "q", ask=lambda p, s, i: {"_status": "refused"})


def test_review_queue_ranks_likely_errors():
    rows = []
    for u in range(20):
        rows.append(
            {"unit_id": f"u{u}", "coder": "m1", "variable": "v", "value": "a", "run": 1, "status": "ok"}
        )
        rows.append(
            {"unit_id": f"u{u}", "coder": "m1", "variable": "v", "value": "a", "run": 2, "status": "ok"}
        )
        rows.append(
            {"unit_id": f"u{u}", "coder": "m2", "variable": "v", "value": "a", "run": 1, "status": "ok"}
        )
    codes = pd.DataFrame(rows)
    codes.loc[(codes.unit_id == "u1") & (codes.run == 2), "value"] = "b"  # m1 unstable on u1
    codes.loc[(codes.unit_id == "u2") & (codes.coder == "m2"), "value"] = "b"  # models disagree on u2
    codes.loc[(codes.unit_id == "u3") & (codes.coder == "m2"), ["value", "status"]] = [None, "error: x"]
    people = pd.DataFrame([{"unit_id": "u2", "coder": "ana", "variable": "v", "value": "a"}])
    q = sc.review_queue(codes)
    assert q["unit_id"].tolist()[:3] == ["u3", "u1", "u2"] or set(q["unit_id"][:3]) == {"u1", "u2", "u3"}
    assert "unstable" in q.set_index("unit_id").loc["u1", "reasons"]
    assert "models_disagree" in q.set_index("unit_id").loc["u2", "reasons"]
    assert "failed" in q.set_index("unit_id").loc["u3", "reasons"]
    q2 = sc.review_queue(pd.concat([codes, people]), people=["ana"], limit=5)
    assert "u2" not in set(q2["unit_id"]) and len(q2) <= 5


def test_expand_links_and_dois_from_publisher_addresses():
    from scicomm import links

    links._RESOLVED.clear()
    posts = pd.DataFrame(
        {"unit_id": ["a", "b"], "links": ["https://go.nature.com/3abc https://example.org/x", None]}
    )
    calls = []

    def resolve(u):
        calls.append(u)
        return "https://www.nature.com/articles/s41586-021-03819-2"

    out = sc.expand_links(posts, resolve=resolve)
    assert calls == ["https://go.nature.com/3abc"]
    assert out.loc[0, "links"].split()[0].startswith("https://www.nature.com/articles/")
    assert out.loc[0, "links_short"].startswith("https://go.nature.com/")
    assert sc.science_links(out).loc[0, "dois"] == "10.1038/s41586-021-03819-2"
    sc.expand_links(posts, resolve=resolve)
    assert len(calls) == 1  # remembered
    assert sc.extract_dois("https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0001&x=1") == [
        "10.1371/journal.pone.0001"
    ]


def test_paper_updates_survives_a_failing_answer():
    def fetch(url, headers, timeout):
        if "10.1234%2Fbad" in url:
            return http.Response(url, None, b"", {}, "ConnectionError: reset")
        return http.Response(url, 200, b'{"message": {"items": []}}', {})

    with http.use_transport(fetch), pytest.warns(UserWarning, match="Crossref did not answer"):
        out = sc.paper_updates(["10.1234/bad", "10.1234/good"])
    assert out.empty
