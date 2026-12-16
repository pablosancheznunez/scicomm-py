"""Language processing for science communication: embeddings, topics, search, support and extraction.

* **Embeddings** place texts where meaning is distance. Three encoders:
  :func:`st_encoder` (sentence-transformers; multilingual models such as
  ``intfloat/multilingual-e5-base`` put Spanish and English posts in one
  space), :func:`ollama_encoder` (an embedding model served locally, e.g.
  ``nomic-embed-text`` or ``bge-m3``: nothing leaves the computer) and
  :func:`tfidf_encoder` (no dependencies, lexical rather than semantic; for
  quick looks and tests).
* :func:`topics` groups posts by meaning and describes each group with its
  most distinctive words (class-based TF-IDF, as in BERTopic) and, if a model
  is given, a short label written by it.
* :func:`semantic_search` finds the posts closest in meaning to a question.
* :func:`claim_support` compares each sentence of a post with the abstract of
  the work it cites: sentences that no part of the abstract resembles are
  candidates for claims the study does not make. It is a screening signal
  for :func:`scicomm.code_fidelity`, not a verdict.
* :func:`extract` asks a language model to pull structured information out of
  posts (people and institutions named as sources, funders, numbers...).

Embeddings and models reflect what they were trained on: similarities are
leads to read, and any measure built on them needs validation against people.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd

from ._core.coding import DEFAULT_MODEL, OLLAMA, Asker, claude_asker
from ._core.texts import sentences, words

__all__ = [
    "TextEmbeddings",
    "claim_support",
    "embed_texts",
    "extract",
    "ollama_encoder",
    "semantic_search",
    "st_encoder",
    "tfidf_encoder",
    "topics",
]

Encoder = Callable[[list[str]], np.ndarray]
"""A function from a list of texts to a matrix, one row per text."""

STOPWORDS = {
    "en": set(
        [
            "a",
            "an",
            "and",
            "are",
            "as",
            "at",
            "be",
            "been",
            "but",
            "by",
            "can",
            "could",
            "did",
            "do",
            "does",
            "for",
            "from",
            "had",
            "has",
            "have",
            "he",
            "her",
            "his",
            "how",
            "i",
            "if",
            "in",
            "into",
            "is",
            "it",
            "its",
            "just",
            "may",
            "might",
            "more",
            "most",
            "new",
            "no",
            "not",
            "now",
            "of",
            "on",
            "or",
            "our",
            "out",
            "over",
            "said",
            "say",
            "says",
            "she",
            "should",
            "so",
            "some",
            "than",
            "that",
            "the",
            "their",
            "them",
            "then",
            "there",
            "these",
            "they",
            "this",
            "those",
            "to",
            "too",
            "up",
            "us",
            "was",
            "we",
            "were",
            "what",
            "when",
            "which",
            "who",
            "why",
            "will",
            "with",
            "would",
            "you",
            "your",
            "about",
            "after",
            "also",
            "all",
            "any",
            "because",
            "before",
            "being",
            "between",
            "both",
            "during",
            "each",
            "here",
            "many",
            "much",
            "only",
            "other",
            "same",
            "such",
            "through",
            "under",
            "very",
            "via",
            "while",
            "yet",
            "one",
            "two",
            "get",
            "got",
            "like",
            "make",
            "made",
            "amp",
            "rt",
            "https",
            "http",
            "www",
            "com",
        ]
    ),
    "es": set(
        [
            "a",
            "al",
            "algo",
            "algunos",
            "ante",
            "antes",
            "aquí",
            "así",
            "aun",
            "aunque",
            "bajo",
            "bien",
            "cada",
            "como",
            "con",
            "contra",
            "cual",
            "cuando",
            "de",
            "del",
            "desde",
            "donde",
            "dos",
            "el",
            "ella",
            "ellas",
            "ellos",
            "en",
            "entre",
            "era",
            "eran",
            "es",
            "esa",
            "esas",
            "ese",
            "eso",
            "esos",
            "esta",
            "estaba",
            "estas",
            "este",
            "esto",
            "estos",
            "está",
            "están",
            "fue",
            "fueron",
            "ha",
            "han",
            "hasta",
            "hay",
            "la",
            "las",
            "le",
            "les",
            "lo",
            "los",
            "más",
            "me",
            "mi",
            "mientras",
            "muy",
            "ni",
            "no",
            "nos",
            "nosotros",
            "o",
            "otra",
            "otras",
            "otro",
            "otros",
            "para",
            "pero",
            "poco",
            "por",
            "porque",
            "que",
            "qué",
            "se",
            "sea",
            "según",
            "ser",
            "si",
            "sido",
            "siempre",
            "sin",
            "sobre",
            "son",
            "su",
            "sus",
            "también",
            "tan",
            "tanto",
            "te",
            "tiene",
            "tienen",
            "todo",
            "todos",
            "tras",
            "tu",
            "un",
            "una",
            "uno",
            "unos",
            "y",
            "ya",
            "yo",
            "él",
            "puede",
            "pueden",
            "hace",
            "hacer",
            "cómo",
            "este",
            "nuevo",
            "nueva",
        ]
    ),
}


def _normalise(v: np.ndarray) -> np.ndarray:
    v = np.asarray(v, dtype=np.float32)
    n = np.linalg.norm(v, axis=1, keepdims=True)
    return v / np.where(n == 0, 1, n)


def _tokens(text: str, stop: set[str]) -> list[str]:
    return [w for w in words(str(text).lower()) if len(w) > 2 and w not in stop and not w.isdigit()]


def tfidf_encoder(
    texts: Sequence[str], *, max_features: int = 4096, languages: Sequence[str] = ("en", "es")
) -> Encoder:
    """An encoder by TF-IDF over the vocabulary of ``texts`` (no dependencies; lexical, not semantic).

    Fit on a corpus, it encodes any text over that corpus's vocabulary. Good
    for a first look and for tests; prefer :func:`st_encoder` or
    :func:`ollama_encoder` for meaning across wordings and languages.
    """
    stop = set().union(*(STOPWORDS.get(lang, set()) for lang in languages))
    docs = [_tokens(t, stop) for t in texts]
    df = Counter(w for d in docs for w in set(d))
    vocab = [w for w, _ in df.most_common(max_features)]
    index = {w: i for i, w in enumerate(vocab)}
    n = max(1, len(docs))
    idf = np.array([math.log((1 + n) / (1 + df[w])) + 1 for w in vocab], dtype=np.float32)

    def encode(batch: list[str]) -> np.ndarray:
        out = np.zeros((len(batch), len(vocab)), dtype=np.float32)
        for i, t in enumerate(batch):
            for w, c in Counter(_tokens(t, stop)).items():
                j = index.get(w)
                if j is not None:
                    out[i, j] = (1 + math.log(c)) * idf[j]
        return out

    encode.model = f"tfidf:{len(vocab)}"  # type: ignore[attr-defined]
    return encode


def st_encoder(
    model: str = "intfloat/multilingual-e5-base", *, device: str | None = None, batch_size: int = 32
) -> Encoder:  # pragma: no cover - needs a model download
    """An encoder with a sentence-transformers model (``pip install "scicomm[nlp]"``).

    Multilingual models (the default, ``BAAI/bge-m3``,
    ``paraphrase-multilingual-MiniLM-L12-v2``) put texts in different
    languages in one space. E5 models expect a ``"query: "`` prefix, added here.
    """
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as e:
        raise ImportError('Text embeddings need: pip install "scicomm[nlp]"') from e
    st = SentenceTransformer(model, device=device)
    prefix = "query: " if "e5" in model.lower() else ""

    def encode(batch: list[str]) -> np.ndarray:
        return np.asarray(
            st.encode([prefix + t for t in batch], batch_size=batch_size, normalize_embeddings=True),
            dtype=np.float32,
        )

    encode.model = model  # type: ignore[attr-defined]
    return encode


def ollama_encoder(
    model: str = "nomic-embed-text", *, base_url: str = OLLAMA, api_key: str | None = None, batch: int = 64
) -> Encoder:
    """An encoder with any server offering the OpenAI embeddings interface (Ollama, vLLM, OpenAI...).

    With Ollama (``ollama pull nomic-embed-text`` or ``bge-m3``) texts never
    leave the computer and results can be reproduced with the same model file.
    """
    url = base_url.rstrip("/") + "/embeddings"

    def encode(texts: list[str]) -> np.ndarray:
        import requests

        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        rows: list[list[float]] = []
        for i in range(0, len(texts), batch):
            r = requests.post(
                url, json={"model": model, "input": texts[i : i + batch]}, headers=headers, timeout=600
            )
            r.raise_for_status()
            data = sorted(r.json()["data"], key=lambda d: d["index"])
            rows += [d["embedding"] for d in data]
        return np.asarray(rows, dtype=np.float32)

    encode.model = model  # type: ignore[attr-defined]
    return encode


@dataclass
class TextEmbeddings:
    """Embeddings of a set of texts, one unit vector per text."""

    ids: list[str]
    vectors: np.ndarray
    model: str
    encoder: Encoder | None = field(default=None, repr=False)

    def __len__(self) -> int:
        return len(self.ids)

    def to_frame(self) -> pd.DataFrame:
        """Return one row per text with ``unit_id``, ``embedding_model`` and ``emb_0``, ``emb_1``, ..."""
        cols = {f"emb_{i}": self.vectors[:, i] for i in range(self.vectors.shape[1])}
        return pd.DataFrame({"unit_id": self.ids, "embedding_model": self.model, **cols})

    def _rank(self, v: np.ndarray, k: int, exclude: int | None = None) -> pd.DataFrame:
        sims = self.vectors @ _normalise(v.reshape(1, -1))[0]
        if exclude is not None:
            sims[exclude] = -np.inf
        top = np.argsort(-sims)[:k]
        return pd.DataFrame({"unit_id": [self.ids[i] for i in top], "similarity": sims[top].round(4)})

    def similar(self, unit_id: str, k: int = 10) -> pd.DataFrame:
        """Return the ``k`` texts closest to one of them, with their cosine similarity."""
        try:
            i = self.ids.index(unit_id)
        except ValueError:
            raise KeyError(f"{unit_id!r} has no embedding") from None
        return self._rank(self.vectors[i], k, exclude=i)

    def search(self, query: str, k: int = 10) -> pd.DataFrame:
        """Return the ``k`` texts closest in meaning to ``query``."""
        if self.encoder is None:
            raise ValueError("These embeddings have no encoder: give one to embed_texts().")
        return self._rank(np.asarray(self.encoder([query]))[0], k)


def _texts(table: pd.DataFrame, text: str | Sequence[str]) -> list[str]:
    cols = [text] if isinstance(text, str) else list(text)
    return [
        " ".join(str(r[c]) for c in cols if isinstance(r.get(c), str) and r[c].strip())
        for r in table.to_dict("records")
    ]


def embed_texts(
    table: pd.DataFrame,
    *,
    text: str | Sequence[str] = ("title", "text"),
    encoder: Encoder | None = None,
) -> TextEmbeddings:
    """Embed the texts of a table (posts, claims, abstracts), one vector per row with text.

    Parameters
    ----------
    table
        A table with ``unit_id`` and the text column(s).
    text
        Column, or columns joined, to embed.
    encoder
        :func:`st_encoder`, :func:`ollama_encoder`, :func:`tfidf_encoder` or
        any function from texts to vectors; by default TF-IDF fitted on the table.

    """
    texts = _texts(table, text)
    keep = [i for i, t in enumerate(texts) if t.strip()]
    ids = [str(table["unit_id"].iloc[i]) for i in keep]
    chosen = [texts[i] for i in keep]
    enc = encoder or tfidf_encoder(chosen)
    vecs = _normalise(np.asarray(enc(chosen))) if chosen else np.zeros((0, 1), dtype=np.float32)
    return TextEmbeddings(ids, vecs, getattr(enc, "model", "custom"), enc)


def semantic_search(
    table: pd.DataFrame,
    query: str,
    *,
    k: int = 20,
    text: str | Sequence[str] = ("title", "text"),
    encoder: Encoder | None = None,
    embeddings: TextEmbeddings | None = None,
) -> pd.DataFrame:
    """The ``k`` rows of ``table`` closest in meaning to ``query``, with their similarity."""
    emb = embeddings or embed_texts(table, text=text, encoder=encoder)
    hits = emb.search(query, k)
    return hits.merge(table.assign(unit_id=table["unit_id"].astype(str)), on="unit_id", how="left")


def _kmeans(x: np.ndarray, k: int, seed: int, iters: int = 100) -> np.ndarray:
    """Spherical k-means (cosine), k-means++ start; returns a label per row."""
    rng = np.random.default_rng(seed)
    n = len(x)
    centres = [x[rng.integers(n)]]
    for _ in range(1, k):
        d = 1 - np.max(x @ np.array(centres).T, axis=1)
        d = np.clip(d, 0, None) ** 2
        p = d / d.sum() if d.sum() > 0 else np.full(n, 1 / n)
        centres.append(x[rng.choice(n, p=p)])
    c = _normalise(np.array(centres))
    labels = np.zeros(n, dtype=int)
    for _ in range(iters):
        new = np.argmax(x @ c.T, axis=1)
        if _ and np.array_equal(new, labels):
            break
        labels = new
        for j in range(k):
            members = x[labels == j]
            if len(members):
                c[j] = members.sum(axis=0)
        c = _normalise(c)
    return labels


def _silhouette(x: np.ndarray, labels: np.ndarray, seed: int, sample: int = 2000) -> float:
    rng = np.random.default_rng(seed)
    idx = rng.choice(len(x), size=min(sample, len(x)), replace=False)
    xs, ls = x[idx], labels[idx]
    dist = 1 - xs @ xs.T
    scores = []
    for i in range(len(xs)):
        same = ls == ls[i]
        if same.sum() <= 1:
            continue
        a = dist[i, same].sum() / (same.sum() - 1)
        b = min((dist[i, ls == other].mean() for other in set(ls) if other != ls[i]), default=np.nan)
        if np.isfinite(b):
            scores.append((b - a) / max(a, b) if max(a, b) > 0 else 0.0)
    return float(np.mean(scores)) if scores else -1.0


def _keywords(docs: list[list[str]], labels: np.ndarray, top: int) -> dict[int, list[str]]:
    """Class-based TF-IDF: words frequent in a topic and rare in the others."""
    per = {
        t: Counter(w for d, lab in zip(docs, labels, strict=True) if lab == t for w in d) for t in set(labels)
    }
    total: Counter[str] = Counter()
    for c in per.values():
        total.update(c)
    avg = sum(total.values()) / max(1, len(per))
    out = {}
    for t, c in per.items():
        size = sum(c.values()) or 1
        score = {w: (n / size) * math.log(1 + avg / total[w]) for w, n in c.items() if n > 1 or len(c) < 50}
        out[t] = [w for w, _ in sorted(score.items(), key=lambda kv: -kv[1])[:top]]
    return out


_LABEL = """Here are posts about science that a clustering grouped together, and the words that \
distinguish them from other groups. Write a short label (2 to 6 words) for what the group is about, \
and one sentence describing it.{language}

