"""scicomm: science communication on social media and the web, with people and language models.

Posts from YouTube, Bluesky and the research exports of TikTok, Meta, X and
Reddit in one table; the research each post points to (DOIs, preprints,
journals); text features, certainty and claims worth checking; ready-made
codebooks (frames, claims, communicators, sentiment, visual science) for
people and models; frames and transcripts of videos; engagement and
comparisons. Coding, reliability, and the evaluation of models against people
are built in (``scicomm._core``).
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
from .links import extract_dois, scholarly_domain, science_links
from .media import frames, media_table, transcribe
from .schema import COLUMNS, combine, conform, pseudonymise
from .sources import (
    PRESETS,
    bluesky_author,
    bluesky_login,
    bluesky_search,
    bluesky_thread,
    read_posts,
    youtube_comments,
    youtube_search,
    youtube_videos,
)
from .text import LEXICONS, claims, text_features

__all__ = [
    "COLUMNS",
    "LEXICONS",
    "OLLAMA",
    "PRESETS",
    "Codebook",
    "__version__",
    "bluesky_author",
    "bluesky_login",
    "bluesky_search",
    "bluesky_thread",
    "claims",
    "claude_asker",
    "cliffs_delta",
    "code_images",
    "code_texts",
    "codebook",
    "codebooks",
    "coding_sheet",
    "combine",
    "compare",
    "compare_coders",
    "configure",
    "conform",
    "duplicates",
    "engagement",
    "evaluate",
    "extract_dois",
    "features",
    "frames",
    "krippendorff_alpha",
    "label_studio",
    "media_table",
    "near_duplicates",
    "openai_asker",
    "over_time",
    "pseudonymise",
    "read_codes",
    "read_posts",
    "readability",
    "reliability",
    "scholarly_domain",
    "science_links",
    "stability",
    "text_features",
    "transcribe",
    "vis",
    "youtube_comments",
    "youtube_search",
    "youtube_videos",
]
