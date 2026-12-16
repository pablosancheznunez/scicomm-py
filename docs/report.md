# Report and manifest

## A report to share

```python
sc.report(
    news,
    "report.html",
    title="Science news in Spain, December 2026",
    mentions=m,
    gap=gap,
    chain=chain,
    coverage=copied,
    voices=v,
)
```

One self-contained HTML page (no scripts, no external files): the corpus by
platform, kind and outlet; what each outlet says about reproducibility and
open science; what pieces tell of what studies did; how much they copy press
releases and what they lose from them; and who speaks. Open it, send it, print
it.

## A manifest to repeat the study

```python
sc.manifest(
    "manifest.json",
    {"news": news, "releases": releases, "codes": codes},
    codebooks=[sc.codebooks.reproducibility()],
    models={"qwen": "qwen2.5:14b via Ollama, seed 1"},
    notes="Spanish outlets in scicomm.FEEDS, collected daily from 2026-12-16.",
)
```

The manifest records the versions of scicomm and its dependencies, and for
each table its size, sources, queries, periods, coders and a SHA-256
fingerprint of its units, never texts. Publish it with the identifiers and
codes (for example in Zenodo), so that others can rebuild the corpus and
check the analysis.
