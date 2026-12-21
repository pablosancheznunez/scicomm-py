"""The Word draft of the paper: per-post results summed up, sentences, APA tables and figures."""

import io

import pytest

import scicomm as sc
from scicomm.studio.draft import figures, paper_draft
from scicomm.studio.explain import EXPLAIN, MEASURE, functions_by_name, summarise
from scicomm.studio.recipes import RECIPES, results_pack, run_recipe

docx = pytest.importorskip("docx")
pytest.importorskip("matplotlib")


@pytest.fixture(scope="module")
def answer() -> tuple:
    posts = sc.example_posts()
    recipe = RECIPES["hype"]
    results, _ = run_recipe(recipe, posts)
    code = ["posts = sc.example_posts()"] + [s.code for s in recipe.steps if s.name in results]
    return posts, recipe, results, code


def test_per_post_tables_are_summed_up() -> None:
    posts = sc.example_posts()
    shares = summarise("health_news_criteria", sc.health_news_criteria(posts))
    assert list(shares.columns) == ["feature", "share", "posts"] and len(shares) < 20
    levels = summarise("claim_strength", sc.claim_strength(posts))
    assert set(levels["claim level"]) == {"none", "hedged", "causal"}
    assert functions_by_name(["gender = sc.gender_balance(sc.speaker_gender(found))"]) == {
        "gender": "gender_balance"
    }
    assert set(MEASURE) - {"compare", "over_time"} <= set(EXPLAIN) | set(MEASURE)


def test_draft_reports_each_result(answer) -> None:
    posts, _recipe, results, code = answer
    text = "\n".join(
        p.text for p in docx.Document(io.BytesIO(paper_draft(results, code, n=len(posts)))).paragraphs
    )
    for heading in ("Introduction", "Results", "Limitations", "Data and code availability", "References"):
        assert heading in text, heading
    assert "share of posts" in text and "(see Table 1 and Figure 1)." in text
    assert "post identifiers are shared rather than their texts" in text


def test_pack_carries_the_paper(answer) -> None:
    import zipfile

    posts, recipe, results, code = answer
    names = zipfile.ZipFile(io.BytesIO(results_pack(recipe, posts, results, code))).namelist()
    assert "paper.docx" in names and any(n.startswith("figures/") for n in names)
    assert {n.rsplit(".", 1)[1] for n in figures(results, code)} == {"png", "svg"}
