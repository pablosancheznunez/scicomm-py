# ruff: noqa: E501
"""Exaggeration in science news, and the quality criteria of health news.

Most exaggeration in health news is already in the press release (Sumner et
al., 2014, BMJ): causal claims from correlational studies, advice to readers
the study does not support, and conclusions about people from studies in
animals or cells. scicomm measures these three, and more:

* :func:`claim_strength` reads how strongly each piece claims: the strongest
  causal language (``none`` < ``correlational`` < ``hedged`` < ``causal``,
  after Adams et al., 2017), advice, animal and cell research and whether
  people are spoken of, relative risks without absolute ones, boosters
  ("demuestra", "breakthrough") and hedges ("podría", "suggests"), with the
  sentences that show it.
* :func:`exaggeration` compares each piece with the press release it covers
  (:func:`scicomm.release_coverage`): did it make the claim stronger, add
  advice, turn mice into people, add boosters?
* :func:`overclaiming` compares each piece with what the study did
  (:func:`scicomm.study_practices`): causal claims from observational studies,
  human claims from animal or cell studies.
* :func:`health_news_criteria` applies, by rules, the criteria of health news
  quality used by HealthNewsReview.org and Media Doctor (costs, benefits
  quantified, harms, quality of evidence, independent sources, conflicts of
  interest, alternatives, availability, reliance on the release); code the
  rest with people or a model and :func:`scicomm.codebooks.health_news`.

Rules find words, not meaning: validate them on a sample with people
(:func:`scicomm.validation_kit`) before reporting.
"""

from __future__ import annotations

import re
from typing import Any

import pandas as pd

from ._core.columns import said
from .reproducibility import _fold

__all__ = [
    "CLAIM_CUES",
    "CLAIM_LEVELS",
    "claim_strength",
    "exaggeration",
    "health_news_criteria",
    "overclaiming",
]

CLAIM_LEVELS = ["none", "correlational", "hedged", "causal"]

