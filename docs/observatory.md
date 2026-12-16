# Observatory, open dataset and validation

## A standing observatory

```python
tables = sc.observatory("corpus")  # a folder of collect_news()
```

Codes every piece of the corpus with every rule of scicomm (reproducibility,
claims, health criteria, voices and gender, institutions) and writes, in
`corpus/observatory/`: `codes.csv.gz` (one row per piece, no text),
indicators by month, outlet and country, a self-contained `report.html` and a
`manifest.json`. The example script rebuilds it after each daily collection:

```
python examples/collect_news.py corpus --report
```

## An open dataset

```python
sc.open_dataset("corpus", "dataset")
```

Writes the codes and identifiers, never the texts, with the meaning of every
column, a manifest and a README: ready to deposit in Zenodo. Others rebuild
the texts from the URLs. Check the outlets' terms first.

## Validation with people

Rules must be validated before their results are reported.

```python
kit = sc.validation_kit(news, "validation", n=200, coders=["ana", "luis"])
# ana and luis fill validation/sheet_ana.csv and sheet_luis.csv
acc = sc.rule_accuracy("validation")
acc["agreement"]  # between people (Krippendorff's alpha)
acc["accuracy"]  # the rules against the people's majority
```

The sample oversamples rare mentions (replication, open data,
preregistration) and keeps sampling weights to estimate prevalences in the
whole corpus. Each coder gets their own sheet, in their own order, with the
codebooks of reproducibility and claims beside it; the rules' answers are
kept apart (`rules.csv`) so that people do not see them. Report the
agreement between people and the accuracy of each rule with your results.
