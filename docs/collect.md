# Collecting posts

Every source returns the same table (`sc.COLUMNS`): one row per post, with
`unit_id` (`platform:id`), author, time, title and text, counts (views,
likes, shares, replies, quotes), media, links, hashtags, the query that found
it, when it was retrieved and the platform's original record
(`source_record`). `sc.combine()` joins tables and drops repeated posts.

No source needs an account or a key.

## News and press releases

```python
news = sc.news_feeds(["sinc", "guardian_science"])  # feeds of outlets and agencies
world = sc.gdelt_news("vaccine", timespan="7d")
heads = sc.google_news("vacunas", lang="es", country="ES")
```

See [News](news.md) for every feed, and the press releases of EurekAlert and
press offices.

## Bluesky

```python
posts = sc.bluesky_search("vacunas", lang="es", since="2025-01-01")
feed = sc.bluesky_author("agenciasinc.es", max_results=1000)
thread = sc.bluesky_thread(posts.loc[0, "post_id"])
```

A search gives 100 posts at most, the latest or, with `sort="top"`, the most
popular: that is what Bluesky shows to those who have not signed in. They are
a sample, not a census. Accounts and threads have no such limit.

## Mastodon

Each instance only knows the
posts that reached it, so record the instance you used.

```python
tag = sc.mastodon_hashtag("science", instance="fediscience.org", since="2025-01-01")
acct = sc.mastodon_account("ec_euclid", instance="mastodon.social")
```

## Short links

Outlets post `go.nature.com`, `bit.ly` or `buff.ly` links, which hide the
research they point to. `sc.expand_links(posts)` follows them (one request a
second per host) and keeps the originals in `links_short`.

## Exports of research tools

TikTok (Research API), Meta (Content Library: Instagram and Facebook), X and
Reddit give research access by application. Export what they let you, then:

```python
videos = sc.read_posts("videos.csv", platform="youtube", columns={"video": "post_id", "date": "created_at"})
tiktok = sc.read_posts("tiktok_export.json", preset="tiktok", query="#ciencia")
insta = sc.read_posts("content_library.csv", preset="meta_instagram")
other = sc.read_posts("posts.csv", platform="web", columns={"body": "text", "date": "created_at"})
```

`sc.PRESETS` shows each mapping; `columns=` adds or overrides fields (nested
JSON fields with dots). Unmapped columns stay in `source_record`.
