# Collecting posts

Every source returns the same table (`sc.COLUMNS`): one row per post, with
`unit_id` (`platform:id`), author, time, title and text, counts (views,
likes, shares, replies, quotes), media, links, hashtags, the query that found
it, when it was retrieved and the platform's original record
(`source_record`). `sc.combine()` joins tables and drops repeated posts.

## YouTube

The [YouTube Data API v3](https://developers.google.com/youtube/v3) needs a
free key: create a project in Google Cloud Console, enable *YouTube Data API
v3* and create an API key under *Credentials*. Keep it in an environment
variable rather than in your scripts:

```powershell
[Environment]::SetEnvironmentVariable("YOUTUBE_API_KEY", "<your key>", "User")
```

```python
videos = sc.youtube_search(
    "cambio climático", language="es", region="ES", published_after="2025-01-01", max_results=300
)
comments = sc.youtube_comments(videos["post_id"].head(20), max_per_video=200)
```

A search costs 100 units of the daily quota of 10,000; details cost 1 unit per
50 videos. Searches are ranked by YouTube and change over time: they are
samples, not censuses.

## Bluesky

Author feeds and threads are open; search needs a session with an *app
password* (Settings → Privacy and security → App passwords), never your
account password:

```python
sc.bluesky_login()  # BLUESKY_HANDLE and BLUESKY_APP_PASSWORD
posts = sc.bluesky_search("vacunas", lang="es", since="2025-01-01", max_results=1000)
feed = sc.bluesky_author("agenciasinc.es")  # no session needed
thread = sc.bluesky_thread(posts.loc[0, "post_id"])
```

## Mastodon

Hashtag timelines and account posts are open; each instance only knows the
posts that reached it, so record the instance you used.

```python
tag = sc.mastodon_hashtag("science", instance="fediscience.org", since="2025-01-01")
acct = sc.mastodon_account("ec_euclid", instance="mastodon.social")
found = sc.mastodon_search("vacunas", instance="mastodon.social")  # needs MASTODON_TOKEN
```

## Short links

Outlets post `go.nature.com`, `bit.ly` or `buff.ly` links, which hide the
research they point to. `sc.expand_links(posts)` follows them (one request a
second per host) and keeps the originals in `links_short`.

## Exports of research tools

TikTok (Research API), Meta (Content Library: Instagram and Facebook), X and
Reddit give research access by application. Export what they let you, then:

```python
tiktok = sc.read_posts("tiktok_export.json", preset="tiktok", query="#ciencia")
insta = sc.read_posts("content_library.csv", preset="meta_instagram")
other = sc.read_posts("posts.csv", platform="web", columns={"body": "text", "date": "created_at"})
```

`sc.PRESETS` shows each mapping; `columns=` adds or overrides fields (nested
JSON fields with dots). Unmapped columns stay in `source_record`.
