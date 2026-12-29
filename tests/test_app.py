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


def test_code_in_the_browser() -> None:
    at = start()
    at.button[0].click().run()  # load the example
    at.sidebar.radio[0].set_value(at.sidebar.radio[0].options[3]).run()
    assert not at.exception, at.exception
    at.number_input[0].set_value(10).run()
    for coder in ("ana", "ben"):
        at.text_input(key="hand_coder").set_value(coder).run()
        for _ in range(10):
            for r in [r for r in at.radio if r.key and r.key.startswith("hand:")]:
                r.set_value(r.options[0])
            at.button(key="hand_next").click().run()
            assert not at.exception, at.exception
        assert any("whole sample" in s.value for s in at.success)
    assert any("Krippendorff" in c.value for c in at.caption)
    labels = [b.label for b in at.get("download_button")]
    assert "Download my codes (CSV)" in labels


def test_own_codebook_and_pseudonyms() -> None:
    at = start()
    at.button[0].click().run()
    at.sidebar.radio[0].set_value(at.sidebar.radio[0].options[3]).run()
    at.selectbox[0].set_value(at.selectbox[0].options[0]).run()
    assert not at.exception, at.exception
    assert "Download the codebook (CSV)" in [b.label for b in at.get("download_button")]
    at.sidebar.radio[0].set_value(at.sidebar.radio[0].options[4]).run()
    next(b for b in at.button if b.label == "HTML report").click().run()
    assert "Download the report" in [b.label for b in at.get("download_button")]
    at.checkbox(key="pseudo_on").check().run()
    assert not at.exception, at.exception
    assert "Download the report" not in [b.label for b in at.get("download_button")]
    assert "sc.pseudonymise(posts" in at.code[0].value


def test_reference_data_can_be_updated(monkeypatch, tmp_path) -> None:
    import pandas as pd

    import scicomm as pkg

    monkeypatch.setenv("SCICOMM_DATA", str(tmp_path))
    answers = iter([["updated"], ["not updated: timeout"], ["not updated: its columns differ"]])
    monkeypatch.setattr(pkg, "update_catalogs", lambda: pd.DataFrame({"status": next(answers)}))
    at = start()
    expected = [("success", "Tables updated"), ("warning", "still in use"), ("warning", "newer version")]
    for kind, text in expected:
        at.button(key="reference_update").click().run()
        assert not at.exception, at.exception
        assert any(text in m.value for m in getattr(at.sidebar, kind))


def test_a_source_that_fails_leaves_the_data(monkeypatch) -> None:
    import scicomm as sc

    def down(*args, **kwargs):
        raise RuntimeError("503")

    monkeypatch.setattr(sc, "mastodon_hashtag", down)
    at = start()
    at.button[0].click().run()  # load the example
    at.radio[0].set_value("Mastodon").run()
    at.text_input[0].set_value("science")
    next(b for b in at.main.button if b.label == "Gather").click().run()
    assert not at.exception, at.exception
    assert "503" in at.error[0].value
    assert any("still here" in i.value for i in at.info)
    assert "360" in at.sidebar.success[0].value
    at.sidebar.radio[0].set_value(at.sidebar.radio[0].options[2]).run()
    assert not at.exception and not at.error


def test_methods_name_the_updated_tables(monkeypatch) -> None:
    import pandas as pd

    import scicomm as pkg

    row = {"catalog": "x.csv", "source": "updated", "retrieved": "2026-12-22T09:00:00", "sha256": "ab" * 32}
    monkeypatch.setattr(pkg, "catalog_info", lambda: pd.DataFrame([row]))
    at = start()
    at.button[0].click().run()  # load the example
    at.sidebar.radio[0].set_value(at.sidebar.radio[0].options[-1]).run()
    assert not at.exception, at.exception
    assert any("x.csv (2026-12-22, SHA-256 abababababab)" in m.value for m in at.markdown)


@pytest.mark.parametrize("n", [0, 3])
def test_few_posts_or_none(n) -> None:
    import scicomm as sc

    at = AppTest.from_file(str(APP), default_timeout=300)
    at.session_state["posts"] = sc.example_posts().head(n)
    at.run()
    for step in (1, 2, 3, 4):
        at.sidebar.radio[0].set_value(at.sidebar.radio[0].options[step]).run()
        assert not at.exception, (step, at.exception)
