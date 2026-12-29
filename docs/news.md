# News: newspapers, agencies and press releases

Science communication is not only social media. scicomm reads news into the
same table as posts (`platform` `news`, `kind` `article`, `author_handle` the
outlet), so links, the research cited, fidelity, reproducibility, topics and
coding work the same way.

## Four ways in

```python
news = sc.news_feeds(country="ES")  # RSS of Spanish outlets in FEEDS
world = sc.gdelt_news('"published in the journal"', lang="english", timespan="7d")
heads = sc.google_news("estudio vacunas", lang="es", country="ES")
mine = sc.read_articles(["https://..."])  # or a Media Cloud export:
mc = sc.read_posts("mediacloud.csv", preset="mediacloud")
```

| Source | What it gives | Limits |
| --- | --- | --- |
| `news_feeds()`, `read_feed(url)` | Latest articles of each outlet | Only the latest items; `gdelt_news()` reaches three months back |
| `gdelt_news()` | News worldwide, 65 languages, last three months, no key | One request every five seconds; GDELT may refuse more |
| `google_news()` | About 100 headlines per search, with their outlets | Addresses go through Google: no full texts |
| `read_articles()` | Any list of addresses (archives, MyNews, Factiva, Nexis, Media Cloud) | Your access rights |

`FEEDS` lists feeds checked in December 2026, with `kind`, `country` and
`lang`, to select them (`sc.news_feeds(kind="agency")`):

| Kind | Feeds |
| --- | --- |
| Agencies | SINC (news, health, science, earth, technology), Europa Press Infosalus |
| Expert briefings | Science Media Centre España |
| Newspapers | El País, El Mundo, ABC, La Vanguardia, 20minutos, elDiario.es, Infobae, Clarín, The Guardian, The New York Times, The Washington Post, Le Monde, Der Spiegel, la Repubblica |
| Broadcasters | BBC News, BBC Mundo, NPR |
| Magazines | Muy Interesante, Xataka, Hipertextual, New Scientist, Science News, Scientific American, Quanta, Live Science |
| Journals' news | Nature, Science |
| Press releases | ScienceDaily, Phys.org, Medical Xpress |
| Others | The Conversation España, STAT |

Add any other with `sc.read_feed(url, source="name")`.

## Full texts

```python
news = sc.article_text(news)  # body, links in it, title and date from the page
news["fetched"].mean()
```

`article_text()` keeps the paragraphs of the article (not menus or footers)
and the links in its body, where news cites the study. Many outlets publish
the whole text as structured data (schema.org `articleBody`), which is read
first; `pip install trafilatura` improves the rest. Some outlets refuse
automated access (El País answered 403 in December 2026) or keep texts behind
a paywall: those keep the feed's summary. scicomm does not get around either;
use the outlet's archive, a press database or GDELT for them.

`sc.outlets(news)` counts articles per outlet, with its kind and country.

## Do outlets correct their articles?

```python
checks = sc.revisit_corpus("corpus", older_than_days=30)
checks[checks["changed"]][["url", "similarity", "added", "removed", "correction_note"]]
```

`revisit()` reads articles again and compares them with the text collected
before: whether they changed, how much, which sentences were added or removed,
whether a correction or update note appeared, and whether the article was
taken down. Run it weeks later, and after a study is retracted or fails to
replicate, to see whether coverage followed. Each run is kept
(`revisions-*.jsonl.gz`).

## Nothing is stored unless you ask

scicomm asks the sources when you need them and keeps the answers in memory
until Python closes: nothing is left on the computer or in any cloud. `gdelt_news()`
searches the news of the last three months, so most questions need no
collection of your own. For older news, use the outlet's archive or a press
database.

Only if a study needs its own copy, `collect_news()` adds to a folder you
choose the articles not yet in it, with their texts:

```python
new = sc.collect_news("corpus", country="ES", gdelt=['"publicado en la revista"'])
corpus = sc.load_news("corpus")
```

`collect_log.csv` shows, per run and outlet, the articles found and new: a
feed that stops giving new articles has probably moved.

!!! note "Terms of use"
    Keep full texts for analysis; share addresses, identifiers and measures
    rather than texts.
