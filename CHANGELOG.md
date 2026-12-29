# Changelog

## 0.12.0 (2026-12-29)

* No source asks for an account or a key any more. `bluesky_search()` works without signing in and
  gives 100 posts per search, the most Bluesky shows then; it warns if there were more.
* Removed, because they only work with a key: `youtube_search()`, `youtube_videos()`,
  `youtube_comments()`, `youtube_id()`, `bluesky_login()`, `mastodon_search()`, `fact_checks()` and
  `match_claims()`. Tables of YouTube videos or comments can still be read with
  `read_posts(..., platform="youtube")`. Studies that need these functions can stay on 0.11.5.
* scicomm studio puts the news first, and models that run on your computer before those with a key.

## 0.11.5 (2026-12-29)

* Nothing is left on the computer unless you ask. Pages and records already read were kept in the
  temporary folder (`scicomm-cache`), without limit; now they stay in memory and go when Python
  closes. `configure(cache="folder")` keeps them between sessions. The old folder can be deleted.
* The documentation no longer proposes a daily collection of news: scicomm asks the sources when
  they are needed. `collect_news()` still works for studies that need their own copy.

## 0.11.4 (2026-12-29)

* `claim_strength()` reads claims about dementia, heart attacks, strokes, blood pressure,
  infections, depression and other health words in English, and "ictus", "infarto" or
  "hipertensión" in Spanish. "Coffee prevents dementia" was read as no claim. More pieces come
  out as causal or hedged: check earlier results.
* `citation_trajectory()` says how many works are missing when OpenAlex does not answer. They
  were left out without notice.
* When the daily budget of OpenAlex is spent, the error comes at once and says what to do. It
  used to wait up to five minutes.
* `eurekalert()` gives the day of each release, no longer an hour. EurekAlert writes the hour
  without saying whether it is morning or afternoon, and it was read in the wrong time zone, up to
  seven hours away. Check delays in hours (`chain_mentions()`, `timeline()`) from its releases.
* The feeds of CSIC and El Mundo point to their news; that of CSIC gave a list of old PDF files.
  `update_catalogs()` brings both to earlier versions.
* Images of 10, 12 or 14 bits saved in files of 16, as some scanners do, are no longer read as
  almost black; `contact_sheet()` shows images of 16 bits and turns photographs upright.
* The website has its own front page.

## 0.11.3 (2026-12-29)

* Excel files and coding sheets are written also with pandas before 2.1; 0.11.2 failed there.
* It needs pandas 2.0 or later: with 1.5, `cited_research()` did not read the dates and never
  found posts published after the retraction.
* Codebooks saved by Excel, as a workbook or with semicolons, and tables in UTF-16 are read;
  a file that is not a codebook, a coding sheet or a table is said to be so.
* The studio reads coding sheets that Excel in Spanish saved, keeps the categories "None" and
  "NA", and does not stop with a sheet that it cannot read.
* Word drafts work when whole numbers have gaps.

## 0.11.2 (2026-12-29)

* Pages in Latin-1 are read with their accents.
* `read_articles()` reads pages that leave `</p>` out.
* Feeds: the link is that of the post, not of its comments; the text is that of the article,
  not the credit of its picture; podcasts with a blank first line are read.
* `claim_strength()` no longer takes nouns for verbs in Spanish: "el aumento", "a causa de",
  "el límite". Fewer claims come out as causal or as advice; check earlier results.
* Voices: "who" and "esa" are no longer read as the WHO and the ESA.
* Pictures: "jefe" and "referencia" are no longer read as the EFE agency, and credits with
  accents ("Fotografía:", "Crédito:") are found.
* `health_news_criteria()` sees prices with € and $; "anys" alone is no longer availability.
* `gdelt_news(until=...)` without `since` is no longer ignored: it covers the 90 days before.
* `fidelity_pairs()` and `revisit()` no longer compare a missing text as the word "nan".
* `similar()` never returns the text itself. `since` accepts dates with a time zone.
* Images: transparent areas count as white, photographs are turned upright, and files with
  the same name in different folders keep different ids.
* Titles of press releases have no HTML entities.
* A missing text is no longer the word "nan" in `code_texts()`, which sent it to the model, nor
  in `claim_strength()`, `voices()` and the information chain.
* `timeline()`, `cited_research()`, the information chain, `code_fidelity()`, `topics()`,
  `contact_sheet()` and others work with empty tables, missing data and repeated pieces;
  tables without rows keep their columns.
* Excel files are written whatever characters the texts have.
* The studio no longer stops with a handful of posts or with none.
* An answer of a source that is not the one expected is reported as such, not as a Python error.