# Patterns run on folded text (lowercase, without accents), in Spanish, English, Catalan and Portuguese.
# Finite forms of verbs of effect: "reduce", "redujo", "ha reducido", "reduces", "cut", "redueix", "reduz".
_FINITE = (
    r"(?:reduce|reducen|redujo|redujeron|disminuye|disminuyen|disminuyo|aumenta|aumentan|aumentaron|eleva|"
    r"elevan|mejora|mejoran|mejoro|empeora|empeoran|previene|previenen|previno|protege|protegen|protegio|provoca|"
    r"provocan|provoco|causan|causo|desencadena|desencadenan|curan|frena|frenan|ralentiza|"
    r"ralentizan|revierte|revierten|evita|evitan|duplica|duplican|triplica|alarga|alargan|acorta|acortan|dana|danan|"
    r"(?:ha|han|habia|habian) (?:reducido|disminuido|aumentado|mejorado|prevenido|protegido|provocado|causado|"
    r"curado|frenado|revertido|evitado|duplicado)|"
    r"reduces|reduced|increases|increased|lowers|lowered|raises|raised|boosts|boosted|cuts|prevents|prevented|"
    r"protects|protected|causes|caused|triggers|triggered|leads to|led to|cures|cured|slows|slowed|reverses|reversed|"
    r"halves|halved|doubles|doubled|improves|improved|worsens|worsened|damages|damaged|"
    r"redueix|redueixen|augmenta|augmenten|millora|milloren|preve|prevenen|provoca|provoquen|"
    r"reduz|reduzem|aumentam|melhora|melhoram|previne|previnem|provocam|diminui|diminuem)"
)
# Without accents, some verbs are written like a noun or an adjective: "aumentó" and "el aumento", "causa" and
# "a causa de", "coma" and "en coma". After one of these words they are nouns.
_NOT_NOUN = "".join(
    rf"(?<!\b{w} )" for w in ("el", "la", "un", "una", "al", "del", "su", "de", "a", "en", "como", "sin")
)
_VERB_OR_NOUN = rf"{_NOT_NOUN}(?:aumento|causa|cura|freno)"
# Base forms after a modal: "puede reducir", "may reduce", "pot reduir", "pode reduzir".
_BASE = (
    r"(?:reducir|disminuir|aumentar|elevar|mejorar|empeorar|prevenir|proteger|provocar|causar|desencadenar|curar|"
    r"frenar|ralentizar|revertir|evitar|retrasar|duplicar|alargar|acortar|danar|ayudar a|"
    r"reduce|increase|lower|raise|boost|cut|prevent|protect|cause|trigger|lead to|cure|slow|reverse|halve|double|"
    r"improve|worsen|damage|help|reduir|augmentar|millorar|prevenir|provocar|reduzir|melhorar|prevenir|causar)"
)
# A claim about effects is only counted in a sentence about research or health.
_ABOUT = re.compile(
    r"\b(?:estudi\w*|investigaci\w*|investigador\w*|cientific\w*|ensayo\w*|trabajo publicado|publicad[oa]s? en|"
    r"revista|resultados|hallazgo\w*|datos|analisis|riesgo|enfermedad\w*|sintoma\w*|salud|cancer|tumor\w*|"
    r"demencia|alzheimer|diabetes|infecci\w*|virus|vacuna\w*|farmaco\w*|medicamento\w*|tratamiento\w*|terapia\w*|"
    r"ictus|infartos?|depresion|ansiedad|hipertension|tension arterial|colesterol|cardiovascular\w*|"
    r"pacientes|mortalidad|muerte\w*|dieta|consumo|ejercicio|sueno|obesidad|corazon|cerebr\w*|celulas|genes?|"
    r"study|studies|research\w*|scientist\w*|trial\w*|findings?|results|data|risk|disease\w*|health|patients|"
    r"dementia|infection\w*|virus(?:es)?|symptoms?|illness\w*|medicines?|medications?|obesity|depression|"
    r"anxiety|strokes?|heart (?:attacks?|disease|failure)|blood pressure|cholesterol|tumou?rs?|"
    r"drug\w*|treatment\w*|therap\w*|vaccine\w*|mortality|deaths?|diet|exercise|sleep|brain|cells?|"
    r"estudi|recerca|risc|malaltia|estudo|pesquisa|risco|doenca|saude)\b"
)
CLAIM_CUES: dict[str, re.Pattern[str]] = {
    "correlational": re.compile(
        r"\bse (?:asocia|asocian|relaciona|relacionan|vincula|vinculan)\b|\basociad[oa]s? (?:a|con)\b|"
        r"\brelacionad[oa]s? con\b|\bvinculad[oa]s? (?:a|con)\b|\bcorrelaci\w*|\bcorrelat\w*|"
        r"\bassociated with\b|\blinked (?:to|with)\b|\btied to\b|\bcorrelated\b|\bassociation (?:between|with)\b|"
        r"\bmas probabilidades de\b|\bmore likely to\b|\bless likely to\b|\bmenos probabilidades de\b|"
        r"\bs'associa\b|\bassociad[oa]s? (?:a|com)\b|\bassocia(?:-se|m-se)\b|\bmes risc de\b|\bmayor riesgo de\b|"
        r"\bmenor riesgo de\b|\bhigher risk of\b|\blower risk of\b|\bgreater risk of\b|\bmaior risco de\b"
    ),
    "hedged": re.compile(
        rf"\b(?:puede|pueden|podria|podrian|podra|podran|parece|parecen|could|may|might|can|pot|poden|podrien|pode|"
        rf"podem|poderia|poderiam)\s+(?:\w+\s+)?{_BASE}\b"
    ),
    "causal": re.compile(rf"\b(?:{_FINITE}|{_VERB_OR_NOUN})\b"),
    "advice": re.compile(
        r"\b(?:se recomienda|se aconseja|recomiendan|aconsejan|recomienda (?:a la poblacion|a los|que|no|evitar|tomar|"
        r"consumir|hacer|limitar|reducir)|(?:deberiamos|debemos|deberia|deberian|debe|deben) (?:comer|tomar|evitar|"
        r"hacer|dormir|beber|reducir|limitar|consumir|vacunarse|caminar|practicar)|"
        r"\b(?:tome|evite|consuma|beba|practique|duerma|camine|reduzca|vacunese)\b|"
        rf"{_NOT_NOUN}\b(?:coma|limite)\b|"
        r"(?:people|you|we|patients|everyone|adults) should|should (?:eat|take|avoid|drink|exercise|sleep|limit|reduce|"
        r"get)|we recommend|is recommended|are advised|advise[sd]? (?:people|patients|adults)|"
        r"es recomana|cal (?:menjar|evitar|prendre)|recomenda-se|devem (?:comer|evitar|tomar))\b"
    ),
    "animal_or_cell": re.compile(
        r"\ben (?:ratones|ratas|roedores|monos|primates|peces|moscas|gusanos|celulas|cultivos|organoides|"
        r"animales|modelos animales|laboratorio)\b|\bin (?:mice|rats|rodents|monkeys|primates|fish|flies|worms|"
        r"cells|cell cultures|organoids|animals|animal models|the lab|vitro)\b|\bratones\b|\bmice\b|\bratas\b|"
        r"\brats\b|\bin vitro\b|\bpez cebra\b|\bzebrafish\b|\bratolins\b|\bratos\b|\bcamundongos\b|"
        r"\bmodelos? animal\w*|\banimal models?\b|\bcelulas humanas en\b"
    ),
    "humans": re.compile(
        r"\b(?:personas|pacientes|humanos|seres humanos|poblacion|mujeres|hombres|ninos|adultos|ancianos|mayores|"
        r"enfermos|people|patients|humans|population|women|men|children|adults|older adults|persones|pacients|"
        r"pessoas|doentes|humanos)\b"
    ),
    "relative_risk": re.compile(
        r"\b(?:reduce|reducen|aumenta|aumentan|disminuye|eleva|multiplica|baja|reduces|increases|raises|lowers|"
        r"cuts|halves|redueix|augmenta|reduz|aumenta)\b[^.]{0,40}\b(?:el|un|en un|hasta un|the|by|a|em|o)?\s*"
        r"(?:riesgo|risk|risc|risco|probabilidad|probability|chances?)?[^.]{0,20}\b\d+(?:[.,]\d+)?\s?%|"
        r"\b\d+(?:[.,]\d+)?\s?(?:veces|times|vegades|vezes) (?:mas|menos|more|less|mes|mais|menys)\b|"
        r"\b(?:el doble|la mitad|double|twice|half|el triple|triple) (?:de |the |of )?(?:riesgo|risk|probabilidad)"
    ),
    "absolute_risk": re.compile(
        r"\b\d+(?:[.,]\d+)? de cada \d+|\b\d+ (?:in|out of|of every) \d+\b|\b\d+ (?:per|por) (?:cada )?\d[\d.,]*\b|"
        r"\bde \d+(?:[.,]\d+)? ?% a (?:un |el )?\d+(?:[.,]\d+)? ?%|\bfrom \d+(?:[.,]\d+)? ?% to \d+(?:[.,]\d+)? ?%|"
        r"\briesgo absoluto\b|\babsolute risk\b|\bnumero necesario a tratar\b|\bnumber needed to treat\b|"
        r"\b\d+ de cada \d+\b|\bd'entre cada \d+\b|\b\d+ em cada \d+\b"
    ),
    "booster": re.compile(
        r"\b(?:(?:el estudio |la investigacion |los resultados |el trabajo )?(?:demuestra|demuestran|ha demostrado|"
        r"han demostrado|demostro|demostraron) que|prueba que|confirma que|revolucionari\w*|milagros[oa]s?|"
        r"cura definitiva|avance historico|sin precedentes|game.?changer|breakthrough|proves? that|proven to|miracle|"
        r"revolutionary|unprecedented|cambia(?:ra)? (?:todo|para siempre)|demostra que|prova que|milagre)\b"
    ),
    "hedge": re.compile(
        r"\b(?:sugiere|sugieren|podria|podrian|quizas|quiza|tal vez|posiblemente|probablemente|preliminar\w*|"
        r"suggests?|suggested|may|might|could|possibly|probably|preliminary|suggereix|potser|sugere\w*|poderia\w*|"
        r"talvez|provavelmente|se necesitan mas estudios|more research is needed)\b"
    ),
}

