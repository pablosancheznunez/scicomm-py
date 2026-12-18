"""The content analysis core of scicomm: coding, reliability, image and text measures, network access.

It is the same code as the standalone package contentcoding, included here so
that scicomm installs on its own.
"""

from . import http
from .coding import (
    OLLAMA,
    Asker,
    Codebook,
    Variable,
    asker_for,
    claude_asker,
    code_clip,
    code_images,
    code_model,
    code_texts,
    codebook,
    coding_sheet,
    compare_coders,
    default_model,
    estimate,
    evaluate,
    krippendorff_alpha,
    label_studio,
    openai_asker,
    parse_answer,
    read_codes,
    reliability,
    stability,
)
from .dedup import dhash, duplicates, hash_hex
from .embeddings import Embeddings, embed
from .http import configure
from .images import ImageAccessWarning, image_inputs, read_image
from .texts import near_duplicates, readability, sentences, shingles, words
from .visual import features, photo, qc, vis

__all__ = [
    "OLLAMA",
    "Asker",
    "Codebook",
    "Embeddings",
    "ImageAccessWarning",
    "Variable",
    "asker_for",
    "claude_asker",
    "code_clip",
    "code_images",
    "code_model",
    "code_texts",
    "codebook",
    "coding_sheet",
    "compare_coders",
    "configure",
    "default_model",
    "dhash",
    "duplicates",
    "embed",
    "estimate",
    "evaluate",
    "features",
    "hash_hex",
    "http",
    "image_inputs",
    "krippendorff_alpha",
    "label_studio",
    "near_duplicates",
    "openai_asker",
    "parse_answer",
    "photo",
    "qc",
    "read_codes",
    "read_image",
    "readability",
    "reliability",
    "sentences",
    "shingles",
    "stability",
    "vis",
    "words",
]
