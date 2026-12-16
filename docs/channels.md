# Podcasts, Telegram and Wikipedia

## Podcasts

```python
eps = sc.podcast_episodes("https://feeds.npr.org/510351/podcast.xml")
saved = sc.download_episodes(eps, "audio", max_episodes=5)
text = sc.transcribe(saved.loc[0, "audio_file"], language="es")  # local Whisper
```

Episodes enter the post table (`platform` `podcast`) with date, duration and
audio file; transcribe them locally and analyse them like any text.

## Images of the news

```python
im = sc.article_images(news)  # lead image and figures, captions, credits
im["source_kind"].value_counts()  # stock_or_agency, research, unknown
codes = sc.code_news_images(im)  # CLIP, zero-shot (pip install "scicomm[embeddings]")
```

Which pictures illustrate science (scientists, labs, patients, microscopy,
space, stock symbols such as glowing brains) and where they come from.

## Telegram

```python
tg = sc.telegram_channel("channel_name", max_results=500, since="2026-01-01")
```

Reads the public web preview of a channel (`t.me/s/<channel>`): messages,
dates, views and links. Health misinformation circulates there; links to
studies are found with `science_links()` as in any post. Only public
channels; respect Telegram's terms and the people in them.

## Wikipedia

```python
w = sc.wikipedia_citations(works["doi"], languages=("es", "en", "ca", "gl", "eu", "pt"))
sc.wikipedia_pageviews(w, "2026-01-01", "2026-12-31")
```

Which Wikipedia articles, in each language, cite each study, and how often
people read them (Wikimedia's open interfaces): research reaches the public
through encyclopaedias too, and for longer than through the news.
