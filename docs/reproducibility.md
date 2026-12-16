# Reproducibility and open science

How much does science communication tell the public about whether a result
can be reproduced and replicated, and about the open science practices
behind it? scicomm answers three questions, for news, press releases and
posts alike.

## 1. What the piece says

```python
news = sc.article_text(sc.news_feeds(country="ES"))
m = sc.reproducibility_mentions(news)
sc.reproducibility_profile(news, m, by="author_handle")
```

Transparent rules in Spanish and English mark, for each piece:

| Aspect | Columns |
| --- | --- |
| Replication | `replication`, `replication_failed`, `replication_needed`, `reproducibility_debate` (crisis, p-hacking, publication bias, open science), `replication_any` |
| Open science practices | `preregistration`, `open_data`, `open_code`, `open_access`; `open_science`, `open_practices` |
| Review status | `preprint`, `peer_reviewed`, `review_status` |
| What a reader needs to judge the evidence | `study_design` and `design_type`, `sample_size` and `sample_n`, `limitations`, `uncertainty`, `independent_expert`, `funding_conflicts`, `source_cited` |
| Warning signs | `novelty_claim` (first, breakthrough), `retraction` (retractions, corrections, fraud) |

Every mention keeps the words around it (`evidence`), to read and check.
"Replication" next to viruses, DNA or cells is not counted unless the words
around it are about studies. `transparency` is the share of ten items present
(source, design, sample, limitations, uncertainty, review status,
independent expert, funding, open science, replication): a descriptive
index, not a validated scale.

To code the same with people or models, and to validate the rules:

```python
book = sc.codebooks.reproducibility()
sc.coding_sheet(news.sample(200, random_state=1), book, "coding/ana.csv")
codes = sc.code_texts(news, book, ask=local, language="es")
```

The codebook draws on criteria for health news quality (Schwitzer, 2008;
HealthNewsReview.org) and on exaggeration in press releases (Sumner et al.,
2014); it has two worked examples.

### Validating the rules

Rules find words, not meanings. Before reporting how often news mention
replication or open science, compare the rules with people:

```python
sample = sc.validation_sample(news, m, n=200)  # oversamples the rare mentions
sc.coding_sheet(sample, sc.codebooks.reproducibility(), "coding/ana.csv", coder="ana")
# ... two people code the sheets ...
people = sc.read_codes(["coding/ana.csv", "coding/luis.csv"], book=sc.codebooks.reproducibility())
sc.reliability(people)  # do people agree?
sc.evaluate(pd.concat([people, sc.rules_as_codes(m)]), reference=["ana", "luis"])
```

`rules_as_codes()` turns the rules' answers into codes of the codebook, so
the rules are one more coder for `evaluate()` (accuracy, kappa, F1 per
variable). Mentions of replication or open science are rare, so a random
sample would hold too few of them: `validation_sample()` draws half of it
from pieces where those rules fire, and `sampling_weight` corrects
prevalence estimates for that.

## 2. What the study did

```python
cited = sc.cited_research(news)  # the works each piece cites
practices = sc.study_practices(cited)
```

For each work:

* **Open access and preprints**, from OpenAlex.
* **Design and sample size**, from the abstract.
* **Registration** (ClinicalTrials.gov, ISRCTN, EU CTR, PROSPERO, OSF,
  AsPredicted), **data** and **code** availability (`open`, `on_request`,
  `not_shared`, `supplementary`, `statement_only`, `none`), from the full
  text of open articles in PubMed Central, with rules in the spirit of ODDPub
  (Riedel, Kip & Bobrov, 2020). Without full text they are `unknown`.
* **Retraction**, from OpenAlex and Crossref.
* **Later replications**: `replications()` counts the works that cite the
  study and speak of replicating it, and of failing to (OpenAlex), with a few
  titles. They are candidates to read: a work may discuss replication in
  general, or replicate successfully.

## 3. Whether the piece carries it to the public

```python
gap = sc.reproducibility_gap(cited, m, practices)
sc.gap_summary(gap)
sc.gap_summary(gap, news, by="author_handle")
```

One row per piece, work and practice, with `status`:

| Status | Meaning |
| --- | --- |
| `reported` | The study did it and the piece says so |
| `unreported` | The study did it; the piece does not say |
| `claimed` | The piece says so; the study shows no sign of it |
| `absent` | Neither |
| `unknown` | The study's side is not known (e.g. data sharing without full text) |

## A first look

110 articles of eight Spanish outlets (SINC, SINC Salud, SMC España, El País,
ABC, 20minutos, The Conversation, Infosalus), December 2026:

* Mentions of replication or reproducibility were rare (one article in 110),
  and none mentioned open data, open code, preregistration or open access.
* 37 articles linked 90 studies (92 article–study pairs); 25 studies had
  full text in PubMed Central.
* In 70 pairs the study was open access, and no article said so; the pairs
  where the study had open data (7), open code (5) or a registration (7)
  went unmentioned too.
* The design of the study was reported in 46% of the pairs where it could be
  read from the abstract, and the sample size in 54%.

A sample this small only shows the method works; a study needs a corpus
collected over months, rules validated against people, and models checked
with `evaluate()`.

!!! tip "Keys"
    Set `OPENALEX_API_KEY` (free) for the OpenAlex requests (two per work for
    replications), and `NCBI_API_KEY` (free) to read full texts faster.
