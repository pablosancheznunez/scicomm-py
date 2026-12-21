"""scicomm studio, driven as a person would (no network: the example corpus)."""

from pathlib import Path

import pytest

pytest.importorskip("streamlit")
pytest.importorskip("altair")
from streamlit.testing.v1 import AppTest

APP = Path(__file__).parents[1] / "src" / "scicomm" / "app.py"


def start() -> AppTest:
    at = AppTest.from_file(str(APP), default_timeout=240)
    at.run()
    return at


def test_opens_on_gather() -> None:
    at = start()
    assert not at.exception
    assert at.header[0].value == "Gather posts"


def test_example_through_every_step() -> None:
    at = start()
    at.button[0].click().run()  # load the example
    assert not at.exception, at.exception
    assert "360" in at.sidebar.success[0].value
    for step in (1, 2, 3, 4):
        at.sidebar.radio[0].set_value(at.sidebar.radio[0].options[step]).run()
        assert not at.exception, (step, at.exception)
    code = at.code[0].value
    assert "posts = sc.example_posts()" in code
    assert "sc.claim_strength(posts)" in code and "sc.quotes(posts)" in code
    labels = [b.label for b in at.get("download_button")]
    assert {"Excel", "CSV"} <= set(labels)
    # The recorded code runs on its own and gives the same tables.
    namespace: dict = {}
    exec(code, namespace)
    assert len(namespace["posts"]) == 360 and "claim_level" in namespace["strength"]


def test_spanish() -> None:
    at = start()
    at.sidebar.selectbox[0].set_value("Español").run()
    assert at.header[0].value == "Reunir publicaciones"


def test_mastodon_needs_a_hashtag() -> None:
    at = start()
    at.radio[0].set_value("Mastodon").run()
    at.button[0].click().run()
    assert at.error and "hashtag" in at.error[0].value


def test_ready_question_and_methods() -> None:
    at = start()
    at.button[0].click().run()
    at.sidebar.radio[0].set_value(at.sidebar.radio[0].options[2]).run()
    at.selectbox(key="recipe").set_value("Who speaks?").run()
    at.button[0].click().run()  # "Answer"
    assert not at.exception, at.exception
    assert any("Done" in s.value for s in at.success)
    assert "recipe_pack" in [b.key for b in at.get("download_button")]
    at.sidebar.radio[0].set_value(at.sidebar.radio[0].options[4]).run()
    assert not at.exception, at.exception
    assert "sc.gender_balance(sc.speaker_gender(found))" in at.code[0].value
    assert any("##### Methods" in m.value for m in at.markdown)


def test_paper_draft() -> None:
    at = start()
    at.button[0].click().run()
    at.sidebar.radio[0].set_value(at.sidebar.radio[0].options[2]).run()
    at.selectbox(key="recipe").set_value("Who speaks?").run()
    at.button[0].click().run()
    at.sidebar.radio[0].set_value(at.sidebar.radio[0].options[4]).run()
    next(b for b in at.button if b.label == "Write the draft").click().run()
    assert not at.exception, at.exception
    labels = [b.label for b in at.get("download_button")]
    assert "Draft (Word)" in labels and "Figures (PNG and SVG)" in labels
