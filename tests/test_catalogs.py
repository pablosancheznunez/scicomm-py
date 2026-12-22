import json

import pytest

import scicomm as sc
from scicomm._core.http import use_transport
from scicomm.catalogs import CATALOGS

URL = "https://raw.githubusercontent.com/pablosancheznunez/scicomm-py/main/src/scicomm/data/"


@pytest.fixture(autouse=True)
def _data_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("SCICOMM_DATA", str(tmp_path))
    monkeypatch.delenv("SCICOMM_MODEL", raising=False)
    yield tmp_path
    sc.reset_catalogs()  # the tables in memory go back to the shipped ones


def test_shipped_catalogs_feed_the_constants():
    info = sc.catalog_info()
    assert set(info["catalog"]) == set(CATALOGS)
    assert (info["source"] == "shipped").all()
    assert sc.FEEDS["sinc"]["url"] == "https://www.agenciasinc.es/feed/Noticias"
    assert sc.INSTITUTIONS["erc"]["funders"]
    assert len(sc.read_catalog("press_offices.json")) == len(sc.PRESS_OFFICES)


def test_update_and_reset_a_json_catalog():
    newer = dict(sc.FEEDS)
    newer["new_outlet"] = {**sc.FEEDS["sinc"], "name": "A new outlet", "url": "https://example.org/rss"}
    with use_transport({URL + "feeds.json": json.dumps(newer)}):
        out = sc.update_catalogs("feeds.json")
    assert out.loc[0, "status"] == "updated"
    assert "new_outlet" in sc.read_catalog("feeds.json").index
    assert "new_outlet" in sc.FEEDS  # in use at once, without restarting Python
    assert sc.catalog_info().set_index("catalog").loc["feeds.json", "source"] == "updated"
    sc.reset_catalogs("feeds.json")
    assert "new_outlet" not in sc.read_catalog("feeds.json").index
    assert "new_outlet" not in sc.FEEDS


def test_update_refuses_entries_with_other_fields():
    with use_transport({URL + "institutions.json": json.dumps({"x": {"name": "X"}})}):
        out = sc.update_catalogs("institutions.json")
    assert out.loc[0, "status"].startswith("not updated: its fields differ")


def test_the_default_model_is_a_table():
    shipped = sc.default_model()
    assert sc.suggested_models()["anthropic"] == shipped
    table = "provider,model\nanthropic,claude-next\nollama,next\nopenai,next\n"
    with use_transport({URL + "models.csv": table}):
        assert sc.update_catalogs("models.csv").loc[0, "status"] == "updated"
    assert sc.default_model() == "claude-next"
    sc.reset_catalogs()
    assert sc.default_model() == shipped