Distinctive words: {words}

Posts:
{posts}"""
_LABEL_SCHEMA = {
    "type": "object",
    "properties": {
        "label": {"type": "string"},
        "description": {"type": "string"},
        "rationale": {"type": "string"},
    },
    "required": ["label", "description", "rationale"],
    "additionalProperties": False,
}


def topics(
    table: pd.DataFrame,
    *,
    k: int | Sequence[int] = (4, 6, 8, 10, 12),
    text: str | Sequence[str] = ("title", "text"),
    encoder: Encoder | None = None,
    embeddings: TextEmbeddings | None = None,
    label: Asker | bool = False,
    language: str = "en",
    keywords: int = 10,
    examples: int = 5,
    seed: int = 1,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Group texts by meaning and describe each group (embedding topic modelling).

    Texts are embedded, grouped with spherical k-means (``k`` given, or the
    best of several by silhouette), and each topic is described by its most
    distinctive words (class-based TF-IDF), its most central texts, and
    optionally a label written by a language model from those words and texts.

    Parameters
    ----------
    table
        A table with ``unit_id`` and text.
    k
        Number of topics, or candidates to choose from by silhouette.
    text, encoder, embeddings
        As in :func:`embed_texts` (or embeddings already made).
    label
        ``True`` to label topics with Claude, an :data:`Asker` for another
        model, ``False`` for none.
    language
        Language of labels, ``"en"`` or ``"es"``; stopwords of both languages
        are removed from keywords.
    keywords, examples
        Words and central texts kept per topic.
    seed
        Seed of the clustering.

    Returns
    -------
    (pandas.DataFrame, pandas.DataFrame)
        Assignments (``unit_id``, ``topic``, ``similarity`` to the topic's
        centre) and topics (``topic``, ``size``, ``share``, ``keywords``,
        ``examples`` (unit_ids), ``label``, ``description``), with the
        silhouette of the chosen ``k`` in ``topics.attrs["silhouette"]``.

    """
    emb = embeddings or embed_texts(table, text=text, encoder=encoder)
    x = emb.vectors
    if len(x) < 3:
        raise ValueError("topics() needs at least three texts.")
    candidates = [k] if isinstance(k, int) else [c for c in k if 2 <= c < len(x)]
    if not candidates:
        candidates = [max(2, min(len(x) - 1, 3))]
    best: tuple[float, int, np.ndarray] | None = None
    for c in candidates:
        labels = _kmeans(x, c, seed)
        s = _silhouette(x, labels, seed) if len(candidates) > 1 else float("nan")
        if best is None or (np.isfinite(s) and s > best[0]):
            best = (s, c, labels)
    assert best is not None
    sil, chosen_k, labels = best
    # order topics by size: topic 0 is the largest
    order = {t: i for i, (t, _) in enumerate(Counter(labels).most_common())}
    labels = np.array([order[t] for t in labels])
    centres = _normalise(np.array([x[labels == t].sum(axis=0) for t in range(chosen_k)]))
    sim = np.einsum("ij,ij->i", x, centres[labels])
    texts = dict(zip(table["unit_id"].astype(str), _texts(table, text), strict=True))
    stop = STOPWORDS["en"] | STOPWORDS["es"]
    docs = [_tokens(texts[i], stop) for i in emb.ids]
    keys = _keywords(docs, labels, keywords)
    assign = pd.DataFrame({"unit_id": emb.ids, "topic": labels, "similarity": sim.round(4)})
    asker: Asker | None = (claude_asker(DEFAULT_MODEL) if label is True else label) or None
    rows = []
    for t in range(chosen_k):
        members = assign[assign["topic"] == t].sort_values("similarity", ascending=False)
        ex = members["unit_id"].head(examples).tolist()
        row: dict[str, Any] = {
            "topic": t,
            "size": len(members),
            "share": round(len(members) / len(assign), 3),
            "keywords": " ".join(keys.get(t, [])),
            "examples": " ".join(ex),
            "label": None,
            "description": None,
        }
        if asker is not None:
            shown = "\n".join(f"- {' '.join(texts[u].split())[:400]}" for u in ex)
            lang = " Write in Spanish." if language.lower().startswith("es") else ""
            prompt = _LABEL.format(language=lang, words=row["keywords"], posts=shown)
            try:
                ans = dict(asker(prompt, _LABEL_SCHEMA, None))
                row["label"], row["description"] = ans.get("label"), ans.get("description")
            except Exception as e:  # a failed label must not lose the topics
                row["description"] = f"label failed: {type(e).__name__}"
        rows.append(row)
    out = pd.DataFrame(rows)
    out.attrs["silhouette"] = round(sil, 3) if np.isfinite(sil) else None
    out.attrs["embedding_model"] = emb.model
    return assign, out