_SENT = re.compile(r"(?<=[.!?…])\s+")


def _strength(sentence: str) -> str:
    if not _ABOUT.search(sentence):
        return "none"
    if CLAIM_CUES["causal"].search(sentence) and not CLAIM_CUES["hedged"].search(sentence):
        return "causal"
    if CLAIM_CUES["hedged"].search(sentence):
        return "hedged"
    if CLAIM_CUES["correlational"].search(sentence):
        return "correlational"
    return "none"


def claim_strength(x: pd.DataFrame, *, text: str = "text", title: str | None = "title") -> pd.DataFrame:
    """How strongly each piece claims, by rules, with the sentences that show it.

    Parameters
    ----------
    x
        Pieces with ``unit_id`` and a text column (and a title, read first:
        headlines exaggerate most).
    text, title
        Columns to read.

    Returns
    -------
    pandas.DataFrame
        One row per piece: ``claim_level`` (strongest causal language:
        ``none``, ``correlational``, ``hedged``, ``causal``), ``title_level``
        (that of the headline), ``advice``, ``animal_or_cell``, ``humans``,
        ``animal_to_human`` (animal or cell research and conclusions about
        people in the same sentence, or without saying the research was in
        animals in the headline), ``relative_risk``, ``absolute_risk``,
        ``relative_only`` (relative risks and no absolute ones),
        ``booster``, ``hedge`` and ``evidence`` (up to three sentences).

    """
    rows = []
    for r in x.to_dict("records"):
        head = said(r.get(title)) if title else ""
        body = said(r.get(text))
        sentences = [s for s in _SENT.split(f"{head}. {body}" if head else body) if s.strip()]
        folded = [_fold(s) for s in sentences]
        whole = " ".join(folded)
        levels = [_strength(s) for s in folded]
        best = max(levels, key=CLAIM_LEVELS.index, default="none")
        fh = _fold(head)
        animal = bool(CLAIM_CUES["animal_or_cell"].search(whole))
        a2h = any(
            CLAIM_CUES["animal_or_cell"].search(s) and CLAIM_CUES["humans"].search(s) for s in folded
        ) or (
            animal and bool(head) and not CLAIM_CUES["animal_or_cell"].search(fh) and _strength(fh) != "none"
        )
        rel = bool(CLAIM_CUES["relative_risk"].search(whole))
        ab = bool(CLAIM_CUES["absolute_risk"].search(whole))
        ev = [s.strip() for s, lv in zip(sentences, levels, strict=True) if lv == best and lv != "none"][:3]
        rows.append(
            {
                "unit_id": r.get("unit_id"),
                "claim_level": best,
                "title_level": _strength(fh) if head else None,
                "advice": bool(CLAIM_CUES["advice"].search(whole)),
                "animal_or_cell": animal,
                "humans": bool(CLAIM_CUES["humans"].search(whole)),
                "animal_to_human": bool(a2h),
                "relative_risk": rel,
                "absolute_risk": ab,
                "relative_only": rel and not ab,
                "booster": bool(CLAIM_CUES["booster"].search(whole)),
                "hedge": bool(CLAIM_CUES["hedge"].search(whole)),
                "evidence": " | ".join(ev) or None,
            }
        )
    if not rows:
        return pd.DataFrame(
            columns=[
                "unit_id",
                "claim_level",
                "title_level",
                "advice",
                "animal_or_cell",
                "humans",
                "animal_to_human",
                "relative_risk",
                "absolute_risk",
                "relative_only",
                "booster",
                "hedge",
                "evidence",
            ]
        )
    return pd.DataFrame(rows)


