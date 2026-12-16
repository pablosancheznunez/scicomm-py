# Reference

## Posts

::: scicomm.schema
    options:
      members: [COLUMNS, conform, combine, pseudonymise]

::: scicomm.sources
    options:
      members: [youtube_search, youtube_videos, youtube_comments, bluesky_login, bluesky_search, bluesky_author, bluesky_thread, read_posts, PRESETS]

## Research, style and claims

::: scicomm.links
    options:
      members: [science_links, extract_dois, scholarly_domain]

::: scicomm.text
    options:
      members: [text_features, claims, LEXICONS]

## Codebooks

::: scicomm.codebooks

## Coding, reliability and evaluation

::: scicomm._core.coding
    options:
      members: [codebook, Codebook, coding_sheet, label_studio, read_codes, code_texts, code_images, code_clip, claude_asker, openai_asker, reliability, compare_coders, evaluate, stability, krippendorff_alpha]

## Images and video

::: scicomm.media
    options:
      members: [media_table, frames, transcribe]

::: scicomm._core.visual
    options:
      members: [features, vis, qc]

::: scicomm._core.dedup
    options:
      members: [duplicates]

## Texts

::: scicomm._core.texts
    options:
      members: [readability, near_duplicates]

## Analysis

::: scicomm.analysis
    options:
      members: [engagement, over_time, compare, cliffs_delta]

## Network

::: scicomm._core.http
    options:
      members: [configure, get, get_json, use_transport]
