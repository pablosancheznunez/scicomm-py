# Changelog

## 0.1.0 (2026-12-16)

* First version: one post table for every platform; YouTube Data API,
  Bluesky (search, author feeds, threads), and exports of TikTok's Research
  API, Meta's Content Library, X and Reddit; `pseudonymise()`;
  `science_links()`; `text_features()` and `claims()` in English and Spanish;
  codebooks for frames, science frames, check-worthy claims, communicators,
  purpose, sentiment and visual science; `media_table()`, `frames()`,
  `transcribe()`; `engagement()`, `over_time()` and `compare()`.
* Self-contained: the content analysis core (codebooks, coding by people and
  models, reliability, model evaluation, image and text measures, polite HTTP
  access) is included as `scicomm._core`.
* `validation/study.py`: a study comparing models and rules with human coders,
  from collection to the tables of a methods section.
* Documentation site, citation metadata (`CITATION.cff`, `.zenodo.json`) and
  a release workflow that publishes to PyPI through trusted publishing.