def exaggeration(coverage: pd.DataFrame, strengths: pd.DataFrame) -> pd.DataFrame:
    """Compare each piece's claims with those of the press release it covers.

    ``coverage`` is :func:`scicomm.release_coverage`; ``strengths`` is
    :func:`claim_strength` of releases and pieces together. Adds per link
    ``release_level``, ``piece_level``, ``stronger`` (the piece claims more
    strongly), ``weaker``, ``advice_added``, ``animal_to_human_added``,
    ``booster_added``, ``hedge_dropped`` and ``relative_only_added``; and
    ``exaggerated`` (any of stronger, advice, animal to human added).
    """
    s = strengths.astype({"unit_id": str}).drop_duplicates("unit_id").set_index("unit_id")
    out = coverage.copy()
    rel = s.reindex(out["release_id"].astype(str))
    pcs = s.reindex(out["unit_id"].astype(str))
    rank = {v: i for i, v in enumerate(CLAIM_LEVELS)}
    rl = rel["claim_level"].map(rank).to_numpy()
    pl = pcs["claim_level"].map(rank).to_numpy()
    out["release_level"] = rel["claim_level"].to_numpy()
    out["piece_level"] = pcs["claim_level"].to_numpy()
    out["stronger"] = pl > rl
    out["weaker"] = pl < rl

    def added(col: str) -> Any:
        return (
            pcs[col].eq(True).fillna(False).astype(bool).to_numpy()
            & ~rel[col].eq(True).fillna(False).astype(bool).to_numpy()
        )

    out["advice_added"] = added("advice")
    out["animal_to_human_added"] = added("animal_to_human")
    out["booster_added"] = added("booster")
    out["relative_only_added"] = added("relative_only")
    out["hedge_dropped"] = (
        rel["hedge"].eq(True).fillna(False).astype(bool).to_numpy()
        & ~pcs["hedge"].eq(True).fillna(False).astype(bool).to_numpy()
    )
    out["exaggerated"] = out["stronger"] | out["advice_added"] | out["animal_to_human_added"]
    return out


