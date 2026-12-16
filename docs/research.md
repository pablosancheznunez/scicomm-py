# Research, style and claims

## Which research a post points to

```python
links = sc.science_links(posts)  # one row per post
ids = sc.science_links(posts, long=True)  # one row per post and identifier
```

`science_links()` finds DOIs, arXiv, PubMed and PMC identifiers, and links to
journals, preprint servers, repositories, universities and science news
sites (`link_kinds`). DOIs join posts to bibliographic data (OpenAlex,
Crossref): who talks about which papers, how soon after publication, and
whether the papers were later corrected or retracted.

## Style and certainty

`text_features()` counts what can be counted reliably, in English and
Spanish: words, sentences, readability (Flesch; Fernández Huerta for Spanish),
questions, exclamations, numbers and percentages, emoji, hashtags, mentions,
links, first and second person, research and causal terms, and the balance
of *hedges* (may, sugiere) and *boosters* (proves, revolucionario) as
`certainty`, from -1 (all hedged) to 1 (all boosted) (Hyland, 1998).

```python
style = sc.text_features(posts, lang="es")  # posts with their own lang use it
```

The lexicons are in `sc.LEXICONS`; edit them for your study and report the
version you used.

## Claims worth checking

`claims()` returns sentences that combine at least two cues of a factual claim
about research: a source (study, según), a number, a causal verb (reduces,
provoca) or a booster (cura). Use it to select sentences for fact-checkers or
for coding with `codebooks.checkworthy()`.

!!! warning
    Lexicons and rules are transparent and stable, not validated. Compare them
    with people before reporting them as measures (see the
    [validation study](validation.md)).