def claim_support(
    cited: pd.DataFrame,
    *,
    encoder: Encoder | None = None,
    threshold: float | None = None,
    min_words: int = 5,
) -> pd.DataFrame:
    """How closely each sentence of a post resembles some sentence of the abstract it cites.

    Parameters
    ----------
    cited
        The table of :func:`scicomm.cited_research`, with ``text`` and ``abstract``.
    encoder
        An encoder (a multilingual one compares Spanish posts with English
        abstracts); by default TF-IDF fitted on posts and abstracts together.
    threshold
        Sentences whose best similarity is below it are marked
        ``unsupported``; by default the 25th percentile of all best similarities.
    min_words
        Shorter sentences (greetings, links) are left out.

    Returns
    -------
    pandas.DataFrame
        One row per post sentence: ``unit_id``, ``work`` (DOI or OpenAlex
        id), ``sentence``, ``best_match`` (the abstract sentence most alike),
        ``similarity`` and ``unsupported``. A low similarity means different
        wording or a claim the abstract does not make: read before concluding.

    """
    d = cited.dropna(subset=["abstract", "text"]).copy()
    if d.empty:
        return pd.DataFrame(
            columns=["unit_id", "work", "sentence", "best_match", "similarity", "unsupported"]
        )
    d["work"] = d["doi"].fillna(d.get("openalex_id")) if "doi" in d else d.get("openalex_id")
    d = d.drop_duplicates(["unit_id", "work"])
    url = re.compile(r"https?://\S+|[@#]\w+")
    pairs = []
    for r in d.to_dict("records"):
        post = [s for s in sentences(url.sub(" ", str(r["text"]))) if len(s.split()) >= min_words]
        abstract = [s for s in sentences(str(r["abstract"])) if len(s.split()) >= 3]
        if post and abstract:
            pairs.append((r["unit_id"], r["work"], post, abstract))
    if not pairs:
        return pd.DataFrame(
            columns=["unit_id", "work", "sentence", "best_match", "similarity", "unsupported"]
        )
    every = [s for _, _, p, a in pairs for s in p + a]
    enc = encoder or tfidf_encoder(every)
    vec = dict(zip(every, _normalise(np.asarray(enc(every))), strict=True))
    rows = []
    for uid, work, post, abstract in pairs:
        a = np.array([vec[s] for s in abstract])
        for s in post:
            sims = a @ vec[s]
            j = int(np.argmax(sims))
            rows.append({"unit_id": uid, "work": work, "sentence": s, "best_match": abstract[j],
                         "similarity": round(float(sims[j]), 4)})  # fmt: skip
    out = pd.DataFrame(rows)
    cut = float(out["similarity"].quantile(0.25)) if threshold is None else threshold
    out["unsupported"] = out["similarity"] < cut
    out.attrs["threshold"] = round(cut, 4)
    return out


