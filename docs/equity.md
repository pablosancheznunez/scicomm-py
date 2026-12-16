# Who is visible: gender, institutions, regions and countries

## Gender of sources

```python
q = sc.speaker_gender(sc.quotes(news))
sc.gender_balance(q, news)  # by outlet
sc.gender_balance(q, by=None)  # overall
```

In Spanish, Catalan, Galician and Portuguese, the words that describe a
source carry grammatical gender ("investigadora", "la catedrática", "primer
autor"). `speaker_gender()` reads it, and then a list of first names you give
(`names={"Alex": "male"}`, for example from the INE's statistics of names).
No name is sent to any service. Grammatical gender is a cue, not an
identity: report it as "described as a woman/man" and check a sample.

## Institutions and regions

```python
inst = sc.named_institutions(news)
inst[inst["spanish"]].groupby("region")["unit_id"].nunique()
```

Universities, the CSIC and its centres, hospitals and research centres named
in each piece; Spanish ones are placed in their autonomous community (add
places to `sc.REGIONS`).

## Spanish science or foreign science?

```python
works = sc.research_origin(sc.papers(cited["doi"]), country="ES")
works[["domestic", "domestic_only", "international", "foreign_only"]].mean()
```

## Countries and languages

```python
news = sc.feed_origin(news)  # country, language and kind of each feed
sc.reproducibility_profile(news, m, by="country")
```

`FEEDS` includes outlets from Spain (also in Catalan, Galician and Basque),
Portugal, Argentina, Chile, Mexico, Brazil, the United Kingdom, the United
States, France, Germany, Austria and Italy.
