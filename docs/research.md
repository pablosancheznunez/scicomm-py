# Style, claims and fact-checks

`science_links(posts)` marks the posts that point to research; what that
research is, and whether it still stands, is in
[The research posts cite](cited.md).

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

## Published fact-checks

```python
checked = sc.match_claims(sc.claims(posts, lang="es"), language="es")
sc.fact_checks("vacunas autismo", language="es", publisher="maldita.es")
```

Google's Fact Check Tools gathers the verdicts that fact-checkers publish
(Maldita, Newtral, EFE Verifica, AFP, PolitiFact...). It needs a free key
(Google Cloud, enable *Fact Check Tools API*) in `FACTCHECK_API_KEY`. A match
means a similar claim was checked: read the review before coding a post as
repeating it.

!!! warning
    Lexicons and rules are transparent and stable, not validated. Compare them
    with people before reporting them as measures (see the
    [validation study](validation.md)).