_EXTRACT = """You are extracting information from a social media post about science, for a research \
study. Extract only what the post states; do not infer or add knowledge. Use an empty list when the \
post mentions nothing of a kind.{language}

What to extract:
{fields}

Post:
{text}"""


def extract(
    table: pd.DataFrame,
    fields: Mapping[str, str] | None = None,
    *,
    text: str | Sequence[str] = ("title", "text"),
    ask: Asker | None = None,
    model: str = DEFAULT_MODEL,
    language: str = "en",
    max_chars: int = 6000,
) -> pd.DataFrame:
    """Extract structured information from texts with a language model, one row per text.

    Parameters
    ----------
    table
        A table with ``unit_id`` and text.
    fields
        ``{name: what to extract}``, each answered with a list of strings. By
        default: ``scientists`` (people quoted or named as researchers),
        ``institutions`` (universities, centres, agencies), ``funders``
        (ERC, MSCA, Horizon Europe, national agencies...), ``journals``,
        ``numbers`` (figures with what they measure) and ``health_advice``.
    text
        Column, or columns joined, to read.
    ask, model
        The model, as in :func:`scicomm.code_texts` (a local one keeps posts
        on your computer).
    language
        ``"es"`` asks for Spanish descriptions where text is written.
    max_chars
        Characters read of each text.

    Returns
    -------
    pandas.DataFrame
        ``unit_id``, one column per field (items separated by ``"; "``),
        ``status`` and ``model_reported``.

    """
    spec = dict(
        fields
        or {
            "scientists": "Names of researchers or experts quoted or named in the post.",
            "institutions": "Universities, research centres, hospitals, agencies or companies named.",
            "funders": "Funders or funding programmes named (e.g. ERC, Marie Skłodowska-Curie Actions, "
            "Horizon Europe, NIH, Agencia Estatal de Investigación).",
            "journals": "Journals, preprint servers or conferences named.",
            "numbers": "Figures stated, each with what it measures (e.g. '40% lower risk of dementia').",
            "health_advice": "Advice to readers about health or behaviour, as stated.",
        }
    )
    for name in spec:
        if not re.fullmatch(r"[a-z_][a-z0-9_]*", name):
            raise ValueError(f"Field names must be lower-case identifiers: {name!r}")
    schema = {
        "type": "object",
        "properties": {
            **{n: {"type": "array", "items": {"type": "string"}, "description": d} for n, d in spec.items()},
            "rationale": {"type": "string"},
        },
        "required": [*spec, "rationale"],
        "additionalProperties": False,
    }
    asker = ask or claude_asker(model)
    lang = (
        " Write descriptions in Spanish; keep names as written." if language.lower().startswith("es") else ""
    )
    listing = "\n".join(f"- {n}: {d}" for n, d in spec.items())
    rows = []
    for uid, t in zip(table["unit_id"].astype(str), _texts(table, text), strict=True):
        prompt = _EXTRACT.format(language=lang, fields=listing, text=t[:max_chars])
        try:
            ans = dict(asker(prompt, schema, None))
            status = str(ans.pop("_status", "ok"))
        except Exception as e:  # recorded, as in coding
            ans, status = {}, f"error: {type(e).__name__}: {e}"[:200]
        row: dict[str, Any] = {"unit_id": uid}
        for n in spec:
            items = ans.get(n) or []
            row[n] = "; ".join(str(i).strip() for i in items if str(i).strip()) or None
        row["status"] = status
        row["model_reported"] = ans.get("_model")
        rows.append(row)
    return pd.DataFrame(rows, columns=["unit_id", *spec, "status", "model_reported"])
