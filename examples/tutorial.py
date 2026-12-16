"""A first study without keys: which research science outlets share, and how fast.

Run it from the repository root: ``python examples/tutorial.py``. It reads
open interfaces only (Bluesky author feeds, a Mastodon hashtag, OpenAlex and
Crossref) and writes its tables to ``examples/out/``.
"""

from __future__ import annotations

from pathlib import Path

import scicomm as sc

OUT = Path(__file__).parent / "out"
OUT.mkdir(exist_ok=True)
sc.configure(contact="scicomm-tutorial")  # put your email here: OpenAlex answers faster

# 1. Collect: three science outlets on Bluesky and a hashtag on Mastodon
posts = sc.combine(
    sc.bluesky_author("nature.com", max_results=100),
    sc.bluesky_author("newscientist.com", max_results=100),
    sc.bluesky_author("theconversation.com", max_results=100),
    sc.mastodon_hashtag("science", instance="fediscience.org", max_results=100),
)
print("Posts:", len(posts), posts["platform"].value_counts().to_dict())
posts = sc.expand_links(posts)  # go.nature.com/... -> nature.com/articles/... (one request a second)

# 2. Which posts point to research?
links = sc.science_links(posts)
print("Posts pointing to research:", int(links["cites_research"].sum()))
print("Posts with a DOI:", int(links["dois"].notna().sum()))

# 3. Look the works up: OpenAlex, Crossref retractions and corrections, time to the post
cited = sc.cited_research(posts)
works = sc.diffusion(cited)
print("Works found in OpenAlex:", cited["openalex_id"].nunique())
print("Median days from publication to post:", cited["lag_days"].median())
print("Retracted works:", int(works["retracted"].sum()), "| corrected:", int(works["corrected"].sum()))
print(works[["journal", "posts", "first_lag_days"]].head(5).to_string(index=False))

# 4. Style and certainty, by platform and by whether the post cites research
style = sc.text_features(posts).merge(links[["unit_id", "cites_research"]], on="unit_id")
print(sc.compare(style, "certainty", by="cites_research"))

# 5. Sentences worth checking
claims = sc.claims(posts)
print("Claim sentences:", len(claims))

for name, table in {
    "posts": sc.pseudonymise(
        posts, salt="tutorial", keep=["nature.com", "newscientist.com", "theconversation.com"]
    ),
    "cited": cited,
    "works": works,
    "claims": claims,
}.items():
    table.to_csv(OUT / f"{name}.csv", index=False)

# 6. With a model (optional): fidelity of each post to the abstract it cites
#    local = sc.openai_asker("qwen2.5:14b", base_url=sc.OLLAMA, seed=1)
#    print(sc.estimate(sc.fidelity_pairs(cited), sc.codebooks.fidelity()))
#    codes = sc.code_fidelity(cited, ask=local, coder="qwen2.5-14b", cache=OUT / "answers")
