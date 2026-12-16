from __future__ import annotations

import pytest
from contentcoding import http, images

from scicomm import sources


@pytest.fixture(autouse=True)
def _clean_state(tmp_path, monkeypatch):
    images.clear_cache()
    http.configure(cache=tmp_path / "cache", progress=False)
    sources._SESSION.clear()

    def no_network(url, headers, timeout):  # pragma: no cover
        raise AssertionError(f"Unexpected network access to {url}")

    monkeypatch.setattr(http, "_requests_transport", no_network)
    yield
