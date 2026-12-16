import json

import numpy as np
import pandas as pd
import pytest
from PIL import Image

import scicomm._core as cc

BOOK = {
    "frame": {
        "question": "Main frame",
        "categories": {"progress": "Advance.", "risk": "Danger.", "other": "Neither."},
    }
}

POSTS = pd.DataFrame(
    {
        "unit_id": ["a", "b", "c", "d"],
        "title": ["T1", "", "T3", "T4"],
        "text": ["New vaccine works", "Risky gene editing", "Lab opens", "Cure found"],
    }
)


def test_code_texts_runs_and_provenance():
    calls = []

    def ask(prompt, schema, image):
        calls.append((prompt, image))
        return {"frame": "risk" if "Risky" in prompt else "progress", "rationale": "x", "_model": "m-1"}

    out = cc.code_texts(POSTS, cc.codebook(BOOK), ask=ask, coder="fake", runs=2)
    assert len(calls) == 8 and all(img is None for _, img in calls)
    assert "Text:\nNew vaccine works" in calls[0][0] and "title: T1" in calls[0][0]
    assert "title:" not in calls[1][0]
    assert set(out["run"]) == {1, 2}
    assert out["prompt_id"].str.len().eq(12).all()
    assert set(out["model_reported"]) == {"m-1"}
    st = cc.stability(out).iloc[0]
    assert (st["runs"], st["units"], st["unanimous"]) == (2, 4, 1.0)


def test_code_texts_needs_text_column():
    with pytest.raises(ValueError):
        cc.code_texts(pd.DataFrame({"unit_id": [1]}), cc.codebook(BOOK), ask=lambda *a: {})


def test_evaluate_models_against_people():
    truth = ["progress", "risk", "progress", "other"]
    good = truth
    bad = ["risk", "risk", "other", "other"]
    rows = []
    for i, (t, g, b) in enumerate(zip(truth, good, bad, strict=True)):
        rows += [
            {"unit_id": i, "coder": "ana", "variable": "frame", "value": t},
            {"unit_id": i, "coder": "luis", "variable": "frame", "value": t},
            {"unit_id": i, "coder": "good", "variable": "frame", "value": g, "run": 1},
            {"unit_id": i, "coder": "bad", "variable": "frame", "value": b, "run": 1},
        ]
    ev = cc.evaluate(pd.DataFrame(rows), reference=["ana", "luis"]).set_index("coder")
    assert ev.loc["good", "accuracy"] == 1.0 and ev.loc["good", "alpha_with_humans"] == 1.0
    assert ev.loc["bad", "accuracy"] == 0.5
    assert ev.loc["bad", "alpha_with_humans"] < ev.loc["good", "alpha_with_humans"]
    assert ev.loc["good", "failed"] == 0.0


def test_parse_answer_tolerates_fences():
    assert cc.parse_answer('```json\n{"a": 1}\n```') == {"a": 1}
    assert cc.parse_answer('Here it is: {"a": "x"} thanks') == {"a": "x"}


class _Resp:
    def __init__(self, data):
        self._data = data

    def raise_for_status(self):
        pass

    def json(self):
        return self._data


def test_openai_asker_builds_request(monkeypatch, tmp_path):
    sent = {}

    def post(url, json, headers, timeout):
        sent.update(url=url, body=json, headers=headers)
        return _Resp(
            {"model": "llama", "choices": [{"message": {"content": '{"frame": "risk", "rationale": "r"}'}}]}
        )

    import requests

    monkeypatch.setattr(requests, "post", post)
    p = tmp_path / "i.png"
    Image.new("RGB", (20, 20), (200, 0, 0)).save(p)
    ask = cc.openai_asker("llama3.1", base_url=cc.OLLAMA, api_key="", seed=7)
    out = cc.code_images([str(p)], cc.codebook(BOOK), ask=ask, coder="llama")
    assert sent["url"] == "http://localhost:11434/v1/chat/completions"
    assert "Authorization" not in sent["headers"]
    body = sent["body"]
    assert body["temperature"] == 0.0 and body["seed"] == 7
    assert body["response_format"]["json_schema"]["schema"]["properties"]["frame"]["enum"] == [
        "progress",
        "risk",
        "other",
    ]
    assert body["messages"][0]["content"][1]["image_url"]["url"].startswith("data:image/jpeg;base64,")
    assert out["value"].tolist() == ["risk"] and out["model_reported"].tolist() == ["llama"]


