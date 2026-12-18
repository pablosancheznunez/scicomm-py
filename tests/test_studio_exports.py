import io
import zipfile

import pandas as pd

import scicomm as sc
from scicomm.studio.exports import coding_pack, flat, load_project, posts_html, save_project, script
from scicomm.studio.theme import PLATFORM_COLOURS


def test_example_posts() -> None:
    posts = sc.example_posts()
    assert len(posts) == 360
    assert set(posts["platform"]) == {"youtube", "bluesky", "mastodon", "tiktok", "news"}
    assert posts["unit_id"].is_unique
    assert "Invented" in posts.attrs["provenance"]["note"]


def test_coding_pack_and_html() -> None:
    posts = sc.example_posts()
    with zipfile.ZipFile(io.BytesIO(coding_pack(posts, sc.codebooks.sentiment(), n=20))) as zf:
        names = zf.namelist()
        sheet = pd.read_csv(io.BytesIO(zf.read("coding_sheet.csv")))
    assert "coding_sheet.xlsx" in names and "coding_sheet_codebook.csv" in names
    assert len(sheet) == 20
    html = posts_html(posts.head(3), PLATFORM_COLOURS, labels={"likes": "me gusta"})
    assert html.count('class="sc-post"') == 3 and "<script" not in html


def test_project_round_trip_and_script() -> None:
    posts = sc.example_posts().head(10)
    code = ["posts = sc.example_posts()", "posts = posts.head(10)"]
    back, code_back, meta = load_project(save_project(posts, code, settings={"lang": "en"}))
    assert len(back) == 10 and code_back == code and meta["settings"]["lang"] == "en"
    namespace: dict = {}
    exec(script(code), namespace)
    assert len(namespace["posts"]) == 10
    assert flat(pd.DataFrame({"a": [[1, 2]]}))["a"][0] == "1; 2"


def test_filled_sheets_give_agreement() -> None:
    posts = sc.example_posts()
    book = sc.codebooks.sentiment()
    with zipfile.ZipFile(io.BytesIO(coding_pack(posts, book, n=30))) as zf:
        sheet = pd.read_csv(io.BytesIO(zf.read("coding_sheet.csv")))
    sheets = []
    for coder, flip in (("ana", 0), ("luis", 3)):
        s = sheet.copy()
        s["coder"] = coder
        for v in book.names:
            cats = book[v].categories
            s[v] = [cats[(i + (flip if i % 5 == 0 else 0)) % len(cats)] for i in range(len(s))]
        sheets.append(s)
    agree = sc.reliability(sc.read_codes(sheets, book=book), book=book)
    assert set(agree["variable"]) == set(book.names)
