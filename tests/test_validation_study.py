"""The validation study script runs from sample to evaluate on offline data."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pandas as pd

import scicomm as sc

SCRIPT = Path(__file__).parents[1] / "validation" / "study.py"


def _load():
    spec = importlib.util.spec_from_file_location("study", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_study_steps(tmp_path, monkeypatch):
    study = _load()
    monkeypatch.setattr(study, "WORK", tmp_path)
    texts = [
        f"A new study shows vaccine {i} reduces risk by 40%." if i % 2 else f"Lovely day {i} at the lab."
        for i in range(12)
    ]
    posts = pd.DataFrame(
        {
            "unit_id": [f"bluesky:{i}" for i in range(12)],
            "platform": "bluesky",
            "text": texts,
            "title": None,
            "url": None,
        }
    )
    posts.to_csv(tmp_path / "posts.csv", index=False)
    study.main(["sample", "--n", "12"])
    study.main(["--codebook", "checkworthy", "sheets", "--coders", "ana", "luis"])
    for coder in ("ana", "luis"):
        p = tmp_path / "sheets" / f"{coder}.csv"
        sh = pd.read_csv(p, dtype=str)
        research = sh["text"].str.contains("study")
        sh["claim"] = research.map({True: "factual_research", False: "no_claim"})
        sh["checkworthy"] = research.map({True: "yes", False: "no"})
        sh.to_csv(p, index=False)
    (tmp_path / "models").mkdir()
    s = pd.read_csv(tmp_path / "sample.csv")

    def ask(prompt, schema, image):
        yes = "study shows" in prompt
        return {
            "claim": "factual_research" if yes else "no_claim",
            "checkworthy": "yes" if yes else "no",
            "source_given": "no",
            "overstatement": "no",
            "rationale": "test",
        }

    sc.code_texts(s, sc.codebooks.checkworthy(), ask=ask, coder="m", runs=2).to_csv(
        tmp_path / "models" / "m.csv", index=False
    )
    study.main(["--codebook", "checkworthy", "evaluate"])
    ev = pd.read_csv(tmp_path / "results" / "models_vs_people.csv")
    assert set(ev["coder"]) == {"m", "rules:claims"}
    m = ev[(ev["coder"] == "m") & (ev["variable"] == "checkworthy")].iloc[0]
    assert m["accuracy"] == 1.0
    assert (tmp_path / "results" / "summary.md").read_text("utf-8").startswith("# Validation")
    assert (tmp_path / "log.jsonl").exists()
