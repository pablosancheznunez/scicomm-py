# scicomm

**Science communication on social media and the web, studied with people and language models.**

`scicomm` gathers posts about science from several platforms into one table,
finds the research they point to, describes their text, images and videos,
and codes them with codebooks, by people and by models, with the reliability
and the evaluation of models against people that a methods section needs.

!!! note "Not the R package"
    This is the Python package `scicomm`. The R package
    [scicomm](https://github.com/pablosancheznunez/scicomm), which assesses the
    fidelity and audience fit of versions of a finding, is a different project.

## Installation

```bash
pip install scicomm
pip install "scicomm[models]"   # Claude
pip install "scicomm[video]"    # frames and transcripts
pip install "scicomm[app]"      # scicomm studio, the web interface: scicomm app
pip install git+https://github.com/pablosancheznunez/scicomm-py   # development version
```

## What it does

| Step | Guide |
| --- | --- |
| A first study without keys | [Tutorial](tutorial.md) |
| Collect posts from YouTube, Bluesky, Mastodon and research exports | [Collecting posts](collect.md) |
| Collect news from newspapers, agencies, magazines and press releases (RSS, GDELT, Google News) | [News](news.md) |
| What the cited research is, whether it was retracted, how fast it travelled | [The research posts cite](cited.md) |
| Press releases (EurekAlert, press offices), which news cover them, how much they copy and what they lose | [From study to press release to news](chain.md) |
| Who is quoted: authors, independent experts, industry, officials | [Who speaks](voices.md) |
| Causal claims, advice, mice told as people, relative risks; health news criteria | [Exaggeration](claims.md) |
| Retracted studies still in the news; attention and later citations | [Retractions and citations](impact.md) |
| Gender of sources, institutions and regions, Spanish or foreign science, countries | [Equity](equity.md) |
| A standing observatory, an open dataset and validation with people | [Observatory](observatory.md) |
| Podcasts, Telegram channels and Wikipedia | [More channels](channels.md) |
| A report to share and a manifest to repeat the study | [Report and manifest](report.md) |
| Whether posts report the research faithfully | [Fidelity](fidelity.md) |
| What communication says about replication and open science, and what the studies did | [Reproducibility](reproducibility.md) |
| Style, certainty, claims worth checking and published fact-checks | [Style, claims and fact-checks](research.md) |
| Embeddings, topics, semantic search, claim support, extraction | [Language processing](nlp.md) |
| SINC, ERC, MSCA, Horizon Europe, CSIC: their accounts and the research they fund | [Institutions and funders](institutions.md) |
| Code with codebooks, by people and by models; reliability and model evaluation | [Codebooks, people and models](coding.md) |
| Draft codebooks, review queues, cost and cache | [Models as assistants](assistants.md) |
| Images of posts, video frames and transcripts | [Images and video](media.md) |
| Engagement, change over time and comparisons | [Engagement and comparisons](analysis.md) |
| Terms, privacy and what the measures mean | [Responsible use](responsible.md) |
| A ready-made study comparing models with human coders | [Validation study](validation.md) |

## A first study

```python
import pandas as pd
import scicomm as sc

sc.configure(contact="you@example.org")

yt = sc.youtube_search("mRNA vaccine", published_after="2025-01-01", max_results=200)  # YOUTUBE_API_KEY
sc.bluesky_login()  # BLUESKY_HANDLE, BLUESKY_APP_PASSWORD
bs = sc.bluesky_search("mRNA", since="2025-01-01", max_results=500)
posts = sc.combine(yt, bs)

links = sc.science_links(posts)
style = sc.text_features(posts)
book = sc.codebooks.science_frames()
local = sc.code_texts(posts, book, coder="qwen", ask=sc.openai_asker("qwen2.5:14b", base_url=sc.OLLAMA))
```

## Citation

Sánchez-Núñez, P. (2026). *scicomm: Science communication on social media and the web, studied with
people and language models* (Python package). Zenodo. <https://doi.org/10.5281/zenodo.25276703>

This DOI resolves to the latest version; each release has its own (see
[`CITATION.cff`](https://github.com/pablosancheznunez/scicomm-py/blob/main/CITATION.cff)).