## 0.11.1 (2026-12-28)

* `pseudonymise()` also hides the account in the title, the query, the links and the
  mentions followed by a full stop; the studio applies it to the results, the draft
  and the figures too.
* Coding sheets saved by Excel keep the categories "None" and "NA", and CSV files saved
  by Excel in Spanish (semicolons, Windows accents) can be read.
* Error messages no longer show API keys.
* `youtube_comments()` warns about the videos that refuse their comments.
* DOIs with a comma no longer break the request to OpenAlex.
* "synapse" (the neuronal one) is no longer read as the Synapse repository.
* The live and dependency checks on GitHub Actions run on request, not every week.

## 0.11.0 (2026-12-22)

* **Reference data** in the studio's sidebar: update the reference tables with a
  button, without installing anything, and go back to the originals. The
  methods text names the updated tables, with their date and checksum.
* `update_catalogs()` and `reset_catalogs()` take effect at once, without
  restarting Python.
* The suggested language models are a reference table (`models.csv`,
  `suggested_models()`), so a retired model needs no new release.
* `press_office_releases()` warns when it skips a feed that does not answer.
* A source that does not answer no longer stops the studio: it says so and
  keeps your data.
* The installers use the versions of the dependencies that were tested
  (`install/constraints.txt`), and the latest ones if those do not suit.
* The weekly check of the sources asks twice and opens an issue only when one
  fails two weeks in a row.

## 0.10.0 (2026-12-21)

* The studio is for writing papers:
  * **Paper draft (Word)**: methods with references, a sentence, an APA table
    and a figure for each result, limitations and data availability; figures
    as PNG (300 dpi) and SVG. The ready questions' zip carries it too.
  * **What it means and how to report it** under every result.
* **Coding in the browser**: build your own codebook in a table, code a sample
  post by post (several people, each with their name) and get Krippendorff's
  alpha at once; codes download as CSV.
* **Own spreadsheets**: `read_posts(path, columns=…)` reads any table of posts,
  with the columns guessed and checked in the studio, and a template.
* Step-by-step help to get a Bluesky app password and a YouTube API key.
* **Pseudonymised exports** in the studio (`pseudonymise()`), with a note on
  platform terms.
* `google_news()` and `search_news()` default to English and the US; the studio
  opens in English (Spanish stays in the sidebar).
* Installers for Windows and macOS are attached to every release.

## 0.9.0 (2026-12-18)

* **Ready questions** in the studio: *Is the science exaggerated?*, *Who
  speaks?* and *Reach and conversation* run every measure that answers them in
  one click and download as one results pack (HTML report, Excel, Python code,
  methods text). The engine is `scicomm.studio.recipes`.
* **Methods text** (`scicomm.studio.methods.methods_text`): a draft methods
  section, with references, written from the recorded code; in the studio's
  Export step.
* The studio gathers Bluesky accounts and threads and YouTube comments.
  `bluesky_thread()` takes bsky.app links (`bluesky_uri()`), and
  `youtube_comments()` takes video links (`youtube_id()`).
* The studio codes with a language model (Claude, Ollama or an
  OpenAI-compatible server), shows the expected tokens first and compares the
  model with human coders.
* The DOIs of the research cited in a corpus download as `dois.txt`, which
  metascience studio opens.
* **MCP server** (`scicomm mcp`, extra `mcp`): AI assistants gather posts,
  answer the ready questions and save results packs, with every step recorded
  as code (`scicomm.mcp_server`).
* **Hosting**: `streamlit_app.py`, `requirements.txt` and
  `.streamlit/config.toml` let Streamlit Community Cloud host the studio.

## 0.8.0 (2026-12-18)

* **scicomm studio**, the web interface for people who do not program
  (`pip install "scicomm[app]"`, then `scicomm app`): gather posts from
  Mastodon, Bluesky, YouTube, the news and exported files, read them, measure
  reach, language, research and voices, prepare coding sheets and measure
  agreement, and export to Excel, CSV, an HTML report, a project file and the
  Python code of every step. In Spanish and English. New command `scicomm`.
* `example_posts()`: 360 invented posts about five real studies, to practise
  with offline.
* The modules in `_core` are copies of contentcoding, written by its
  `tools/sync.py`; `core-sync.json` records the source commit and a test fails
  if a copy is edited here instead of in contentcoding.

## 0.7.0 (2026-12-18)