_OBSERVATIONAL = {"observational", "survey", "qualitative", "simulation"}
_NOT_HUMAN = {"animal", "in_vitro"}


def overclaiming(cited: pd.DataFrame, strengths: pd.DataFrame, practices: pd.DataFrame) -> pd.DataFrame:
    """Compare each piece's claims with the design of the study it cites.

    ``cited`` is :func:`scicomm.cited_research` (``unit_id`` and the work's
    ``doi`` or ``openalex_id``), ``strengths`` :func:`claim_strength` of the
    pieces and ``practices`` :func:`scicomm.study_practices` of the works.
    Returns per piece and work: ``design_type``, ``claim_level``,
    ``causal_from_observational`` (causal language about an observational,
    survey, qualitative or simulation study), ``human_from_animal`` (a study
    in animals or cells, and the piece speaks of people without saying so in
    the same sentence), ``advice`` and ``overclaim`` (any of them).
    """
    from .reproducibility import _work_id

    c = cited.copy()
    c["work"] = _work_id(c)
    p = practices.drop_duplicates("work").set_index("work")
    s = strengths.astype({"unit_id": str}).drop_duplicates("unit_id").set_index("unit_id")
    out = c[["unit_id", "work"]].astype({"unit_id": str}).drop_duplicates().reset_index(drop=True)
    out["design_type"] = out["work"].map(p["design_type"]) if "design_type" in p else None
    for col in ("claim_level", "animal_or_cell", "animal_to_human", "humans", "advice"):
        out[col] = out["unit_id"].map(s[col])
    design = out["design_type"].astype(str)
    out["causal_from_observational"] = design.isin(_OBSERVATIONAL) & (out["claim_level"] == "causal")
    out["human_from_animal"] = design.isin(_NOT_HUMAN) & (
        out["animal_to_human"].eq(True).fillna(False).astype(bool)
        | (
            out["humans"].eq(True).fillna(False).astype(bool)
            & ~out["animal_or_cell"].eq(True).fillna(False).astype(bool)
        )
    )
    out["advice"] = out["advice"].eq(True).fillna(False).astype(bool)
    out["overclaim"] = out["causal_from_observational"] | out["human_from_animal"]
    return out.drop(columns=["animal_or_cell", "animal_to_human", "humans"])


_HN = {
    "costs": r"\b(?:cuesta|coste|costo|precio|euros|dolares|financiad[oa] por la seguridad social|reembols\w*|"
    r"cost[s]?|price[sd]?|priced|afford\w*|insurance|cobertura|preu|custa|custo|preco)\b|[€$]\s?\d|\d\s?[€$]",
    "benefits_quantified": r"\b\d+(?:[.,]\d+)?\s?%|\b\d+ de cada \d+|\b\d+ (?:in|out of) \d+\b|\bnumber needed\b|"
    r"\bnumero necesario\b|\bdias? (?:mas|menos)\b|\bmeses (?:mas|menos)\b|\bmonths? (?:longer|more)\b",
    "harms": r"\befectos? (?:secundari|advers)\w*|\bside effects?\b|\badverse (?:events?|effects?)\b|\btoxicidad\b|"
    r"\btoxicity\b|\bcomplicaciones\b|\bcomplications\b|\bdanos?\b|\bharms?\b|\briesgos? del tratamiento\b|"
    r"\befectes secundaris\b|\befeitos (?:secundarios|adversos)\b|\bseguridad del\b|\bsafety\b",
    "alternatives": r"\balternativ\w*|\botros? (?:tratamientos?|farmacos|opciones|terapias)\b|\bother (?:treatments?|"
    r"drugs|options|therapies)\b|\bfrente a(?:l)? (?:tratamiento|placebo)\b|\bcompared (?:with|to)\b|"
    r"\ben comparacion con\b|\bstandard (?:of )?care\b|\btratamiento (?:habitual|estandar)\b",
    "availability": r"\b(?:disponible|aprobad\w*|autorizad\w*|comercializ\w*|en farmacias|llegara|llegue|"
    r"available|approved|approval|on the market|en el mercado|fda|ema|aemps|ensayos? en fase|phase [i1-3]+|"
    r"fase [i1-3]+|anys fins|anos? hasta|years away)\b",
}
_RX_HN = {k: re.compile(v) for k, v in _HN.items()}


