import asyncio
import zipfile

import pytest

from scicomm.mcp_server import Assistant, build_server


def test_assistant_answers_a_question(tmp_path):
    a = Assistant()
    with pytest.raises(ValueError, match="No posts loaded"):
        a.summary()
    assert "360 posts loaded" in a.load_example()
    assert "hype" in a.questions()
    text = a.answer_question("hype")
    assert text.startswith("# Is the science exaggerated?") and "## Methods" in text and "Sumner" in text
    pytest.importorskip("openpyxl")
    assert "answer.zip" in a.save_answer(str(tmp_path / "answer"))
    assert "methods.md" in zipfile.ZipFile(tmp_path / "answer.zip").namelist()
    space: dict = {}
    exec(a.script(), space)
    assert len(space["strength"]) == 360


def test_server_lists_the_tools():
    pytest.importorskip("mcp")
    tools = asyncio.run(build_server().list_tools())
    assert {"load_example", "search_bluesky", "bluesky_thread", "answer", "script"} <= {t.name for t in tools}
