# Institutions and funders

How do SINC, the European Research Council, the Marie Skłodowska-Curie
Actions or the CSIC communicate science, and how far does the research they
fund travel?

## Their accounts

```python
inst = sc.institution_posts(["sinc", "erc", "horizon_europe", "csic", "isciii"], max_results=500)
codes = sc.code_texts(inst, sc.codebooks.institutional(), ask=local, language="es")
```

`INSTITUTIONS` lists the verified Bluesky accounts:

| Key | Institution | Accounts |
| --- | --- | --- |
| `sinc` | Agencia SINC (FECYT) | agenciasinc.es |
| `smc_es` | Science Media Centre España | sciencemediacentre.es |
| `erc` | European Research Council | erc.europa.eu |
| `horizon_europe` | Horizon Europe, EU Science & Innovation | horizoneu.bsky.social, scienceinnovation.ec.europa.eu |
| `csic` | CSIC | csic.es, csicdivulga.bsky.social |
| `isciii` | Instituto de Salud Carlos III | isciiisalud.bsky.social |
| `msca` | Marie Skłodowska-Curie Actions | none official on Bluesky: studied through funding |
| `aei` | Agencia Estatal de Investigación | none: studied through funding |

Add others with `extra={"ucm": {"name": "UCM", "bluesky": ["..."]}}`.
`codebooks.institutional()` codes what an institutional post does (a
result, funding, a call, an event, people, policy, an explainer), and
whether it names a researcher, the funder, the societal relevance and a
call to action.

## The research they fund

```python
erc_es = sc.funded_works("erc", since="2024-01-01", country="ES", max_results=2000)
cited = sc.funded_by(sc.cited_research(posts), "erc")
cited.groupby("platform")["funded_erc"].mean()
```

OpenAlex records funders and awards: `funded_works()` lists the works of a
funder (ERC, MSCA and AEI are recorded under several OpenAlex ids, by
programme; all are used), with `cordis_urls` for EU projects. `funded_by()`
marks the posts that point to research the funder paid for. Funding
acknowledgements are incomplete in bibliographic data, so shares are lower
bounds.

Questions this answers: which share of ERC-funded research by Spanish teams
reaches social media, and how fast? Does SINC cover it? Do posts name the
funder (`extract()` or `codebooks.institutional()`)?