* **Models chosen by setting**: `configure(model=...)` and the environment
  variable `SCICOMM_MODEL` set the model used when a function gets no `model`
  or `ask`; `"openai:<model>"` and `"ollama:<model>"` choose the provider.
  New `default_model()` and `asker_for()`. Functions that took
  `model="claude-opus-5-5"` by default now take `model=None`, which means
  `default_model()`: the result is the same unless you configure another.
* **Reference tables updated without a release**: `FEEDS`, `PRESS_OFFICES`
  and `INSTITUTIONS` are now the tables `feeds.json`, `press_offices.json`
  and `institutions.json`; `update_catalogs()`, `catalog_info()`,
  `reset_catalogs()` and `read_catalog()` manage them.
* **Weekly live check** of every platform, news source and feed, which opens
  an issue when one breaks (`validation/live_check.py`).
* New page: Stability and updates (versions, deprecations, tables, models).

## 0.6.0 (2026-12-16)

* **Exaggeration**: `claim_strength()` reads the strongest causal language
  of each piece and headline (none, correlational, hedged, causal), advice to
  readers, animal or cell research told as about people, relative risks
  without absolute ones, boosters and hedges; `exaggeration()` compares
  pieces with their press release and `overclaiming()` with the study's
  design. Only sentences about research or health count.
* **Health news quality**: `health_news_criteria()` (HealthNewsReview.org
  and Media Doctor criteria, by rules); `codebooks.health_news()` and
  `codebooks.claims()`.
* **Retractions and citations**: `retraction_status()`,
  `after_retraction()` (pieces citing retracted studies and whether they say
  so), `citation_trajectory()` and `attention_and_citations()`.
* **Equity**: `speaker_gender()` (grammatical gender of the source's role,
  and names you give) and `gender_balance()`; `named_institutions()` with
  Spanish autonomous communities (`REGIONS`); `research_origin()`.
* **Images**: `article_images()` (lead images and figures, captions,
  credits, stock or research), `code_news_images()` and
  `codebooks.news_images()`.
* **Across languages and countries**: `release_coverage(encoder=)` and
  `translated_reuse()` find reuse of a release in another language;
  `feed_origin()`; outlets from Argentina, Chile, Mexico, Brazil, the UK
  Science Media Centre, France, Austria and Italy in `FEEDS`; feeds with
  blank lines before the declaration or HTML entities are read.
* **Observatory**: `code_corpus()`, `observatory()` (indicators by month,
  outlet and country, report and manifest; `--report` in
  `examples/collect_news.py`) and `open_dataset()` (codes without texts, to
  deposit).
