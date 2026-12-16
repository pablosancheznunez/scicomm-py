# Engagement and comparisons

```python
eng = sc.engagement(posts)  # interactions, per 1,000 views, per 1,000 followers, percentile within platform
sc.over_time(posts, freq="MS", by="platform")
table = eng.merge(sc.science_links(posts), on="unit_id")
sc.compare(table, "percentile", by="cites_research")
```

Platforms count differently: compare percentiles across platforms, not raw
counts. `compare()` gives medians, means and Cliff's delta against a reference
group, read as negligible (< 0.147), small (< 0.33), medium (< 0.474) or large
(Romano et al., 2006).
