# Models as assistants

## Codebooks: examples, language, cost and cache

```python
book = sc.codebook(spec, examples=[{"text": "...", "codes": {"frame": "risk"}, "why": "..."}])
print(sc.estimate(posts, book, runs=3, price_input=3, price_output=15))
codes = sc.code_texts(posts, book, ask=local, language="es", cache="answers", runs=3)
```

* **Worked examples** are shown to models after the definitions (few-shot);
  they are saved with the codebook and checked against its categories.
* **`language="es"`** gives the instructions in Spanish (categories stay as
  named); `instructions=` replaces them with your own.
* **`estimate()`** builds the exact prompts and counts them before you spend
  anything; give your provider's prices for a cost.
* **`cache=`** keeps every answer: running again reads it (no cost, same
  codes), and `cached` says which codes came from it.

## A draft codebook

```python
draft = sc.suggest_codebook(posts, "How is the ERC's research presented?", language="es")
draft.save("codebook_draft.json")
```

A model reads a sample and proposes variables and categories (version
`draft`). Revise, pilot with people, and version it before coding.

## Where people should look

```python
queue = sc.review_queue(pd.concat([qwen, claude]), people=["ana", "luis"], limit=100)
```

Units where models disagree with each other, change their answer across runs,
fail, or use rare categories come first: a way to spend limited review time
where errors are likely. It finds errors; it does not estimate how many
there are, which is what [`evaluate()`](validation.md) is for.