* **Validation with people**: `validation_kit()` (sample, one sheet per
  coder, the rules' answers kept apart) and `rule_accuracy()`;
  `claims_as_codes()`.
* `chain_mentions(aspects=)`; `report(sections=)`; quotes record how they
  were attributed (`attribution`) and are attributed more often.
* PyPI shows the author's ORCID and the documentation.

## 0.5.0 (2026-12-16)

* **Press releases and the chain to the news**: `eurekalert()` reads
  EurekAlert releases (institution, journal, article, DOI, method, conflicts
  of interest, text); `press_office_releases()` reads Spanish research press
  offices (CNIO, CNIC, CSIC, UGR); `doi_from_title()`. `release_coverage()`
  links each release to the news and posts that cover it, by DOI or by text;
  `churnalism()` and `text_reuse()` measure how much they copy;
  `chain_mentions()` and `chain_summary()` show what is kept, dropped and
  added from release to piece; `timeline()` dates each study's first release,
  news and post.
* **Who speaks**: `quotes()` finds direct quotations and who said them;
  `voices()` tells, per piece, whether authors, independent experts,
  industry, officials or patients are heard.
* **Corrections**: `revisit()` and `revisit_corpus()` read articles again and
  find changes, correction notes and articles taken down.
* **More languages**: reproducibility rules in Catalan, Galician, Basque and
  Portuguese; Ara, VilaWeb, Nós Diario, Berria and Observador in `FEEDS`.
* **More channels**: `podcast_episodes()` and `download_episodes()`,
  `telegram_channel()`, `wikipedia_citations()` and `wikipedia_pageviews()`.
* **Report and manifest**: `report()` writes a self-contained HTML report;
  `manifest()` records versions, sources, queries, periods, codebooks and
  models so the study can be repeated.

## 0.4.0 (2026-12-16)

* **A news corpus over months**: `collect_news()` adds each run's new
  articles, with their texts, to a folder and logs what each outlet gave;
  `load_news()` reads it; `examples/collect_news.py` runs it daily from a
  scheduler.
* **Validating the reproducibility rules**: `validation_sample()` draws a
  sample for people that oversamples rare mentions, with sampling weights;
  `rules_as_codes()` turns the rules into codes of
  `codebooks.reproducibility()`, so `evaluate()` compares them with people.

## 0.3.0 (2026-12-16)

* **News**: newspapers, news agencies, broadcasters, science magazines and
  press releases, besides social media. `news_feeds()` and `read_feed()` read
  RSS and Atom (`FEEDS`: SINC, Europa Press, SMC España, El País, El Mundo,
  ABC, La Vanguardia, 20minutos, elDiario.es, The Guardian, BBC, The New York
  Times, Le Monde, ScienceDaily and more); `gdelt_news()` searches news
  worldwide; `google_news()` finds headlines and outlets; `read_articles()`
  and the `mediacloud` preset read lists and exports; `article_text()` reads
  bodies, links and schema.org data of pages; `outlets()`.
* **Reproducibility and open science**: `reproducibility_mentions()` finds
  what a piece says about replication, preregistration, open data and code,
  open access, preprints and peer review, design, sample, limitations,
  uncertainty, independent experts, funding, novelty and retractions, in
  Spanish and English, with evidence; `transparency()` and
  `reproducibility_profile()`; `codebooks.reproducibility()`.
  `study_practices()` reads what each cited study did (open access, preprint,
  design, sample, registration, data and code from PubMed Central full texts,
  retraction, later replications with `replications()`), and
  `reproducibility_gap()` and `gap_summary()` compare it with what the piece
  says. `availability()` classifies data and code statements.
* Works carry their PubMed Central id (`pmcid`). DOIs lose page queries and
  OUP article numbers.

## 0.2.0 (2026-12-16)

* **The research posts cite**: `cited_research()` looks DOIs, arXiv and
  PubMed identifiers up in OpenAlex (journal, field, open access, citations,
  funders and awards) and Crossref (retractions, corrections, expressions of
  concern), with the days from publication to post and posts made after a
  retraction; `diffusion()` summarises each work; `papers()`,
  `paper_updates()`. `expand_links()` follows short links (`go.nature.com`,
  `bit.ly`...), and DOIs are read from `nature.com`, PLOS and Frontiers addresses.
* **Fidelity**: `codebooks.fidelity()` and `code_fidelity()` compare each post
  with the abstract of the work it cites.
* **Mastodon**: `mastodon_hashtag()`, `mastodon_account()`, `mastodon_search()`.
* **Language processing**: text embeddings (sentence-transformers, Ollama or
  TF-IDF), `topics()` with class-based TF-IDF keywords and model labels,
  `semantic_search()`, `claim_support()`, `extract()`; `codebooks.stance()`.
* **Institutions**: `INSTITUTIONS` (SINC, ERC, Horizon Europe, CSIC, ISCIII,
  SMC España, MSCA and AEI as funders), `institution_posts()`,
  `funded_works()` with CORDIS projects, `funded_by()`,
  `codebooks.institutional()`.
* **Coding**: worked examples in codebooks, instructions in Spanish
  (`language="es"`) or your own, an answer cache, `estimate()` of size and
  cost; `code_video()` and `contact_sheet()` code whole videos from frames and
  speech; `suggest_codebook()` drafts codebooks and `review_queue()` ranks
  units for human review.
* **Fact-checks**: `fact_checks()` and `match_claims()` (Google Fact Check Tools).
* Tests replay real responses of OpenAlex, Crossref, Mastodon and Bluesky
  (`tests/fixtures/record.py` records them again). A tutorial without keys
  (`examples/tutorial.py`).

## 0.1.0 (2026-12-16)

* First version: one post table for every platform; YouTube Data API,
  Bluesky (search, author feeds, threads), and exports of TikTok's Research
  API, Meta's Content Library, X and Reddit; `pseudonymise()`;
  `science_links()`; `text_features()` and `claims()` in English and Spanish;
  codebooks for frames, science frames, check-worthy claims, communicators,
  purpose, sentiment and visual science; `media_table()`, `frames()`,
  `transcribe()`; `engagement()`, `over_time()` and `compare()`.
* Self-contained: the content analysis core (codebooks, coding by people and
  models, reliability, model evaluation, image and text measures, polite HTTP
  access) is included as `scicomm._core`.
* `validation/study.py`: a study comparing models and rules with human coders,
  from collection to the tables of a methods section.
* Documentation site, citation metadata (`CITATION.cff`, `.zenodo.json`) and
  a release workflow that publishes to PyPI through trusted publishing.
