# scicomm

**Science communication on social media and the web, studied with people and language models.**

`scicomm` gathers posts about science from several platforms into one table,
finds the research they point to, describes their text, images and videos,
and codes them with codebooks, by people and by models, with the reliability
and the evaluation of models against people that a methods section needs.

!!! note "Not the R package"
    This is the Python package `scicomm`. The R package
    [scicomm](https://github.com/pablosancheznunez/scicomm), which assesses the
    fidelity and audience fit of versions of a finding, is a different project.

## Installation

```bash
pip install git+https://github.com/pablosancheznunez/scicomm-py
pip install "scicomm[models] @ git+https://github.com/pablosancheznunez/scicomm-py"   # Claude
pip install "scicomm[video] @ git+https://github.com/pablosancheznunez/scicomm-py"    # frames and transcripts
```

## What it does

| Step | Guide |
| --- | --- |
| Collect posts from YouTube, Bluesky and research exports | [Collecting posts](collect.md) |
| Find the research posts point to; measure style, certainty and claims | [Research, style and claims](research.md) |
| Code with codebooks, by people and by models; reliability and model evaluation | [Codebooks, people and models](coding.md) |
| Images of posts, video frames and transcripts | [Images and video](media.md) |
| Engagement, change over time and comparisons | [Engagement and comparisons](analysis.md) |
| Terms, privacy and what the measures mean | [Responsible use](responsible.md) |
| A ready-made study comparing models with human coders | [Validation study](validation.md) |

## A first study

```python
import pandas as pd
import scicomm as sc

sc.configure(contact="you@example.org")

yt = sc.youtube_search("mRNA vaccine", published_after="2025-01-01", max_results=200)  # YOUTUBE_API_KEY
sc.bluesky_login()  # BLUESKY_HANDLE, BLUESKY_APP_PASSWORD
bs = sc.bluesky_search("mRNA", since="2025-01-01", max_results=500)
posts = sc.combine(yt, bs)

links = sc.science_links(posts)
style = sc.text_features(posts)
book = sc.codebooks.science_frames()
local = sc.code_texts(posts, book, coder="qwen", ask=sc.openai_asker("qwen2.5:14b", base_url=sc.OLLAMA))
```

## Citation

See [`CITATION.cff`](https://github.com/pablosancheznunez/scicomm-py/blob/main/CITATION.cff).
