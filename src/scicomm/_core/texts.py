# Copied from contentcoding by its tools/sync.py: edit it there, not here.
"""Text measures: readability and near duplicates.

Readability in English (Flesch reading ease) and Spanish (Fernández Huerta),
and near-duplicate texts by word shingles: the same text posted twice, an
abstract reused with a few words changed.
"""

from __future__ import annotations

import re
import unicodedata
from collections import defaultdict
from collections.abc import Iterable, Sequence
from itertools import combinations
from typing import Any

import numpy as np
import pandas as pd

__all__ = ["near_duplicates", "readability", "sentences", "shingles", "syllables", "words"]

_WORD = re.compile(r"[^\W\d_]+(?:[-'’][^\W\d_]+)*", re.UNICODE)
_SENT = re.compile(r"(?<=[.!?…])\s+|\n{2,}")
_VOWELS = "aeiouyáéíóúàèìòùäëïöüâêîôû"


def words(text: str) -> list[str]:
    """Words of a text, in lower case (letters only; numbers and symbols are left out)."""
    return [w.lower() for w in _WORD.findall(text or "")]


def sentences(text: str) -> list[str]:
    """Sentences of a text, split at final punctuation or blank lines."""
    return [s.strip() for s in _SENT.split(text or "") if s and s.strip()]


def syllables(word: str, lang: str = "en") -> int:
    """Approximate number of syllables of a word (vowel groups, with an English silent-e rule)."""
    w = word.lower()
    groups = re.findall(f"[{_VOWELS}]+", w)
    n = len(groups)
    if lang == "en" and n > 1 and w.endswith("e") and not w.endswith(("le", "ee", "ye")):
        n -= 1
    return max(1, n)


def _readability_one(text: str, lang: str) -> dict[str, Any]:
    ws = words(text)
    ss = max(1, len(sentences(text)))
    if not ws:
        return {"words": 0, "sentences": 0, "words_per_sentence": np.nan, "syllables_per_word": np.nan,
                "readability": np.nan}  # fmt: skip
    syl = sum(syllables(w, lang) for w in ws)
    wps = len(ws) / ss
    spw = syl / len(ws)
    # Fernández Huerta (1959), per word; Flesch (1948)
    score = 206.84 - 60 * spw - 1.02 * wps if lang == "es" else 206.835 - 1.015 * wps - 84.6 * spw
    return {
        "words": len(ws),
        "sentences": ss,
        "words_per_sentence": round(wps, 2),
        "syllables_per_word": round(spw, 3),
        "readability": round(score, 1),
    }


def readability(
    x: pd.DataFrame | Sequence[str] | str, *, text: str = "text", lang: str | Sequence[str] = "en"
) -> pd.DataFrame:
    """Readability of each text: Flesch reading ease (English) or Fernández Huerta (Spanish).

    Higher is easier (roughly 0-100). Syllables are approximated by vowel
    groups, so compare texts measured the same way rather than reading the
    numbers against published grade tables.

    Parameters
    ----------
    x
        A table with ``unit_id`` and ``text``, or texts.
    text
        Text column of the table.
    lang
        ``"en"`` or ``"es"``, one for all or one per text (for instance a
        ``lang`` column).

    """
    if isinstance(x, str):
        x = [x]
    if isinstance(x, pd.DataFrame):
        ids = x["unit_id"].astype(str).tolist() if "unit_id" in x else [str(i) for i in range(len(x))]
        texts = x[text].astype(object).fillna("").astype(str).tolist()
    else:
        texts = [str(t or "") for t in x]
        ids = [str(i + 1) for i in range(len(texts))]
    langs = [lang] * len(texts) if isinstance(lang, str) else [str(v)[:2].lower() for v in lang]
    rows = [{"unit_id": i, **_readability_one(t, lg)} for i, t, lg in zip(ids, texts, langs, strict=True)]
    return pd.DataFrame(rows)


def _fold(text: str) -> str:
    t = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in t if not unicodedata.combining(c))


def shingles(text: str, k: int = 5) -> set[str]:
    """Return the set of ``k`` consecutive words of a text (accents and case removed)."""
    ws = words(_fold(text))
    if len(ws) < k:
        return {" ".join(ws)} if ws else set()
    return {" ".join(ws[i : i + k]) for i in range(len(ws) - k + 1)}


def near_duplicates(
    x: pd.DataFrame | Iterable[tuple[str, str]],
    *,
    text: str = "text",
    k: int = 5,
    threshold: float = 0.5,
    min_words: int = 20,
    max_shingle_freq: int = 50,
) -> pd.DataFrame:
    """Find pairs of texts that share a large part of their wording.

    Texts are compared by the Jaccard similarity of their sets of ``k``-word
    shingles. Only pairs that share at least one shingle are compared, so large
    corpora are feasible; shingles that occur in more than
    ``max_shingle_freq`` texts (boilerplate such as licence statements) are
    ignored.

    Parameters
    ----------
    x
        A table with ``unit_id`` and ``text``, or ``(id, text)`` pairs.
    text
        Text column of the table.
    k
        Words per shingle.
    threshold
        Minimum Jaccard similarity of a pair.
    min_words
        Texts shorter than this are left out (short texts match by chance).
    max_shingle_freq
        Shingles found in more texts than this are ignored as boilerplate.

    Returns
    -------
    pandas.DataFrame
        ``unit_id_a``, ``unit_id_b``, ``jaccard``, ``containment`` (share of
        the shorter text found in the other) and ``shared`` (shingles in common).

    """
    if isinstance(x, pd.DataFrame):
        pairs_in = list(
            zip(map(str, x["unit_id"]), x[text].astype(object).fillna("").astype(str), strict=True)
        )
    else:
        pairs_in = [(str(i), str(t or "")) for i, t in x]
    sets: dict[str, set[str]] = {}
    for uid, t in pairs_in:
        if len(words(t)) >= min_words:
            sets[uid] = shingles(t, k)
    index: dict[str, list[str]] = defaultdict(list)
    for uid, sh in sets.items():
        for s in sh:
            index[s].append(uid)
    candidates: set[tuple[str, str]] = set()
    for ids in index.values():
        if 1 < len(ids) <= max_shingle_freq:
            for a, b in combinations(sorted(set(ids)), 2):
                candidates.add((a, b))
    rows = []
    for a, b in sorted(candidates):
        sa, sb = sets[a], sets[b]
        inter = len(sa & sb)
        jac = inter / len(sa | sb)
        if jac >= threshold:
            rows.append((a, b, round(jac, 3), round(inter / min(len(sa), len(sb)), 3), inter))
    out = pd.DataFrame(rows, columns=["unit_id_a", "unit_id_b", "jaccard", "containment", "shared"])
    return out.sort_values("jaccard", ascending=False, kind="stable").reset_index(drop=True)
