import io
import zipfile

import pandas as pd
import pytest

import scicomm as sc
from scicomm.studio.methods import METHODS, REFERENCES, methods_text
from scicomm.studio.recipes import RECIPES, results_pack, run_recipe


def test_every_method_cites_known_references() -> None:
    for name, (es, en, refs) in METHODS.items():
        assert hasattr(sc, name), name
        assert es and en and set(refs) <= set(REFERENCES), name


def test_methods_text() -> None:
    code = ["posts = sc.example_posts()", "strength = sc.claim_strength(posts)", "x = sc.reliability(codes)"]
    en = methods_text(code, n=360, lang="en")
    assert en.startswith("## Methods") and "360 posts" in en
    assert "Sumner, P." in en and "Krippendorff, K." in en and sc.__version__ in en
    assert methods_text(code, lang="es").startswith("## Métodos")


@pytest.mark.parametrize("recipe", list(RECIPES.values()), ids=list(RECIPES))
def test_recipes_answer_on_the_example(recipe) -> None:
    posts = sc.example_posts()
    results, skipped = run_recipe(recipe, posts)
    assert not skipped and set(results) == {s.name for s in recipe.steps}
    code = ["posts = sc.example_posts()"] + [s.code for s in recipe.steps]
    pytest.importorskip("openpyxl")
    pack = zipfile.ZipFile(io.BytesIO(results_pack(recipe, posts, results, code, lang="es", paper=False)))
    assert set(pack.namelist()) == {"report.html", "tables.xlsx", "analysis.py", "methods.md", "README.txt"}
    assert recipe.title[0] in pack.read("report.html").decode()
    space: dict = {}
    exec(pack.read("analysis.py").decode(), space)  # the code repeats the analysis
    for name, value in results.items():
        if isinstance(value, pd.DataFrame):
            pd.testing.assert_frame_equal(space[name], value)


def test_recipe_skips_what_the_data_lack() -> None:
    posts = sc.example_posts().drop(columns=["author_handle"])
    _results, skipped = run_recipe(RECIPES["reach"], posts)
    assert [s.name for s in skipped] == ["profile"]


def test_links_to_ids() -> None:
    for link in ("https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=3", "https://youtu.be/dQw4w9WgXcQ",
                 "https://www.youtube.com/shorts/dQw4w9WgXcQ", "dQw4w9WgXcQ"):  # fmt: skip
        assert sc.youtube_id(link) == "dQw4w9WgXcQ"
    did = "https://bsky.app/profile/did:plc:abc/post/3kx"
    assert sc.bluesky_uri(did) == "at://did:plc:abc/app.bsky.feed.post/3kx"
    assert sc.bluesky_uri("at://did:plc:abc/app.bsky.feed.post/3kx").endswith("/3kx")


def test_model_codes_compare_with_people() -> None:
    from scicomm import codebooks

    book = codebooks.sentiment()
    sample = sc.example_posts().sample(n=8, random_state=1)

    def ask(prompt, schema, image):
        return {v.name: v.categories[0] for v in book.variables} | {"rationale": "-"}

    codes = sc.code_texts(sample, book, ask=ask, coder="model:fake")
    people = pd.concat([codes.assign(coder="ana"), codes.assign(coder="luis")])
    result = sc.evaluate(pd.concat([people, codes]), ["ana", "luis"], candidates=["model:fake"])
    assert set(result["variable"]) == {v.name for v in book.variables}
