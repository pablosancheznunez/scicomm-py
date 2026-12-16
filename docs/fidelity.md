# Fidelity to the research

Does a post report a study as the study reports itself? `code_fidelity()`
gives a coder each post together with the title and abstract of the work it
cites, and codes them with `codebooks.fidelity()`:

| Variable | Categories |
| --- | --- |
| `finding` | accurate, distorted, contradicted, not_stated |
| `causal` | same, stronger, weaker, unclear |
| `population` | yes (animals or cells to humans...), no, not_applicable |
| `advice` | yes (advice the study does not give), no |
| `certainty` | same, more_certain, less_certain |
| `limitations` | yes, no |
| `overall` (ordinal) | faithful, minor_distortion, major_distortion |

The variables follow the exaggerations Sumner et al. (2014) found in press
releases and news; the strength of causal language follows Haber et al.
(2018). The codebook carries two worked examples, shown to models.

```python
cited = sc.cited_research(posts)
pairs = sc.fidelity_pairs(cited)  # what people and models code
sc.coding_sheet(pairs.sample(150, random_state=1), sc.codebooks.fidelity(), "coding/ana.csv")
local = sc.openai_asker("qwen2.5:14b", base_url=sc.OLLAMA, seed=1)
print(sc.estimate(pairs, sc.codebooks.fidelity(), runs=3))
codes = sc.code_fidelity(cited, ask=local, coder="qwen2.5-14b", runs=3, language="es", cache="answers")
```

Codes come back with `post_unit_id` and `work`, to join them to posts and
works. An abstract is a summary: coders answer `unclear` where it does not
settle a question. For a quick screen without a model, `claim_support()`
(see [Language processing](nlp.md)) marks post sentences that resemble
nothing in the abstract.