def health_news_criteria(
    x: pd.DataFrame,
    *,
    mentions: pd.DataFrame | None = None,
    found_voices: pd.DataFrame | None = None,
    coverage: pd.DataFrame | None = None,
    text: str = "text",
) -> pd.DataFrame:
    """Health news quality criteria found by rules, per piece (HealthNewsReview.org, Media Doctor).

    Parameters
    ----------
    x
        Pieces with ``unit_id`` and text.
    mentions
        :func:`scicomm.reproducibility_mentions` of the pieces (for quality of
        evidence and conflicts of interest); computed if not given.
    found_voices
        :func:`scicomm.voices` of the pieces (for independent sources);
        computed if not given.
    coverage
        :func:`scicomm.churnalism`, to judge reliance on a press release.
    text
        Column with the text.

    Returns
    -------
    pandas.DataFrame
        One row per piece: ``costs``, ``benefits_quantified``, ``harms``,
        ``evidence_quality`` (design and limitations or uncertainty told),
        ``independent_sources``, ``conflicts``, ``alternatives``,
        ``availability``, ``beyond_release`` (does not copy half or more of a
        release; ``None`` when no release is known), ``n_met`` and
        ``share_met`` (of the criteria that apply). Disease mongering and
        true novelty need judgement: code them with people or a model
        (:func:`scicomm.codebooks.health_news`).

    """
    from .reproducibility import reproducibility_mentions
    from .voices import voices

    d = x.astype({"unit_id": str})
    m = mentions if mentions is not None else reproducibility_mentions(d)
    m = m.astype({"unit_id": str}).drop_duplicates("unit_id").set_index("unit_id")
    v = found_voices if found_voices is not None else voices(d)
    v = v.astype({"unit_id": str}).drop_duplicates("unit_id").set_index("unit_id")
    out = pd.DataFrame({"unit_id": d["unit_id"]})
    folded = [_fold(str(t)) for t in d[text].astype(object).fillna("")]
    for k, rx in _RX_HN.items():
        out[k] = [bool(rx.search(t)) for t in folded]
    out = out[["unit_id", "costs", "benefits_quantified", "harms"]].assign(
        evidence_quality=(
            out["unit_id"].map(m["study_design"]).eq(True).fillna(False).astype(bool)
            & (
                out["unit_id"].map(m["limitations"]).eq(True).fillna(False).astype(bool)
                | out["unit_id"].map(m["uncertainty"]).eq(True).fillna(False).astype(bool)
            )
        ),
        independent_sources=out["unit_id"].map(v["independent"]).eq(True).fillna(False).astype(bool),
        conflicts=out["unit_id"].map(m["funding_conflicts"]).eq(True).fillna(False).astype(bool),
        alternatives=out["alternatives"],
        availability=out["availability"],
    )
    if coverage is not None and "reuse" in coverage:
        worst = (
            coverage.astype({"unit_id": str}).groupby("unit_id")["reuse"].apply(lambda s: (s == "copy").any())
        )
        out["beyond_release"] = out["unit_id"].map(~worst).astype("object")
    else:
        out["beyond_release"] = None
    crit = [c for c in out.columns if c != "unit_id"]
    known = out[crit].notna().sum(axis=1)
    out["n_met"] = out[crit].eq(True).fillna(False).astype(bool).sum(axis=1)
    out["share_met"] = (out["n_met"] / known).round(3)
    return out.reset_index(drop=True)
