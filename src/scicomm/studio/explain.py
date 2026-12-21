"""What each result means, how to report it in a paper, and what to say about its limits.

For people who do not program and must write a paper: next to each table the
studio explains what it measures, gives a sentence to adapt for the results
section, and lists the limitations a reviewer will ask about. The same texts
go into the Word draft (:mod:`scicomm.studio.draft`).

Many scicomm results have one row per post. A paper reports them summed up:
:data:`SUMMARY` turns each into the table a paper shows (the share of posts
with each feature, the count per voice, the median per platform).
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from typing import NamedTuple

import pandas as pd

from .._core.paper import Measure

__all__ = ["EXPLAIN", "MEASURE", "SUMMARY", "Explanation", "function_of", "functions_by_name", "summarise"]


class Explanation(NamedTuple):
    """Title, meaning, how to report and limits of one analysis, in Spanish and English."""

    title_es: str
    title_en: str
    what_es: str
    what_en: str
    report_es: str
    report_en: str
    limits_es: str
    limits_en: str

    def get(self, part: str, lang: str) -> str:
        """Return one part (``title``, ``what``, ``report``, ``limits``) in the language."""
        return getattr(self, f"{part}_{'es' if lang == 'es' else 'en'}")


_RULES = ("Se detecta con reglas sobre el texto: acierta con lo explícito y pierde la ironía, lo implícito y "
          "las formulaciones raras. Valida una muestra a mano y da el acuerdo.",
          "It is detected with rules on the text: it gets what is explicit and misses irony, implicit meaning and "
          "unusual wording. Check a sample by hand and report the agreement.")  # fmt: skip
_SAMPLE = ("Las publicaciones reunidas dependen de la búsqueda y de lo que cada plataforma deja ver; no son una "
           "muestra aleatoria de la conversación.",
           "The posts gathered depend on the search and on what each platform lets you see; they are not a random "
           "sample of the conversation.")  # fmt: skip

EXPLAIN: dict[str, Explanation] = {
    "engagement": Explanation(
        "Interacción", "Engagement",
        "Cuánta respuesta tuvo cada publicación (me gusta, compartidos, comentarios), como percentil dentro de su "
        "plataforma, porque las escalas no se pueden comparar entre plataformas.",
        "How much response each post had (likes, shares, comments), as a percentile within its platform, because "
        "the scales cannot be compared across platforms.",
        "«La mediana de interacciones fue … en Bluesky y … en YouTube».",
        "\"The median number of interactions was … on Bluesky and … on YouTube.\"",
        "Las cifras son las del día de descarga y siguen cambiando; las cuentas grandes reciben más por serlo. "
        + _SAMPLE[0],
        "The figures are those of the download day and keep changing; large accounts get more for being large. "
        + _SAMPLE[1],
    ),
    "over_time": Explanation(
        "Publicaciones en el tiempo", "Posts over time",
        "Cuántas publicaciones hay en cada periodo: cuándo sube y baja la conversación.",
        "How many posts there are in each period: when the conversation rises and falls.",
        "«La conversación alcanzó su máximo en … con n publicaciones».",
        "\"The conversation peaked in … with n posts.\"",
        "Los periodos más recientes pueden estar incompletos, y las plataformas limitan cuánto pasado dejan ver.",
        "The latest periods may be incomplete, and platforms limit how far back they let you see.",
    ),
    "compare": Explanation(
        "Comparación entre grupos", "Comparison between groups",
        "Compara la mediana de un grupo con la de referencia y da el tamaño de la diferencia (delta de Cliff), "
        "que no depende de que los datos sigan una distribución normal.",
        "Compares each group's median with the reference group's and gives the size of the difference (Cliff's "
        "delta), which does not require normally distributed data.",
        "«Las publicaciones con afirmaciones causales tuvieron más interacción (delta de Cliff = …, efecto …)».",
        "\"Posts with causal claims had more engagement (Cliff's delta = …, … effect).\"",
        "Muestra asociación, no causa: otras diferencias entre los grupos pueden explicar el resultado.",
        "It shows association, not cause: other differences between the groups may explain the result.",
    ),
    "science_links": Explanation(
        "Enlaces a investigación", "Links to research",
        "Qué publicaciones enlazan a un artículo científico (DOI, arXiv, PubMed) y de qué tipo.",
        "Which posts link to a scientific paper (DOI, arXiv, PubMed) and of what kind.",
        "«El x % de las publicaciones enlazaba a investigación, sobre todo mediante DOI».",
        "\"x% of the posts linked to research, mostly through DOIs.\"",
        "Los enlaces acortados o a notas de prensa no cuentan como investigación aunque lleven a ella.",
        "Shortened links and links to press releases do not count as research even when they lead to it.",
    ),
    "cited_research": Explanation(
        "Investigación citada", "Research cited",
        "Los artículos científicos enlazados, con sus datos de OpenAlex (revista, año, acceso abierto, citas).",
        "The scientific papers linked, with their OpenAlex data (journal, year, open access, citations).",
        "«Las publicaciones citaron n artículos; el más citado fue …».",
        "\"The posts cited n papers; the most cited was ….\"",
        "Solo se encuentran los artículos con identificador; la cobertura de OpenAlex varía por campo.",
        "Only papers with an identifier are found; OpenAlex coverage varies by field.",
    ),
    "claim_strength": Explanation(
        "Fuerza de las afirmaciones", "Claim strength",
        "Si cada publicación afirma causalidad, la matiza o no afirma nada, si da consejos y si extrapola de "
        "animales a humanos, según Sumner et al. (2014).",
        "Whether each post claims causation, hedges it or claims nothing, whether it gives advice and whether it "
        "extrapolates from animals to humans, following Sumner et al. (2014).",
        "«El x % de las publicaciones hacía afirmaciones causales y el y % las matizaba».",
        "\"x% of the posts made causal claims and y% hedged them.\"",
        _RULES[0],
        _RULES[1],
    ),
    "claims": Explanation(
        "Afirmaciones verificables", "Checkable claims",
        "Las frases que afirman algo comprobable (cifras, comparaciones, causas), con su puntuación.",
        "The sentences that state something checkable (figures, comparisons, causes), with their score.",
        "«Se identificaron n afirmaciones verificables en m publicaciones».",
        "\"n checkable claims were identified in m posts.\"",
        _RULES[0],
        _RULES[1],
    ),
    "text_features": Explanation(
        "Rasgos del texto", "Text features",
        "Longitud, legibilidad, preguntas, cifras, emojis, etiquetas y enlaces de cada publicación.",
        "Length, readability, questions, numbers, emoji, hashtags and links of each post.",
        "«Las publicaciones tenían de media n palabras y una legibilidad de …».",
        "\"The posts had n words on average and a readability of ….\"",
        "Las fórmulas de legibilidad se hicieron para textos largos; en textos breves orientan pero no miden bien.",
        "Readability formulas were made for long texts; in short texts they give a hint but do not measure well.",
    ),
    "reproducibility_mentions": Explanation(
        "Menciones a la reproducibilidad", "Reproducibility mentions",
        "Si cada publicación menciona replicación, preregistro, datos o código abiertos, preprints, revisión por "
        "pares, diseño, tamaño de muestra o limitaciones.",
        "Whether each post mentions replication, preregistration, open data or code, preprints, peer review, "
        "study design, sample size or limitations.",
        "«Solo el x % de las publicaciones mencionaba las limitaciones del estudio».",
        "\"Only x% of the posts mentioned the study's limitations.\"",
        _RULES[0],
        _RULES[1],
    ),
    "reproducibility_profile": Explanation(
        "Perfil de las cuentas", "Account profile",
        "Para cada cuenta, el porcentaje de sus publicaciones que menciona cada aspecto de la reproducibilidad.",
        "For each account, the share of its posts that mentions each aspect of reproducibility.",
        "«Las cuentas institucionales mencionaron más a menudo el diseño del estudio».",
        "\"Institutional accounts mentioned the study design more often.\"",
        "Las cuentas con pocas publicaciones dan porcentajes extremos; fija un mínimo antes de compararlas.",
        "Accounts with few posts give extreme percentages; set a minimum before comparing them.",
    ),
    "health_news_criteria": Explanation(
        "Criterios de calidad en salud", "Health news quality criteria",
        "Cuántos de los criterios de Schwitzer (2008) cumple cada pieza: costes, beneficios cuantificados, daños, "
        "calidad de la evidencia, fuentes independientes, conflictos de interés, alternativas, disponibilidad.",
        "How many of Schwitzer's (2008) criteria each piece meets: costs, quantified benefits, harms, quality of "
        "evidence, independent sources, conflicts of interest, alternatives, availability.",
        "«Las piezas cumplían de mediana k de los 9 criterios; los daños se mencionaron en el x %».",
        "\"Pieces met a median of k of the 9 criteria; harms were mentioned in x%.\"",
        "Los criterios se pensaron para noticias de tratamientos; en otros temas algunos no aplican. " + _RULES[0],
        "The criteria were designed for news about treatments; on other topics some do not apply. " + _RULES[1],
    ),
    "quotes": Explanation(
        "Citas directas", "Direct quotes",
        "Las citas entre comillas, quién las dice y qué papel tiene (autor del estudio, experto, industria…).",
        "The quotes in quotation marks, who says them and their role (study author, expert, industry…).",
        "«Se encontraron n citas directas; el x % eran de los propios autores del estudio».",
        "\"n direct quotes were found; x% came from the study's own authors.\"",
        "Las citas indirectas («según…») y los nombres sin cargo se pierden o se clasifican mal. " + _RULES[0],
        "Indirect quotes (\"according to…\") and names without a role are missed or misclassified. " + _RULES[1],
    ),
    "voices": Explanation(
        "Voces por pieza", "Voices per piece",
        "Cuántas voces tiene cada pieza y de qué tipo: independientes, autores, industria, oficiales, pacientes.",
        "How many voices each piece has and of what kind: independent, authors, industry, officials, patients.",
        "«Solo el x % de las piezas incluía una voz independiente».",
        "\"Only x% of the pieces included an independent voice.\"",
        _RULES[0],
        _RULES[1],
    ),
    "gender_balance": Explanation(
        "Equilibrio de género de las fuentes", "Gender balance of sources",
        "Qué proporción de las fuentes citadas son mujeres, deducido del nombre de pila.",
        "What share of the sources quoted are women, inferred from first names.",
        "«Las mujeres fueron el x % de las fuentes con género identificable».",
        "\"Women were x% of the sources whose gender could be identified.\"",
        "Deducir el género del nombre falla con nombres ambiguos o poco frecuentes y no recoge la identidad de "
        "las personas; dilo en el artículo.",
        "Inferring gender from names fails with ambiguous or rare names and does not capture people's identity; "
        "say so in the paper.",
    ),
    "named_institutions": Explanation(
        "Instituciones mencionadas", "Institutions named",
        "Qué universidades, centros y organismos se nombran y cuántas veces.",
        "Which universities, centres and agencies are named and how often.",
        "«Las instituciones más mencionadas fueron A (n), B (n) y C (n)».",
        "\"The most mentioned institutions were A (n), B (n) and C (n).\"",
        "Solo se reconocen las instituciones de la lista incluida y sus variantes; las siglas ambiguas pueden "
        "confundirse.",
        "Only institutions in the included list and their variants are recognised; ambiguous acronyms may be "
        "confused.",
    ),
    "reliability": Explanation(
        "Fiabilidad entre codificadores", "Inter-coder reliability",
        "Cuánto coinciden las personas que codificaron, corregido por el azar (alfa de Krippendorff).",
        "How much the coders agree, corrected for chance (Krippendorff's alpha).",
        "«La fiabilidad fue alta (α de Krippendorff = …)»; α ≥ 0,80 es aceptable, ≥ 0,667 provisional.",
        "\"Reliability was high (Krippendorff's α = …)\"; α ≥ 0.80 is acceptable, ≥ 0.667 tentative.",
        "Con categorías raras alfa puede ser bajo aunque casi todo coincida; da también el acuerdo simple.",
        "With rare categories alpha can be low even when almost everything agrees; also give simple agreement.",
    ),
}  # fmt: skip


def _shares(df: pd.DataFrame) -> pd.DataFrame:
    """Share of posts with each yes/no feature, highest first."""
    flags = [c for c in df.columns if df[c].dtype == bool]
    out = pd.DataFrame(
        {"feature": [c.replace("_", " ") for c in flags], "share": [df[c].mean() for c in flags]}
    )
    out["posts"] = [int(df[c].sum()) for c in flags]
    return out.sort_values("share", ascending=False, ignore_index=True)


def _levels(column: str) -> Callable[[pd.DataFrame], pd.DataFrame]:
    def count(df: pd.DataFrame) -> pd.DataFrame:
        n = df[column].value_counts()
        return pd.DataFrame(
            {column.replace("_", " "): n.index, "posts": n.to_numpy(), "share": (n / n.sum()).to_numpy()}
        )

    return count


def _by_platform(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("platform")["interactions"]
    return pd.DataFrame({"posts": g.size(), "median": g.median(), "mean": g.mean()}).reset_index()


def _features(df: pd.DataFrame) -> pd.DataFrame:
    numbers = [c for c in df.select_dtypes("number").columns]
    return pd.DataFrame({
        "feature": [c.replace("_", " ") for c in numbers],
        "mean": [df[c].mean() for c in numbers],
        "median": [df[c].median() for c in numbers],
    })  # fmt: skip


def _sum_by(column: str, value: str | None = None) -> Callable[[pd.DataFrame], pd.DataFrame]:
    def total(df: pd.DataFrame) -> pd.DataFrame:
        s = df.groupby(column)[value].sum() if value else df.groupby(column).size()
        return s.rename("n").sort_values(ascending=False).reset_index()

    return total


def _periods(df: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(df.groupby("period", as_index=False)["posts"].sum()) if "posts" in df else df


# How each per-post result becomes the table a paper shows.
SUMMARY: dict[str, Callable[[pd.DataFrame], pd.DataFrame]] = {
    "engagement": _by_platform,
    "claim_strength": _levels("claim_level"),
    "science_links": _shares,
    "reproducibility_mentions": _shares,
    "health_news_criteria": _shares,
    "voices": _shares,
    "text_features": _features,
    "quotes": _sum_by("voice"),
    "named_institutions": _sum_by("institution", "mentions"),
    "over_time": _periods,
}

# What the paper reports from each (summed-up) table.
MEASURE: dict[str, Measure] = {
    "engagement": Measure(value="median", label="platform", words=("la mediana de interacciones", "median interactions")),
    "claim_strength": Measure(value="share", label="claim level", share=True, words=("proporción de publicaciones", "share of posts")),
    "science_links": Measure(value="share", label="feature", share=True, words=("proporción de publicaciones", "share of posts")),
    "reproducibility_mentions": Measure(value="share", label="feature", share=True, words=("proporción de publicaciones", "share of posts")),
    "health_news_criteria": Measure(value="share", label="feature", share=True, words=("proporción de piezas", "share of pieces")),
    "voices": Measure(value="share", label="feature", share=True, words=("proporción de piezas", "share of pieces")),
    "text_features": Measure(value="mean", label="feature", sentence=False, figure=False),
    "quotes": Measure(value="n", label="voice"),
    "named_institutions": Measure(value="n", label="institution", words=("menciones", "mentions")),
    "over_time": Measure(value="posts", words=("el número de publicaciones", "the number of posts")),
    "compare": Measure(value="median", words=("la mediana", "the median")),
    "reproducibility_profile": Measure(value="units", label="author_handle", figure=False, words=("publicaciones", "posts")),
    "claims": Measure(value="score", label="sentence", figure=False, words=("puntuación", "score")),
    "gender_balance": Measure(value="share_women", share=True, sentence=False, figure=False),
    "reliability": Measure(sentence=False, figure=False),
}  # fmt: skip


def summarise(function: str | None, table: pd.DataFrame | pd.Series) -> pd.DataFrame | pd.Series:
    """Return the table a paper shows for a result of ``function`` (the result itself when already summed up)."""
    make = SUMMARY.get(function or "")
    if make is None or not isinstance(table, pd.DataFrame) or table.empty:
        return table
    try:
        return make(table)
    except (KeyError, TypeError, ValueError):
        return table


_CALL = re.compile(r"^\s*(\w+)\s*=\s*sc\.([a-z_]+)\(")


def function_of(code: str) -> str | None:
    """Return the scicomm function a line of recorded code calls first, or ``None``."""
    m = re.search(r"\bsc\.([a-z_]+)\(", code)
    return m.group(1) if m else None


def functions_by_name(code: Iterable[str]) -> dict[str, str]:
    """Return, for each variable the recorded code assigns, the function that made it."""
    out: dict[str, str] = {}
    for line in code:
        m = _CALL.match(line)
        if m:
            out[m.group(1)] = m.group(2)
    return out
