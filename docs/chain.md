# From study to press release to news

Most science news starts from a press release, and exaggerations often start
there too (Sumner et al., 2014). scicomm follows a study along the chain:
**study → press release → news → social media**, and measures what each step
copies, keeps, drops and adds.

## Press releases

```python
releases = sc.eurekalert("2026-11-01", "2026-12-31", subjects=["Vaccination", "Psychology"])
spain = sc.press_office_releases()  # CNIO, CNIC, CSIC, Universidad de Granada
```

`eurekalert()` reads EurekAlert's public monthly sitemaps (every release since
July 2021) and each release page: the **institution** that issued it, the
**journal**, the **title and date of the article**, its **DOI** (found in
Crossref by title and journal when the page does not give it), the **release
category** (peer-reviewed publication, meeting, ...), the **method** and
subject of research, the **conflict of interest statement**, and the text.
EurekAlert's robots.txt allows these pages; scicomm waits two seconds between
requests. AlphaGalileo requires an account and is not read.

## Which news and posts cover each release

```python
pieces = sc.combine(news, posts)
coverage = sc.release_coverage(releases, pieces, window_days=14)
```

A piece covers a release when they share the study's DOI or, if the piece
cites no study, when their texts are similar (TF-IDF cosine, by default
0.35 or more) and the piece appeared from one day before to fourteen days after
the release. `lag_hours` tells how fast.

## How much is copied

```python
copied = sc.churnalism(coverage, releases, pieces)
copied.groupby("outlet")["copied_share"].mean()
```

`copied_share` is the share of the piece's words inside sequences of five
words also in the release; `release_used` the share of the release repeated;
`longest_copy` the longest passage copied, in words. `reuse` classes each
piece as `copy` (half or more copied), `heavy` (a fifth or more), `light` or
`original`.

## Across languages

An English release translated into a Spanish story shares no words with it.
With a multilingual encoder, `release_coverage()` links them, and
`translated_reuse()` finds the sentences of the story that say what a
sentence of the release says:

```python
enc = sc.st_encoder()  # multilingual E5 (pip install "scicomm[nlp]")
coverage = sc.release_coverage(releases, pieces, encoder=enc, min_similarity=0.8)
sc.translated_reuse(coverage, releases, pieces, enc, threshold=0.85)
```

## What is kept, dropped and added

```python
m = sc.reproducibility_mentions(sc.combine(releases, pieces))
chain = sc.chain_mentions(coverage, m)
sc.chain_summary(chain)  # per aspect
sc.chain_summary(chain, coverage, by="outlet")  # per outlet
```

For each release–piece link and each aspect (replication, preregistration,
open data and code, preprint status, design, sample, limitations,
uncertainty, independent experts, funding, novelty, source): `kept`,
`dropped`, `added` or `absent`. `pct_kept` says how often what the release
said survives; `pct_added`, how often the piece adds what the release did
not say (for `novelty_claim`, exaggeration added by the news).

## When

```python
cited = sc.cited_research(sc.combine(releases, news, posts))
sc.timeline(cited)  # per work: first release, first news, first post, hours between
```
