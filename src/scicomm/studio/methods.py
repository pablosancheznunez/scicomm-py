"""A methods section drafted from what was done in the studio.

Each line of the recorded code names the functions that ran. This module
turns them into sentences, in Spanish or English, with the references each
method needs, the version of the package and the date. The text is a draft:
read it, correct it and add what only the authors know.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from datetime import datetime, timezone

from .. import __version__

__all__ = ["CITATION", "METHODS", "REFERENCES", "methods_text"]

CITATION = (
    f"Sánchez-Núñez, P. (2026). scicomm: Science communication on social media and the web, studied "
    f"with people and language models (Version {__version__}) [Computer software]. Zenodo. "
    "https://doi.org/10.5281/zenodo.25276703"
)

#: Sentence for each function, in Spanish and English, and the references it cites.
METHODS: dict[str, tuple[str, str, tuple[str, ...]]] = {
    "example_posts": (
        "Se usó el conjunto de ejemplo del paquete: 360 publicaciones inventadas sobre cinco estudios reales.",
        "The package's example set was used: 360 invented posts about five real studies.",
        (),
    ),
    "read_posts": (
        "Las publicaciones se importaron de exportaciones de las plataformas y se armonizaron en una tabla común "
        "(una fila por publicación).",
        "Posts were imported from platform exports and harmonised into one table (one row per post).",
        (),
    ),
    "bluesky_search": (
        "Las publicaciones se recogieron de Bluesky con su API pública (AT Protocol) y la búsqueda que figura en el código.",
        "Posts were collected from Bluesky through its public API (AT Protocol) with the query given in the code.",
        (),
    ),
    "bluesky_thread": (
        "Se recogieron los hilos de respuestas de Bluesky.",
        "Reply threads were collected from Bluesky.",
        (),
    ),
    "youtube_search": (
        "Los vídeos se recogieron con la API de datos de YouTube (v3) y la búsqueda que figura en el código.",
        "Videos were collected with the YouTube Data API (v3) with the query given in the code.",
        (),
    ),
    "youtube_comments": (
        "Se recogieron los comentarios de los vídeos con la API de datos de YouTube (v3).",
        "Video comments were collected with the YouTube Data API (v3).",
        (),
    ),
    "mastodon_hashtag": (
        "Las publicaciones se recogieron de Mastodon con su API pública.",
        "Posts were collected from Mastodon through its public API.",
        (),
    ),
    "combine": (
        "Los conjuntos se unieron y se eliminaron las publicaciones repetidas.",
        "The sets were combined and repeated posts removed.",
        (),
    ),
    "engagement": (
        "La interacción se midió como la suma de me gusta, compartidos, respuestas y citas, y se expresó como "
        "percentil dentro de cada plataforma, porque las escalas no son comparables entre plataformas.",
        "Engagement was measured as the sum of likes, shares, replies and quotes, and expressed as a "
        "percentile within each platform, because scales are not comparable across platforms.",
        (),
    ),
    "over_time": (
        "Se contó la producción por periodo y plataforma.",
        "Output was counted per period and platform.",
        (),
    ),
    "compare": (
        "Las diferencias entre grupos se resumieron con la mediana y el delta de Cliff, con la magnitud de "
        "Romano et al. (2006).",
        "Differences between groups were summarised with the median and Cliff's delta, with the magnitude "
        "thresholds of Romano et al. (2006).",
        ("cliff", "romano"),
    ),
    "science_links": (
        "Se identificaron los enlaces a investigación (DOI, arXiv, PubMed y dominios académicos).",
        "Links to research were identified (DOI, arXiv, PubMed and scholarly domains).",
        (),
    ),
    "cited_research": (
        "Los trabajos citados se describieron con OpenAlex y Crossref, incluidas sus retractaciones y correcciones.",
        "Cited works were described with OpenAlex and Crossref, including retractions and corrections.",
        ("openalex",),
    ),
    "claim_strength": (
        "La fuerza de las afirmaciones se codificó con reglas según la escala de Sumner et al. (2014) y Adams "
        "et al. (2017): correlación, causalidad condicional y causalidad, consejos y extrapolación de animales a humanos.",
        "Claim strength was coded with rules following the scale of Sumner et al. (2014) and Adams et al. "
        "(2017): correlation, conditional causation and causation, advice and animal-to-human extrapolation.",
        ("sumner", "adams"),
    ),
    "claims": (
        "Se extrajeron las frases con afirmaciones verificables.",
        "Sentences with checkable claims were extracted.",
        (),
    ),
    "text_features": (
        "Se midieron rasgos del texto: longitud, legibilidad, preguntas, exclamaciones y marcas de incertidumbre.",
        "Text features were measured: length, readability, questions, exclamations and hedges.",
        (),
    ),
    "reproducibility_mentions": (
        "Se detectaron las menciones a replicación, prerregistro, datos y código abiertos y debate sobre "
        "reproducibilidad, con la frase que lo evidencia.",
        "Mentions of replication, preregistration, open data and code and the reproducibility debate were "
        "detected, with the sentence that shows each.",
        (),
    ),
    "reproducibility_profile": (
        "Se calculó el perfil de reproducibilidad de cada cuenta.",
        "The reproducibility profile of each account was computed.",
        (),
    ),
    "health_news_criteria": (
        "La calidad de la información de salud se evaluó con criterios basados en Schwitzer (2008).",
        "The quality of health information was assessed with criteria based on Schwitzer (2008).",
        ("schwitzer",),
    ),
    "quotes": (
        "Se extrajeron las citas directas y se identificó quién habla y con qué papel.",
        "Direct quotes were extracted, identifying who speaks and in what role.",
        (),
    ),
    "voices": (
        "Se contaron las voces de cada pieza (autores, independientes, industria, oficiales, pacientes y público).",
        "The voices in each piece were counted (authors, independent, industry, official, patients and public).",
        ("schwitzer",),
    ),
    "speaker_gender": (
        "El género de las fuentes se infirió del nombre de pila; es una aproximación binaria y con errores.",
        "The gender of sources was inferred from first names; this is a binary and error-prone approximation.",
        (),
    ),
    "gender_balance": (
        "Se resumió el equilibrio de género de las fuentes.",
        "The gender balance of sources was summarised.",
        (),
    ),
    "named_institutions": (
        "Se identificaron las instituciones mencionadas.",
        "The institutions named were identified.",
        (),
    ),
    "code_texts": (
        "Un modelo de lenguaje codificó los textos con el libro de códigos que se adjunta.",
        "A language model coded the texts with the attached codebook.",
        (),
    ),
    "reliability": (
        "La fiabilidad entre codificadores se midió con el alfa de Krippendorff, con intervalos bootstrap.",
        "Intercoder reliability was measured with Krippendorff's alpha, with bootstrap intervals.",
        ("krippendorff",),
    ),
}

REFERENCES: dict[str, str] = {
    "openalex": "Priem, J., Piwowar, H., & Orr, R. (2022). OpenAlex: A fully-open index of scholarly works, "
    "authors, venues, institutions, and concepts. arXiv:2205.01833.",
    "cliff": "Cliff, N. (1993). Dominance statistics: Ordinal analyses to answer ordinal questions. "
    "Psychological Bulletin, 114(3), 494-509.",
    "romano": "Romano, J., Kromrey, J. D., Coraggio, J., & Skowronek, J. (2006). Appropriate statistics for "
    "ordinal level data. Annual Meeting of the Florida Association of Institutional Research.",
    "sumner": "Sumner, P., Vivian-Griffiths, S., Boivin, J., et al. (2014). The association between "
    "exaggeration in health related science news and academic press releases. BMJ, 349, g7015.",
    "adams": "Adams, R. C., Sumner, P., Vivian-Griffiths, S., et al. (2017). How readers understand causal "
    "and correlational expressions used in news headlines. Journal of Experimental Psychology: Applied, "
    "23(1), 1-14.",
    "schwitzer": "Schwitzer, G. (2008). How do US journalists cover treatments, tests, products, and "
    "procedures? An evaluation of 500 stories. PLoS Medicine, 5(5), e95.",
    "krippendorff": "Krippendorff, K. (2004). Content analysis: An introduction to its methodology (2nd ed.). Sage.",
}

_CALL = re.compile(r"\bsc\.([a-z_]+)\(")


def methods_text(
    code: Iterable[str],
    *,
    n: int | None = None,
    lang: str = "en",
    methods: Mapping[str, tuple[str, str, tuple[str, ...]]] = METHODS,
    references: Mapping[str, str] = REFERENCES,
) -> str:
    """Draft the methods section (Markdown) of what the recorded ``code`` did, with its references.

    ``n`` is the number of posts analysed.
    """
    es = lang == "es"
    seen: list[str] = []
    for line in code:
        for name in _CALL.findall(line):
            if name in methods and name not in seen:
                seen.append(name)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    tool = (
        f"El análisis se hizo con scicomm {__version__} (Python) el {today}"
        if es
        else f"The analysis was made with scicomm {__version__} (Python) on {today}"
    )
    if n is not None:
        tool += f", sobre {n:,} publicaciones." if es else f", on {n:,} posts."
    else:
        tool += "."
    lines = ["## Métodos" if es else "## Methods", "", tool]
    keys: list[str] = []
    sentences = []
    for name in seen:
        sentence_es, sentence_en, refs = methods[name]
        sentences.append(sentence_es if es else sentence_en)
        keys += [k for k in refs if k not in keys]
    if sentences:
        lines += ["", " ".join(sentences)]
    lines += [
        "",
        "El código que reproduce el análisis se publica como material complementario."
        if es
        else "The code that reproduces the analysis is published as supplementary material.",
        "",
        "## Referencias" if es else "## References",
        "",
    ]
    lines += [f"- {r}" for r in sorted([references[k] for k in keys] + [CITATION])]
    return "\n".join(lines) + "\n"
