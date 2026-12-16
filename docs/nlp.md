# Language processing

Everything here works without extra installation (TF-IDF), and better with
semantic, multilingual embeddings:

| Encoder | Install | Notes |
| --- | --- | --- |
| `tfidf_encoder(texts)` | nothing | Lexical; for a first look and tests |
| `st_encoder("intfloat/multilingual-e5-base")` | `pip install "scicomm[nlp]"` | Spanish and English in one space; also `BAAI/bge-m3` |
| `ollama_encoder("bge-m3")` | Ollama, `ollama pull bge-m3` | Local: nothing leaves the computer |

## Topics

```python
enc = sc.st_encoder()
assign, tops = sc.topics(posts, k=(6, 8, 10, 12), encoder=enc, label=True, language="es")
```

Posts are embedded and grouped (spherical k-means; `k` chosen by silhouette
when several are given). Each topic gets its most distinctive words
(class-based TF-IDF, as in BERTopic), its most central posts and, with
`label=True` or any model (`label=sc.openai_asker(...)`), a short label and
description written from them. `tops.attrs["silhouette"]` reports how
separated the topics are.

## Semantic search

```python
emb = sc.embed_texts(posts, encoder=enc)
sc.semantic_search(posts, "vaccines and autism", embeddings=emb, k=20)
emb.similar("bluesky:at://...", k=10)
```

## Claim support

```python
support = sc.claim_support(cited, encoder=enc)
support[support["unsupported"]]
```

Each sentence of a post is compared with every sentence of the abstract it
cites; `best_match` and `similarity` show the closest. Sentences below the
threshold (by default the lowest quarter) are `unsupported`: candidates for
claims the study does not make, to read or to code with
[`code_fidelity()`](fidelity.md).

## Extraction

```python
facts = sc.extract(posts, language="es", ask=local)
```

A model pulls out, as lists, the scientists named, institutions, funders
(ERC, MSCA, Horizon Europe, AEI...), journals, figures and health advice.
Give your own fields: `sc.extract(posts, {"drugs": "Medicines named."})`.

## Stance

`codebooks.stance("nuclear energy")` codes the stance of texts towards any
target (favour, against, neutral, not about), with people or models.

!!! warning
    Embeddings and models reflect their training data. Topics, similarities
    and extractions are leads to read; measures built on them need
    validation against people ([validation study](validation.md)).
