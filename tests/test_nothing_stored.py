"""scicomm leaves nothing on the computer unless a folder is given."""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from scicomm._core import http


def _count(calls: list[str]) -> http.Transport:
    def answer(url: str, headers: object, timeout: float) -> http.Response:
        calls.append(url)
        return http.Response(url, 200, b"x" * 400)

    return answer


def test_answers_stay_in_memory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(http._settings, "cache", None)
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    monkeypatch.setattr(http, "_memory", type(http._memory)())
    monkeypatch.setattr(http, "_MEMORY_LIMIT", 1000)
    calls: list[str] = []
    with http.use_transport(_count(calls)):
        assert not http.get("https://a.org/1", cache=True).cached
        assert http.get("https://a.org/1", cache=True).cached
        http.get("https://a.org/2", cache=True)
        http.get("https://a.org/1", cache=True)
        http.get("https://a.org/3", cache=True)  # over the limit: the one unused for longest leaves
        assert http.get("https://a.org/1", cache=True).cached
        assert not http.get("https://a.org/2", cache=True).cached
    assert http.cache_dir() is None and not list(tmp_path.iterdir())
    assert sum(map(len, http._memory.values())) <= 1000


def test_a_folder_keeps_them_between_sessions(tmp_path: Path) -> None:
    http.configure(cache=tmp_path / "kept")
    calls: list[str] = []
    with http.use_transport(_count(calls)):
        http.get("https://a.org/1", cache=True)
        assert http.get("https://a.org/1", cache=True).cached
    assert len(calls) == 1 and len(list((tmp_path / "kept" / "http").glob("*.bin"))) == 1
