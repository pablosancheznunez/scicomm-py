# scicomm

[![CI](https://github.com/pablosancheznunez/scicomm-py/actions/workflows/ci.yml/badge.svg)](https://github.com/pablosancheznunez/scicomm-py/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/scicomm)](https://pypi.org/project/scicomm/)
[![Docs](https://img.shields.io/badge/docs-online-blue)](https://pablosancheznunez.com/scicomm-py/)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25276703.svg)](https://doi.org/10.5281/zenodo.25276703)
[![ORCID](https://img.shields.io/badge/ORCID-0000--0001--7845--9506-A6CE39?logo=orcid&logoColor=white)](https://orcid.org/0000-0001-7845-9506)

**What happens to a study once people start talking about it.**

scicomm follows science from the press release to the news and the social
networks. It is for people who study communication, and for press offices that
want to know what became of their work. It gathers what was said, finds the
study behind it and measures what changed on the way.

```python
import pandas as pd
import scicomm as sc

said = pd.DataFrame(
    {
        "unit_id": ["release", "headline", "post"],
        "text": [
            "In an observational study of older adults, drinking coffee was linked to a lower risk of dementia.",
            "Coffee prevents dementia",
            "Coffee cuts the risk of dementia. People should drink three cups a day.",
        ],
    }
)
sc.claim_strength(said)[["unit_id", "claim_level", "advice"]]
```

| unit_id | claim_level | advice |
| --- | --- | --- |
| release | correlational | False |
| headline | causal | False |
| post | causal | True |

The texts are invented; the readings are those of the package.

**Without programming**: `uvx --from "scicomm[app]" scicomm app` opens the same
analyses in the browser, in English or Spanish.

Posts and news can also be coded with codebooks, by people and by language
models, with the reliability figures that a methods section needs. The rules and
the models are measurements: check them against people before publishing.

Author: Pablo Sánchez-Núñez ([ORCID 0000-0001-7845-9506](https://orcid.org/0000-0001-7845-9506)).
There is an R package with the same name; it is a different project.

## What it does

| Step | Functions |
| --- | --- |
| **Collect** | `youtube_search()`, `youtube_videos()`, `youtube_comments()`; `bluesky_search()`, `bluesky_author()`, `bluesky_thread()`; `mastodon_hashtag()`, `mastodon_account()`, `mastodon_search()`; `read_posts()` for exports of TikTok, Meta, X, Reddit, Media Cloud (`PRESETS`); `expand_links()` for short links; `combine()` |
| **News** | `news_feeds()` (newspapers, agencies, magazines, press releases: `FEEDS`), `gdelt_news()`, `google_news()`, `read_articles()`, `article_text()`, `outlets()`; `collect_news()` builds a corpus day by day |
| **Protect** | `pseudonymise()`: stable pseudonyms for accounts and mentions, public institutions kept |
| **The research cited** | `science_links()`; `cited_research()` (OpenAlex: journal, field, open access, citations, funders and awards; Crossref: retractions and corrections; days from publication to post); `diffusion()` |
| **Fidelity** | `code_fidelity()` with `codebooks.fidelity()`: post against the abstract it cites (Sumner et al., 2014) |
| **Press releases** | `eurekalert()`, `press_office_releases()`; `release_coverage()`, `churnalism()`, `chain_mentions()`, `timeline()`: study → release → news → social media |
| **Voices and corrections** | `quotes()`, `voices()` (authors, independent experts, industry, officials); `revisit()` finds corrections and removals |
| **More channels** | `podcast_episodes()`, `telegram_channel()`, `wikipedia_citations()`, `wikipedia_pageviews()`; news and rules in Catalan, Galician, Basque and Portuguese |
| **Exaggeration** | `claim_strength()`, `exaggeration()`, `overclaiming()`, `health_news_criteria()` |
| **Retractions and citations** | `retraction_status()`, `after_retraction()`, `citation_trajectory()`, `attention_and_citations()` |
| **Equity** | `speaker_gender()`, `gender_balance()`, `named_institutions()` (Spanish regions), `research_origin()`, `feed_origin()` |
| **Images** | `article_images()`, `code_news_images()` |
| **Observatory and validation** | `observatory()`, `open_dataset()`, `validation_kit()`, `rule_accuracy()` |
| **Report** | `report()` (HTML to share), `manifest()` (what someone needs to repeat the study) |
| **Reproducibility** | `reproducibility_mentions()` (replication, preregistration, open data and code, open access, preprints, design, sample, limitations, uncertainty...), `study_practices()` (what the study did: PubMed Central full text, OpenAlex), `replications()`, `reproducibility_gap()`, `codebooks.reproducibility()`; `validation_sample()` and `rules_as_codes()` to validate the rules against people |
| **Language** | `text_features()`, `claims()`, `fact_checks()`, `match_claims()`; embeddings (`st_encoder()`, `ollama_encoder()`, `tfidf_encoder()`), `topics()`, `semantic_search()`, `claim_support()`, `extract()` |
| **Institutions** | `institution_posts()` (SINC, ERC, Horizon Europe, CSIC, ISCIII, SMC España), `funded_works()` and `funded_by()` (ERC, MSCA, AEI, with CORDIS projects), `codebooks.institutional()` |
| **Code** | Codebooks for frames, science frames, check-worthy claims, communicators, purpose, sentiment, stance, fidelity, institutional posts and visual science; `code_texts()`, `code_images()`, `code_video()` with Claude or local models, in English or Spanish, with worked examples, a cache and `estimate()`; `coding_sheet()` for people |
| **Evaluate** | `reliability()`, `evaluate()`, `stability()`, `compare_coders()`; `review_queue()`; `suggest_codebook()` for drafts |
| **Images and video** | `media_table()`, `frames()`, `contact_sheet()`, `transcribe()`; `features()`, `vis()`, `duplicates()` |
| **Analyse** | `engagement()`, `over_time()`, `compare()` with Cliff's delta |

## Installation

```bash
pip install scicomm
pip install "scicomm[models]"   # Claude
pip install "scicomm[video]"    # frames and transcripts
pip install "scicomm[app]"      # scicomm studio, the web interface: scicomm app
pip install "scicomm[mcp]"      # for AI assistants: scicomm mcp
pip install git+https://github.com/pablosancheznunez/scicomm-py   # development version
```

## Without programming

`scicomm app` opens **scicomm studio** in the browser, in English with Spanish
(installers to double-click for [Windows](https://github.com/pablosancheznunez/scicomm-py/releases/latest/download/install-scicomm-windows.bat) and
[macOS](https://github.com/pablosancheznunez/scicomm-py/releases/latest/download/install-scicomm-mac.command); in one line:
`uvx --from "scicomm[app]" scicomm app`): gather posts (Mastodon, Bluesky
searches, accounts and threads, YouTube videos and comments, news, exported
files, your own spreadsheet), read them, answer ready research questions in one
click, build a codebook and code posts in the browser with several people,
measure agreement, code with a language model and compare it with people, and
export a **Word draft of the paper** with APA tables and figures, Excel
(pseudonymised if you wish), an HTML report, a project file and the Python code
of every step.

`scicomm mcp` serves the same questions to Claude and other AI assistants
through the Model Context Protocol.

## Example: how is mRNA research framed on YouTube and Bluesky?

```python
import pandas as pd
import scicomm as sc

sc.configure(contact="you@example.org")

yt = sc.youtube_search("mRNA vaccine", published_after="2025-01-01", max_results=200)  # YOUTUBE_API_KEY
sc.bluesky_login()  # BLUESKY_HANDLE and BLUESKY_APP_PASSWORD
bs = sc.bluesky_search("mRNA", since="2025-01-01", max_results=500)
posts = sc.combine(yt, bs)

links = sc.science_links(posts)  # which posts cite research, and which papers
style = sc.text_features(posts)  # certainty, readability, numbers...
to_check = sc.claims(posts)  # sentences worth checking

book = sc.codebooks.science_frames()
sc.coding_sheet(posts.sample(200, random_state=1), book, "sheet_ana.csv", coder="ana")
humans = sc.read_codes(["sheet_ana.csv", "sheet_luis.csv"], book=book)
local = sc.code_texts(
    posts, book, coder="qwen", runs=3, ask=sc.openai_asker("qwen2.5:14b", base_url=sc.OLLAMA)
)
sc.evaluate(pd.concat([humans, local]), reference=["ana", "luis"])

eng = sc.engagement(posts)
sc.compare(eng.merge(links, on="unit_id"), "percentile", by="cites_research")
```

## Tutorial

`examples/tutorial.py` runs a first study with open interfaces only (no keys):
science outlets on Bluesky and Mastodon, the research they cite, its funders
and retractions, and how fast it travelled. See the
[tutorial](https://pablosancheznunez.com/scicomm-py/tutorial/).

## Validation study

`validation/study.py` runs a study comparing models, and the rule baseline,
with human coders: collect, sample, coding sheets for people, coding by local
and remote models, and the reliability, agreement and stability tables for a
methods section. See the [guide](https://pablosancheznunez.com/scicomm-py/validation/).

## Responsible use

* **Terms and access.** TikTok's Research API and Meta's Content Library
  require an approved application and forbid sharing raw data; YouTube's API
  terms limit storage. scicomm reads what you are allowed to collect and does
  not download videos.
* **People.** Most accounts belong to private individuals. Pseudonymise
  before sharing (`pseudonymise()`), report aggregates, and do not quote posts
  that could identify their authors without a reason your ethics review accepts.
* **Rules and models are measurements.** Lexicons, claim detection and model
  codes must be validated against people (`evaluate()`) and reported with the
  codebook version, the model and its settings.
* **Samples, not censuses.** Platform search depends on ranking and changes
  over time; record queries and retrieval times (they are in every row).

## Citation

Sánchez-Núñez, P. (2026). *scicomm: Science communication on social media and the web, studied with people
and language models* (Python package). Zenodo. https://doi.org/10.5281/zenodo.25276703

This DOI always resolves to the latest version; each release has its own (see [`CITATION.cff`](CITATION.cff)).

## Licence

MIT. The image measures and perceptual hash are those of
[image-archive](https://github.com/pablosancheznunez/image-archive-py) and give the
same numbers.
