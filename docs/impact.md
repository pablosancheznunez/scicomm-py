# Retractions and citations

## Retracted science in the news

```python
status = sc.retraction_status(cited["doi"])  # Crossref, with Retraction Watch
late = sc.after_retraction(cited, status)
late[late["after"]]["says_retracted"].mean()  # do pieces after the retraction say so?
```

`retraction_status()` gives, per DOI, whether the work was retracted
(and when), corrected or received an expression of concern.
`after_retraction()` lists the pieces that cite a retracted study, how many
days after the retraction they appeared and whether they say it was
retracted.

## Does attention go with citations?

```python
traj = sc.citation_trajectory(cited["doi"])  # OpenAlex, citations by year
att = sc.attention_and_citations(cited, traj, years=2)
att.attrs["spearman"]
```

Per work: releases, news and posts that mention it, and its citations in its
first years. The rank correlations are descriptive: studies that get covered
differ from others in journal, field and topic. Compare like with like
(same journal and year) before drawing conclusions, and see
[Podcasts, Telegram and Wikipedia](channels.md) for reach beyond the news.
