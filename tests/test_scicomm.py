import json

import pandas as pd
import pytest

import scicomm as sc
from scicomm._core import http


def _bsky_post(i, text, reply=None, handle="ana.bsky.social"):
    rec = {"text": text, "createdAt": f"2025-0{i}-01T00:00:00Z", "langs": ["es"]}
    if reply:
        rec["reply"] = {"parent": {"uri": reply}}
    return {
        "uri": f"at://did:plc:a/app.bsky.feed.post/r{i}",
        "author": {"did": "did:plc:a", "handle": handle, "displayName": "Ana"},
        "record": rec,
        "likeCount": i,
        "repostCount": 1,
        "replyCount": 0,
        "embed": {"$type": "app.bsky.embed.images#view", "images": [{"fullsize": f"https://cdn/{i}.jpg"}]},
    }


def test_bluesky_search_and_thread():
    found = {
        "posts": [
            _bsky_post(1, "Nuevo estudio #vacunas arXiv:2401.01234"),
            _bsky_post(2, "Respuesta", reply="at://x/1"),
        ],
        "cursor": "c2",
    }
    address = "https://api.bsky.app/xrpc/app.bsky.feed.searchPosts?q=vacunas&limit=100&sort=latest"
    with http.use_transport({address: found}):
        out = sc.bluesky_search("vacunas")
        with pytest.warns(UserWarning, match="100 posts per search"):
            assert len(sc.bluesky_search("vacunas", max_results=500)) == 2
    assert len(out) == 2
    assert out.loc[0, "url"] == "https://bsky.app/profile/ana.bsky.social/post/r1"
    assert out.loc[0, "media_urls"] == "https://cdn/1.jpg" and out.loc[0, "lang"] == "es"
    assert out.loc[1, "kind"] == "reply" and out.loc[1, "parent_id"] == "bluesky:at://x/1"
    thread = {"thread": {"post": _bsky_post(1, "root"), "replies": [{"post": _bsky_post(2, "child")}]}}
    with http.use_transport({"https://public.api.bsky.app/xrpc/app.bsky.feed.getPostThread?": thread}):
        t = sc.bluesky_thread("at://x/1")
    assert t["text"].tolist() == ["root", "child"]


def test_bluesky_author_without_reposts():
    feed = {
        "feed": [
            {"post": _bsky_post(1, "a")},
            {"post": _bsky_post(2, "b"), "reason": {"$type": "x#reasonRepost"}},
        ]
    }
    with http.use_transport({"https://public.api.bsky.app/xrpc/app.bsky.feed.getAuthorFeed?": feed}):
        out = sc.bluesky_author("ana.bsky.social")
    assert out["text"].tolist() == ["a"]


def test_no_source_asks_for_a_key():
    import inspect

    asking = {"api_key", "token", "app_password"}
    sources = (sc.sources, sc.news, sc.pressreleases, sc.channels)
    for module in sources:
        for name in module.__all__:
            fn = getattr(module, name)
            if inspect.isfunction(fn):
                assert not asking & set(inspect.signature(fn).parameters), name


def test_read_posts_tiktok_preset(tmp_path):
    data = {
        "data": {
            "videos": [
                {
                    "id": 123,
                    "video_description": "La ciencia del sueño #ciencia",
                    "create_time": 1735689600,
                    "username": "divulga",
                    "view_count": 900,
                    "like_count": 90,
                    "share_count": 9,
                    "comment_count": 3,
                    "hashtag_names": ["ciencia", "sueño"],
                    "voice_to_text": "hola a todos",
                }
            ]
        }
    }
    f = tmp_path / "tt.json"
    f.write_text(json.dumps({"videos": data["data"]["videos"]}), "utf-8")
    out = sc.read_posts(f, preset="tiktok", query="sueño")
    r = out.iloc[0]
    assert r["platform"] == "tiktok" and r["unit_id"] == "tiktok:123"
    assert r["created_at"] == "2025-01-01T00:00:00Z"
    assert r["url"] == "https://www.tiktok.com/@divulga/video/123"
    assert r["hashtags"] == "ciencia sueño" and "[transcript] hola a todos" in r["text"]
    assert r["likes"] == 90 and r["query"] == "sueño"
    with pytest.raises(ValueError):
        sc.read_posts(f, preset="nope")


POSTS = pd.DataFrame(
    {
        "unit_id": ["p1", "p2", "p3"],
        "platform": ["bluesky", "bluesky", "youtube"],
        "author_id": ["d1", "d2", "c1"],
        "author_handle": ["ana", "luis", "uc3m"],
        "author_name": ["Ana", "Luis", "UC3M"],
        "created_at": ["2025-01-05T00:00:00Z", "2025-01-20T00:00:00Z", "2025-02-01T00:00:00Z"],
        "text": [
            "A new study proves this drug cures 90% of patients! https://doi.org/10.1000/ABC.123.",
            "This might suggest a small effect, perhaps. Thanks @ana",
            "Un estudio publicado indica que el ejercicio reduce el riesgo un 30%. ¿Lo sabías?",
        ],
        "lang": ["en", "en", "es"],
        "links": ["https://www.nature.com/articles/x", None, "https://www.uc3m.es/noticia"],
        "likes": [10, 1, 100],
        "shares": [2, 0, 10],
        "views": [None, None, 10000],
        "url": ["u1", "u2", "u3"],
        "source_record": ["{}", "{}", "{}"],
    }
)


