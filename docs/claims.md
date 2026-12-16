# Exaggeration and health news quality

Most exaggeration in health news is already in the press release: causal
claims from correlational studies, advice to readers, and conclusions about
people from studies in animals or cells (Sumner et al., 2014).

## How strongly does each piece claim?

```python
cs = sc.claim_strength(news)
cs["claim_level"].value_counts()
```

| Column | Meaning |
| --- | --- |
| `claim_level` | Strongest causal language: `none` < `correlational` ("se asocia", "linked to") < `hedged` ("podría reducir", "may prevent") < `causal` ("reduce", "previene", "causes") |
| `title_level` | The same, for the headline |
| `advice` | Advice to readers: "se recomienda", "deberíamos comer", "tome", "people should" |
| `animal_or_cell`, `animal_to_human` | Research in animals or cells; and conclusions about people from it |
| `relative_risk`, `absolute_risk`, `relative_only` | "Reduce un 30% el riesgo" without "3 de cada 1.000" |
| `booster`, `hedge` | "Demuestra que", "sin precedentes", "breakthrough"; "sugiere", "podría", "preliminar" |

Effect claims only count in sentences about research or health, so that
"el Gobierno reduce el gasto" is not a causal claim about science. Rules in
Spanish, English, Catalan and Portuguese.

## Compared with the release, and with the study

```python
ex = sc.exaggeration(coverage, sc.claim_strength(sc.combine(releases, news)))
ex[["stronger", "advice_added", "animal_to_human_added", "exaggerated"]].mean()

oc = sc.overclaiming(cited, sc.claim_strength(news), sc.study_practices(cited))
oc["causal_from_observational"].mean()
```

`exaggeration()` tells, per release and piece, whether the piece claims more
strongly, adds advice or turns mice into people. `overclaiming()` compares
the piece with the design of the study (observational studies told as
causal; animal studies told as about people).

To follow claims along the chain, join `claim_strength()` to the mentions
and name the columns: `sc.chain_mentions(coverage, table, aspects=["advice", "booster"])`.

## Health news criteria

```python
hn = sc.health_news_criteria(news, coverage=copied)
hn["share_met"].describe()
```

By rules, per piece: `costs`, `benefits_quantified`, `harms`,
`evidence_quality`, `independent_sources`, `conflicts`, `alternatives`,
`availability` and `beyond_release`, the criteria of HealthNewsReview.org and
Media Doctor. Disease mongering and true novelty need judgement: code them
with people or a model and `sc.codebooks.health_news()`.

Rules find words, not meaning. Validate them with people before reporting:
see [Observatory and validation](observatory.md).
