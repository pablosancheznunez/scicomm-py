# Tutorial: a first study without keys

`examples/tutorial.py` in the repository runs a small study with open
interfaces only: three science outlets on Bluesky and a hashtag on Mastodon,
the research their posts point to (OpenAlex, Crossref), its style and its
claims. No key or account is needed.

```bash
python examples/tutorial.py
```

```python
import scicomm as sc

sc.configure(contact="you@example.org")  # OpenAlex answers faster with an email

posts = sc.combine(
    sc.bluesky_author("nature.com", max_results=100),
    sc.bluesky_author("newscientist.com", max_results=100),
    sc.bluesky_author("theconversation.com", max_results=100),
    sc.mastodon_hashtag("science", instance="fediscience.org", max_results=100),
)
posts = sc.expand_links(posts)  # go.nature.com/... -> nature.com/articles/...
links = sc.science_links(posts)
cited = sc.cited_research(posts)  # OpenAlex + Crossref retractions and corrections
works = sc.diffusion(cited)  # one row per work: posts, platforms, days to first post
```

A run in December 2026 gave:

| | |
| --- | --- |
| Posts | 348 (248 Bluesky, 100 Mastodon) |
| Posts pointing to research | 199 |
| Posts with a DOI | 97 (5 before expanding short links) |
| Works found in OpenAlex | 90 |
| Median days from publication to post | 2.6 |

Expanding short links matters: journals post `go.nature.com` links, which
hide the DOI. The next steps of a real study are in the guide: code
[fidelity](fidelity.md) with a model, group posts into [topics](nlp.md),
and compare [institutions](institutions.md).

!!! tip "OpenAlex key"
    Without a key, OpenAlex shares a small free daily budget among everyone
    on your network. A free key (openalex.org/settings/api) in
    `OPENALEX_API_KEY` gives you your own.
