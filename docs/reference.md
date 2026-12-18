# Reference

## Posts

::: scicomm.schema
    options:
      members: [COLUMNS, conform, combine, pseudonymise]

::: scicomm.sources
    options:
      members: [youtube_search, youtube_videos, youtube_comments, bluesky_login, bluesky_search, bluesky_author, bluesky_thread, mastodon_hashtag, mastodon_account, mastodon_search, read_posts, PRESETS]

## News

::: scicomm.news
    options:
      members: [news_feeds, read_feed, gdelt_news, google_news, read_articles, article_text, collect_news, load_news, outlets, FEEDS]

## Press releases and the chain to the news

::: scicomm.pressreleases
    options:
      members: [eurekalert, press_office_releases, release_details, doi_from_title, PRESS_OFFICES]

::: scicomm.chain
    options:
      members: [release_coverage, churnalism, text_reuse, translated_reuse, chain_mentions, chain_summary, timeline]

## Exaggeration and health news

::: scicomm.exaggeration
    options:
      members: [claim_strength, exaggeration, overclaiming, health_news_criteria, CLAIM_LEVELS]

## Retractions and citations

::: scicomm.impact
    options:
      members: [retraction_status, after_retraction, citation_trajectory, attention_and_citations]

## Gender, institutions and regions

::: scicomm.equity
    options:
      members: [speaker_gender, gender_balance, named_institutions, research_origin, REGIONS]

## Images of the news

::: scicomm.pictures
    options:
      members: [article_images, images_from_html, code_news_images]

## Observatory, open dataset and validation

::: scicomm.observatory
    options:
      members: [code_corpus, observatory, open_dataset, validation_kit, rule_accuracy, claims_as_codes]

## Who speaks

::: scicomm.voices
    options:
      members: [quotes, voices, VOICE_KINDS]

## Corrections

::: scicomm.revisions
    options:
      members: [revisit, revisit_corpus, CORRECTION_NOTES]

## Podcasts, Telegram and Wikipedia

::: scicomm.channels
    options:
      members: [podcast_episodes, download_episodes, telegram_channel, wikipedia_citations, wikipedia_pageviews]

## Report and manifest

::: scicomm.report
    options:
      members: [report, manifest]

## The research posts cite

::: scicomm.links
    options:
      members: [science_links, extract_dois, expand_links, scholarly_domain]

::: scicomm.research
    options:
      members: [cited_research, diffusion, papers, paper_updates]

::: scicomm.fidelity
    options:
      members: [code_fidelity, fidelity_pairs]

## Reproducibility and open science

::: scicomm.reproducibility
    options:
      members: [reproducibility_mentions, reproducibility_profile, transparency, study_practices, availability, replications, reproducibility_gap, gap_summary, validation_sample, rules_as_codes, MENTIONS, TRANSPARENCY_ITEMS]

## Institutions and funders

::: scicomm.institutions
    options:
      members: [INSTITUTIONS, institution_posts, funded_works, funded_by]

## Style, claims and fact-checks

::: scicomm.text
    options:
      members: [text_features, claims, LEXICONS]

::: scicomm.factcheck
    options:
      members: [fact_checks, match_claims]

## Language processing

::: scicomm.nlp
    options:
      members: [embed_texts, TextEmbeddings, topics, semantic_search, claim_support, extract, st_encoder, ollama_encoder, tfidf_encoder]

## Models as assistants

::: scicomm.assist
    options:
      members: [suggest_codebook, review_queue]

## Codebooks

::: scicomm.codebooks

## Coding, reliability and evaluation

::: scicomm._core.coding
    options:
      members: [codebook, Codebook, coding_sheet, label_studio, read_codes, code_texts, code_images, code_clip, estimate, default_model, asker_for, claude_asker, openai_asker, reliability, compare_coders, evaluate, stability, krippendorff_alpha]

## Images and video

::: scicomm.media
    options:
      members: [media_table, frames, transcribe, contact_sheet, code_video]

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

::: scicomm.catalogs
    options:
      members: [update_catalogs, catalog_info, reset_catalogs, read_catalog, catalog_entries, data_dir, CATALOGS]

::: scicomm._core.http
    options:
      members: [configure, get, get_json, use_transport]
