"""Text of science communication: style, certainty and claims to check.

:func:`text_features` measures what can be counted reliably: length,
readability, questions, numbers, emoji, hashtags, mentions, links, first and
second person, and the balance of *hedges* (may, sugiere, podría) and
*boosters* (proves, breakthrough, revolucionario), the classic markers of how
much certainty a text claims (Hyland, 1998). :func:`claims` finds sentences
that look like factual claims about research worth checking (check-worthiness:
a study or source cited, a number, a causal verb). Both are rules, transparent
and the same every time; use them as features or to select units, and
validate them against people (``scicomm.evaluate``) before reporting
them as measures.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Any

import pandas as pd

from ._core.texts import readability, sentences, words

__all__ = ["LEXICONS", "claims", "text_features"]

LEXICONS: dict[str, dict[str, list[str]]] = {
    "en": {
        "hedges": [
            "may", "might", "could", "possibly", "perhaps", "suggest", "suggests", "suggested", "appear",
            "appears", "seem", "seems", "likely", "unlikely", "potentially", "preliminary", "uncertain",
            "estimate", "estimated", "approximately", "roughly", "probably", "indicate", "indicates", "early",
        ],
        "boosters": [
            "clearly", "definitely", "prove", "proves", "proven", "certainly", "undoubtedly", "always", "never",
            "breakthrough", "miracle", "cure", "cures", "revolutionary", "groundbreaking", "shocking",
            "game-changer", "unprecedented", "huge", "must", "guaranteed", "100%",
        ],
        "research": [
            "study", "studies", "research", "researchers", "scientists", "scientist", "paper", "trial",
            "survey", "data", "evidence", "published", "journal", "university", "experts", "according",
            "analysis", "review", "meta-analysis", "preprint",
        ],
        "causal": [
            "causes", "cause", "caused", "reduces", "reduce", "increases", "increase", "prevents", "prevent",
            "cures", "linked", "leads", "boosts", "lowers", "raises", "triggers", "protects", "kills",
            "improves", "worsens", "doubles", "halves",
        ],
        "first_person": ["i", "me", "my", "we", "our", "us"],
        "second_person": ["you", "your", "yours"],
    },
    "es": {
        "hedges": [
            "puede", "pueden", "podría", "podrían", "posiblemente", "quizá", "quizás", "sugiere", "sugieren",
            "parece", "parecen", "probablemente", "potencialmente", "preliminar", "preliminares", "incierto",
            "estimado", "estimada", "aproximadamente", "indica", "indican", "apunta", "apuntan",
        ],
        "boosters": [
            "claramente", "demuestra", "demuestran", "demostrado", "siempre", "nunca", "indudablemente",
            "revolucionario", "revolucionaria", "milagro", "milagroso", "cura", "histórico", "increíble",
            "impactante", "sin precedentes", "definitivamente", "garantizado", "100%",
        ],
        "research": [
            "estudio", "estudios", "investigación", "investigadores", "investigadoras", "científicos",
            "científicas", "artículo", "ensayo", "encuesta", "datos", "evidencia", "publicado", "publicada",
            "revista", "universidad", "expertos", "según", "análisis", "revisión", "metaanálisis", "preprint",
        ],
        "causal": [
            "provoca", "provocan", "causa", "causan", "reduce", "reducen", "aumenta", "aumentan", "previene",
            "previenen", "cura", "curan", "relacionado", "relacionada", "vinculado", "duplica", "triplica",
            "mejora", "empeora", "protege", "mata", "dispara", "disminuye",
        ],
        "first_person": ["yo", "me", "mi", "mis", "nosotros", "nosotras", "nuestro", "nuestra", "nos"],
        "second_person": ["tú", "tu", "tus", "usted", "vosotros", "te", "ti"],
    },
}  # fmt: skip

_EMOJI = re.compile(
    "[\U0001f300-\U0001faff\U00002600-\U000027bf\U0001f000-\U0001f2ff\U0001f900-\U0001f9ff\U00002190-\U000021ff]"
)
_NUMBER = re.compile(r"(?<![\w.])\d+(?:[.,]\d+)?\s?(?:%|percent|por ciento|x\b)?", re.IGNORECASE)
_PERCENT = re.compile(r"\d\s?(?:%|percent|por ciento)", re.IGNORECASE)
_MENTION = re.compile(r"(?<![\w@])@[\w.\-]+")
_HASHTAG = re.compile(r"(?<![\w#])#\w+")
_URL = re.compile(r"https?://\S+")


def _count(tokens: list[str], text_lower: str, items: Sequence[str]) -> int:
    single = {w for w in items if " " not in w and not w.endswith("%")}
    n = sum(1 for t in tokens if t in single)
    for phrase in (w for w in items if " " in w or w.endswith("%")):
        n += text_lower.count(phrase)
    return n


def _lang_of(value: Any, default: str) -> str:
    if isinstance(value, str) and value[:2].lower() in LEXICONS:
        return value[:2].lower()
    return default


def text_features(posts: pd.DataFrame, *, text: str = "text", lang: str = "en") -> pd.DataFrame:
    """Countable features of the text of each post.

    Parameters
    ----------
    posts
        A table with ``unit_id`` and ``text``.
    text
        Column with the text.
    lang
        ``"en"`` or ``"es"``: the default language, used when the post has no
        ``lang`` of its own among those.

    Returns
    -------
    pandas.DataFrame
        ``unit_id``, ``lang_used``, ``chars``, ``words``, ``sentences``,
        ``readability`` (Flesch or Fernández Huerta), ``questions``,
        ``exclamations``, ``numbers``, ``percentages``, ``emoji``,
        ``hashtags``, ``mentions``, ``urls``, ``hedges``, ``boosters``,
        ``research_terms``, ``causal_terms``, ``first_person``,
        ``second_person`` (counts), and ``certainty``: (boosters - hedges) /
        (boosters + hedges), from -1 (all hedged) to 1 (all boosted).

    """
    rows = []
    langs = posts["lang"] if "lang" in posts else pd.Series([None] * len(posts), index=posts.index)
    for (_, r), lg_raw in zip(posts.iterrows(), langs, strict=True):
        t = r.get(text)
        t = t if isinstance(t, str) else ""
        lg = _lang_of(lg_raw, lang)
        lex = LEXICONS[lg]
        clean = _URL.sub(" ", t)
        toks = words(clean)
        low = clean.lower()
        h, b = _count(toks, low, lex["hedges"]), _count(toks, low, lex["boosters"])
        rd = readability([clean], lang=lg).iloc[0]
        rows.append(
            {
                "unit_id": r.get("unit_id"),
                "lang_used": lg,
                "chars": len(t),
                "words": len(toks),
                "sentences": len(sentences(clean)),
                "readability": rd["readability"],
                "questions": t.count("?") + t.count("¿") - min(t.count("?"), t.count("¿")),
                "exclamations": t.count("!"),
                "numbers": len(_NUMBER.findall(clean)),
                "percentages": len(_PERCENT.findall(clean)),
                "emoji": len(_EMOJI.findall(t)),
                "hashtags": len(_HASHTAG.findall(t)),
                "mentions": len(_MENTION.findall(t)),
                "urls": len(_URL.findall(t)),
                "hedges": h,
                "boosters": b,
                "research_terms": _count(toks, low, lex["research"]),
                "causal_terms": _count(toks, low, lex["causal"]),
                "first_person": _count(toks, low, lex["first_person"]),
                "second_person": _count(toks, low, lex["second_person"]),
                "certainty": round((b - h) / (b + h), 3) if b + h else None,
            }
        )
    if not rows:
        return pd.DataFrame(
            columns=[
                "unit_id",
                "lang_used",
                "chars",
                "words",
                "sentences",
                "readability",
                "questions",
                "exclamations",
                "numbers",
                "percentages",
                "emoji",
                "hashtags",
                "mentions",
                "urls",
                "hedges",
                "boosters",
                "research_terms",
                "causal_terms",
                "first_person",
                "second_person",
                "certainty",
            ]
        )
    return pd.DataFrame(rows)


def claims(posts: pd.DataFrame, *, text: str = "text", lang: str = "en", min_score: int = 2) -> pd.DataFrame:
    """Sentences that look like claims about research worth checking.

    Each sentence scores one point for each kind of cue it has: a research
    source (study, scientists, según), a number or percentage, a causal or
    effect verb (reduces, provoca), and a booster (proves, cura). Sentences with
    at least ``min_score`` are returned, to be checked by people or coded
    with a model (``codebooks.checkworthy()``).

    Returns
    -------
    pandas.DataFrame
        ``unit_id``, ``sentence_no``, ``sentence``, ``cues`` (the kinds found)
        and ``score``.

    """
    rows = []
    langs = posts["lang"] if "lang" in posts else pd.Series([None] * len(posts), index=posts.index)
    for (_, r), lg_raw in zip(posts.iterrows(), langs, strict=True):
        t = r.get(text)
        if not isinstance(t, str):
            continue
        lex = LEXICONS[_lang_of(lg_raw, lang)]
        for i, s in enumerate(sentences(_URL.sub(" ", t)), start=1):
            toks = words(s)
            low = s.lower()
            cues = []
            if _count(toks, low, lex["research"]):
                cues.append("source")
            if _NUMBER.search(s):
                cues.append("number")
            if _count(toks, low, lex["causal"]):
                cues.append("causal")
            if _count(toks, low, lex["boosters"]):
                cues.append("booster")
            if len(cues) >= min_score:
                rows.append(
                    {
                        "unit_id": r.get("unit_id"),
                        "sentence_no": i,
                        "sentence": s,
                        "cues": " ".join(cues),
                        "score": len(cues),
                    }
                )
    return pd.DataFrame(rows, columns=["unit_id", "sentence_no", "sentence", "cues", "score"])
