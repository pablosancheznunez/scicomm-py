---
hide: [navigation, toc]
---

<div class="home" markdown="0">
<div class="opening">
<div>
<h1>What happens to a study once people start talking about it</h1>
<p class="lead">scicomm follows science from the press release to the news and the social networks. It is for people who study communication, and for press offices that want to know what became of their work. It gathers what was said, finds the study behind it and measures what changed on the way.</p>
<p class="ways"><a class="main" href="studio/">Open the studio, without code</a> <a href="tutorial/">Follow the tutorial in Python</a></p>
</div>
<figure class="talk">
<div class="said release"><p>In an observational study of older adults, drinking coffee was <u>linked to</u> a lower risk of dementia.</p><p class="reading">The press release says that two things go together.</p></div>
<div class="said news"><p>Coffee <u>prevents</u> dementia</p><p class="reading">The headline turns it into a cause.</p></div>
<div class="said post"><p>Coffee <u>cuts</u> the risk of dementia. People <u>should drink</u> three cups a day.</p><p class="reading">The post keeps the cause and adds advice.</p></div>
<figcaption>Invented texts. The readings are those of <a href="claims/"><code>claim_strength()</code></a>, in English, Spanish, Catalan and Portuguese.</figcaption>
</figure>
</div>

<h2>Questions it helps to answer</h2>
<ul class="asks">
<li><a href="chain/">How much of the news is copied from the press release?</a></li>
<li><a href="claims/">Who exaggerates: the release or the newspaper?</a></li>
<li><a href="cited/">Which studies do people share, and were they retracted?</a></li>
<li><a href="voices/">Who gets to speak: authors, independent experts, industry?</a></li>
<li><a href="equity/">How many women are quoted, and from which countries?</a></li>
<li><a href="coding/">Does a language model code as well as two people do?</a></li>
</ul>
</div>

## Start

```bash
pip install scicomm
```

```python
import scicomm as sc

news = sc.news_feeds(["sinc", "smc_es"])  # no keys needed
sc.claim_strength(news)  # how strongly each piece claims
sc.science_links(news)  # the studies they point to
sc.report(news, "report.html")
```

YouTube and Bluesky searches need a free account of theirs: see [collecting posts](collect.md).
Files exported from TikTok, Meta, X, Reddit or Media Cloud can be read too.

The rules find words, not meaning. Before publishing, [check them against people](observatory.md)
and read about [responsible use](responsible.md).

It also works with [AI assistants](mcp.md). Hay una [guía en español](es.md).

!!! note "Not the R package"
    There is an R package with the same name, which assesses how well versions of a finding fit
    their audience. It is a different project.

## Citation

Sánchez-Núñez, P. (2026). *scicomm: Science communication on social media and the web, studied with
people and language models* (Python package). Zenodo. <https://doi.org/10.5281/zenodo.25276703>

This DOI resolves to the latest version; each release has its own (see
[`CITATION.cff`](https://github.com/pablosancheznunez/scicomm-py/blob/main/CITATION.cff)).