def test_science_links():
    out = sc.science_links(POSTS).set_index("unit_id")
    assert out.loc["p1", "dois"] == "10.1000/abc.123"
    assert out.loc["p1", "link_kinds"] == "doi journal"
    assert not out.loc["p2", "cites_research"]
    assert out.loc["p3", "link_kinds"] == "university"
    long = sc.science_links(POSTS, long=True)
    assert long.values.tolist() == [["p1", "doi", "10.1000/abc.123"]]
    assert sc.extract_dois("see 10.1371/journal.pone.0123456/full)") == ["10.1371/journal.pone.0123456"]
    assert sc.scholarly_domain("https://uber.es/x") is None


def test_text_features_and_claims():
    f = sc.text_features(POSTS).set_index("unit_id")
    assert f.loc["p1", "boosters"] >= 2 and f.loc["p1", "certainty"] == 1.0
    assert f.loc["p2", "hedges"] == 3 and f.loc["p2", "certainty"] == -1.0
    assert f.loc["p3", "lang_used"] == "es" and f.loc["p3", "questions"] == 1
    assert f.loc["p1", "percentages"] == 1 and f.loc["p1", "urls"] == 1 and f.loc["p2", "mentions"] == 1
    c = sc.claims(POSTS)
    assert set(c["unit_id"]) == {"p1", "p3"}
    assert "source" in c.iloc[0]["cues"] and c["score"].min() >= 2


def test_pseudonymise():
    p = sc.pseudonymise(POSTS, salt="s3cret", keep=["uc3m"])
    assert (
        p.loc[0, "author_handle"].startswith("acct_") and p.loc[0, "author_handle"] == p.loc[0, "author_id"]
    )
    assert p.loc[2, "author_handle"] == "uc3m" and p.loc[2, "url"] == "u3"
    assert pd.isna(p.loc[0, "url"]) and p["source_record"].isna().all()
    assert "@" + p.loc[0, "author_handle"] in p.loc[1, "text"]  # mention of ana = ana's pseudonym
    assert sc.pseudonymise(POSTS, salt="other").loc[0, "author_id"] != p.loc[0, "author_id"]


def test_engagement_over_time_compare():
    e = sc.engagement(POSTS).set_index("unit_id")
    assert e.loc["p1", "interactions"] == 12 and e.loc["p3", "per_view"] == 11.0
    assert e.loc["p1", "percentile"] == 100.0
    t = sc.over_time(POSTS, freq="MS")
    assert t["posts"].tolist() == [2, 1]
    cmp = sc.compare(pd.DataFrame({"g": list("aaabbb"), "x": [1, 2, 3, 10, 11, 12]}), "x", "g", reference="a")
    assert cmp.set_index("g").loc["b", "delta_vs_ref"] == 1.0
    assert sc.cliffs_delta([1, 2], [1, 2]) == 0.0


def test_codebooks_are_valid():
    for name in [
        "generic_frames",
        "science_frames",
        "checkworthy",
        "communicator",
        "purpose",
        "sentiment",
        "visual_science",
    ]:
        book = getattr(sc.codebooks, name)()
        assert book.names and book.prompt()


def test_media_table_and_coding_texts():
    posts = POSTS.assign(media_urls=["https://a/1.jpg https://a/2.jpg", None, "https://a/3.jpg"], title=None)
    m = sc.media_table(posts)
    assert m["unit_id"].tolist() == ["p1#1", "p1#2", "p3#1"] and m.loc[0, "post_id"] == "p1"
    book = sc.codebooks.sentiment()
    out = sc.code_texts(
        posts,
        book,
        ask=lambda prompt, schema, image: {"sentiment": "positive", "emotion": "hope", "rationale": ""},
    )
    assert len(out) == 6 and set(out["value"]) == {"positive", "hope"}


def test_frames_from_video(tmp_path):
    cv2 = pytest.importorskip("cv2")
    import numpy as np

    path = tmp_path / "v.avi"
    w = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"MJPG"), 10, (64, 48))
    for i in range(50):
        img = np.full((48, 64, 3), 0 if i < 25 else 255, np.uint8)
        w.write(img)
    w.release()
    out = sc.frames(path, tmp_path / "f", every=1.0)
    assert len(out) == 5
    scenes = sc.frames(path, tmp_path / "g", every=0.5, scene_threshold=20)
    assert len(scenes) == 2
