# Codebooks, people and models

## Ready-made codebooks

| Function | Variables | Source |
| --- | --- | --- |
| `codebooks.generic_frames()` | responsibility, human interest, conflict, morality, economic | Semetko & Valkenburg (2000) |
| `codebooks.science_frames()` | dominant frame among nine | Nisbet (2009) |
| `codebooks.checkworthy()` | kind of claim, check-worthy, source given, overstatement | |
| `codebooks.communicator()` | scientist, institution, journalist, creator... | |
| `codebooks.purpose()` | inform, explain, persuade, entertain, promote, debate | |
| `codebooks.sentiment()` | sentiment (ordinal) and emotion | |
| `codebooks.visual_science()` | image content, scientist shown, text overlay, stereotype | |
| `codebooks.fidelity()` | finding, causal, population, advice, certainty, limitations, overall | Sumner et al. (2014); Haber et al. (2018) |
| `codebooks.institutional()` | purpose, researcher visible, funding mentioned, societal relevance, call to action | |
| `codebooks.reproducibility()` | replication, review status, preregistration, open data and code, open access, design, sample, limitations, uncertainty, independent voice, funding, novelty, source, overall | Schwitzer (2008); Sumner et al. (2014) |
| `codebooks.stance(target)` | stance towards any target, explicit or implied | |

Or write your own with `sc.codebook()` from a dictionary, a CSV or a JSON file.

## People

```python
book = sc.codebooks.science_frames()
sample = posts.sample(200, random_state=1)
sc.coding_sheet(sample, book, "coding/ana.csv", coder="ana")  # Excel with .xlsx
sc.label_studio(sample, book, "coding/label_studio")  # or Label Studio
humans = sc.read_codes(["coding/ana.csv", "coding/luis.csv"], book=book)
sc.reliability(humans, book=book)
```

## Models

```python
# A local open-weight model with Ollama: data stay on your computer, results are reproducible
local = sc.code_texts(
    sample, book, coder="qwen2.5-14b", runs=3, ask=sc.openai_asker("qwen2.5:14b", base_url=sc.OLLAMA, seed=1)
)
# Claude (pip install "scicomm[models]"; ANTHROPIC_API_KEY)
claude = sc.code_texts(sample, book)
# Images, with their captions
imgs = sc.code_images(sc.media_table(sample), sc.codebooks.visual_science())
```

Every code records the coder, the run, a rationale, a status (`ok`,
`refused`, an invalid value or an error), the codebook and its version, a hash
of the exact prompt and the time.

## Do models code like people?

```python
codes = pd.concat([humans, local, claude])
sc.evaluate(codes, reference=["ana", "luis"])  # accuracy, kappa, macro F1, alpha with people
sc.stability(local)  # same answers across runs?
sc.compare_coders(codes, "qwen2.5-14b", ["ana", "luis"], per_category=True)
```
