# The research posts cite

```python
posts = sc.expand_links(posts)  # follow go.nature.com, bit.ly, buff.ly... (one request a second)
cited = sc.cited_research(posts)  # one row per post and work
works = sc.diffusion(cited)  # one row per work
```

`science_links()` finds DOIs (also in `nature.com/articles/...`, PLOS and
Frontiers addresses), arXiv, PubMed and PMC identifiers. `cited_research()`
looks them up:

* **OpenAlex** (`papers()`): title, abstract, journal, date, field and topic,
  open access, citations, FWCI, whether it is retracted, and its **funders
  and awards** (for EU programmes the award is the CORDIS project number).
* **Crossref** (`paper_updates()`): retractions, corrections, expressions of
  concern and withdrawals, including the Retraction Watch database.

and adds, for each post and work:

| Column | Meaning |
| --- | --- |
| `lag_days` | Days from the work's publication to the post |
| `retracted`, `retraction_date` | The work is retracted or withdrawn |
| `after_retraction` | The post came after the retraction |
| `corrected`, `correction_date` | There is a correction, erratum or expression of concern |

`diffusion()` summarises each work: posts, accounts, platforms, first and
last post, days to the first post, span, and posts after a retraction.

If Crossref does not answer for some DOIs, a warning says so and the rest
goes on; answers are cached, so running again fills the gaps.