def test_openai_asker_refusal(monkeypatch):
    import requests

    monkeypatch.setattr(
        requests,
        "post",
        lambda url, json, headers, timeout: _Resp({"choices": [{"message": {"refusal": "no"}}]}),
    )
    out = cc.code_texts(POSTS.head(1), cc.codebook(BOOK), ask=cc.openai_asker("m", api_key="k"))
    assert out["status"].tolist() == ["refused"] and out["value"].isna().all()


def test_readability_english_and_spanish():
    easy = "The cat sat. The dog ran."
    hard = (
        "Notwithstanding considerable methodological heterogeneity, "
        "investigators systematically characterised immunological determinants."
    )
    r = cc.readability([easy, hard])
    assert r.loc[0, "readability"] > r.loc[1, "readability"]
    es = cc.readability(
        pd.DataFrame({"unit_id": ["x"], "text": ["El gato come. El perro corre."]}), lang="es"
    )
    assert es.loc[0, "words"] == 6 and es.loc[0, "sentences"] == 2 and es.loc[0, "readability"] > 80


def test_near_duplicates():
    vocab = [
        "alpha",
        "beta",
        "gamma",
        "delta",
        "epsilon",
        "zeta",
        "eta",
        "theta",
        "iota",
        "kappa",
        "lambda",
        "mu",
        "nu",
        "xi",
        "omicron",
        "pi",
        "rho",
        "sigma",
        "tau",
        "upsilon",
    ]
    base = " ".join(vocab * 2)
    changed = base.replace("kappa", "other", 1)
    rng = np.random.default_rng(3)
    other = " ".join(rng.permutation(vocab * 2))
    table = pd.DataFrame({"unit_id": ["a", "b", "c"], "text": [base, changed, other]})
    out = cc.near_duplicates(table, threshold=0.5)
    assert out[["unit_id_a", "unit_id_b"]].values.tolist() == [["a", "b"]]
    assert 0.5 <= out.loc[0, "jaccard"] < 1


def test_post_json_with_transport():
    with cc.http.use_transport({"https://x.org/session": {"accessJwt": "t"}}):
        assert cc.http.post_json("https://x.org/session", {"a": 1}) == {"accessJwt": "t"}
    with cc.http.use_transport({}), pytest.raises(cc.http.SourceError):
        cc.http.post_json("https://x.org/none", {})


def test_images_table_and_duplicates(tmp_path):
    rng = np.random.default_rng(1)
    a = (rng.random((60, 80, 3)) * 255).astype(np.uint8)
    Image.fromarray(a).save(tmp_path / "a.png")
    Image.fromarray(a[:, ::-1]).save(tmp_path / "b.png")  # mirrored copy
    Image.fromarray((rng.random((60, 80, 3)) * 255).astype(np.uint8)).save(tmp_path / "c.png")
    table = pd.DataFrame({"unit_id": ["a", "b", "c"], "file": [str(tmp_path / f"{k}.png") for k in "abc"]})
    d = cc.duplicates(table, verify=True)
    assert d[["unit_id_a", "unit_id_b", "transform"]].values.tolist() == [["a", "b", "mirror"]]
    f = cc.features(table)
    assert list(f["unit_id"]) == ["a", "b", "c"] and "colourfulness" in f
    with pytest.warns(cc.ImageAccessWarning):
        assert cc.image_inputs(table.assign(reuse="restricted")) == []
    assert len(cc.image_inputs(table.assign(reuse="restricted"), legal_basis="TDM")) == 3
    json.dumps(cc.vis(table).iloc[0].to_dict(), default=str)
