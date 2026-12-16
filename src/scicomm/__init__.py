"""scicomm: science communication on social media and the web, with people and language models.

Posts from YouTube, Bluesky, Mastodon and the research exports of TikTok,
Meta, X and Reddit in one table; the research each post points to, looked up
in OpenAlex and Crossref (retractions, corrections, time to diffusion); how
faithfully posts report it; text features, certainty, claims worth checking
and published fact-checks; ready-made codebooks for people and models; whole
videos coded from frames and speech; engagement and comparisons. Coding,
reliability, the evaluation of models against people, and models as
assistants (draft codebooks, review queues) are built in.
"""

from . import codebooks
from ._core.coding import (
    OLLAMA,
    Codebook,
    claude_asker,
    code_images,
    code_texts,
    codebook,
    coding_sheet,
    compare_coders,
    estimate,
    evaluate,
    krippendorff_alpha,
    label_studio,
    openai_asker,
    read_codes,
    reliability,
    stability,
)
from ._core.dedup import duplicates
from ._core.http import configure
from ._core.texts import near_duplicates, readability
from ._core.visual import features, vis
from ._version import __version__
from .analysis import cliffs_delta, compare, engagement, over_time
from .assist import review_queue, suggest_codebook
from .factcheck import fact_checks, match_claims
from .fidelity import code_fidelity, fidelity_pairs
from .institutions import INSTITUTIONS, funded_by, funded_works, institution_posts
from .links import expand_links, extract_dois, scholarly_domain, science_links
from .media import code_video, contact_sheet, frames, media_table, transcribe
from .nlp import (
    TextEmbeddings,
    claim_support,
    embed_texts,
    extract,
    ollama_encoder,
    semantic_search,
    st_encoder,
    tfidf_encoder,
    topics,
)
from .research import cited_research, diffusion, paper_updates, papers
from .schema import COLUMNS, combine, conform, pseudonymise
from .sources import (
    PRESETS,
    bluesky_author,
    bluesky_login,
    bluesky_search,
    bluesky_thread,
    mastodon_account,
    mastodon_hashtag,
    mastodon_search,
    read_posts,
    youtube_comments,
    youtube_search,
    youtube_videos,
)
from .text import LEXICONS, claims, text_features

__all__ = [
    "COLUMNS",
    "INSTITUTIONS",
    "LEXICONS",
    "OLLAMA",
    "PRESETS",
    "Codebook",
    "TextEmbeddings",
    "__version__",
    "bluesky_author",
    "bluesky_login",
    "bluesky_search",
    "bluesky_thread",
    "cited_research",
    "claim_support",
    "claims",
    "claude_asker",
    "cliffs_delta",
    "code_fidelity",
    "code_images",
    "code_texts",
    "code_video",
    "codebook",
    "codebooks",
    "coding_sheet",
    "combine",
    "compare",
    "compare_coders",
    "configure",
    "conform",
    "contact_sheet",
    "diffusion",
    "duplicates",
    "embed_texts",
    "engagement",
    "estimate",
    "evaluate",
    "expand_links",
    "extract",
    "extract_dois",
    "fact_checks",
    "features",
    "fidelity_pairs",
    "frames",
    "funded_by",
    "funded_works",
    "institution_posts",
    "krippendorff_alpha",
    "label_studio",
    "mastodon_account",
    "mastodon_hashtag",
    "mastodon_search",
    "match_claims",
    "media_table",
    "near_duplicates",
    "ollama_encoder",
    "openai_asker",
    "over_time",
    "paper_updates",
    "papers",
    "pseudonymise",
    "read_codes",
    "read_posts",
    "readability",
    "reliability",
    "review_queue",
    "scholarly_domain",
    "science_links",
    "semantic_search",
    "st_encoder",
    "stability",
    "suggest_codebook",
    "text_features",
    "tfidf_encoder",
    "topics",
    "transcribe",
    "vis",
    "youtube_comments",
    "youtube_search",
    "youtube_videos",
]
