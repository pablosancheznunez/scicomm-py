# ruff: noqa: E501
"""Reproducibility and open science in science communication.

Three questions, for news, press releases and posts alike:

1. **What does the piece tell readers about reproducibility?**
   :func:`reproducibility_mentions` finds, with transparent rules in Spanish
   and English, mentions of replication (done, failed, needed), the
   replication crisis, preregistration, open data, open code, open access,
   preprints and peer review, the design and sample of the study, its
   limitations and statistical uncertainty, independent experts, funding and
   conflicts of interest, novelty claims, the source, and retractions. Each
   mention keeps the words that matched. :func:`transparency` and
   :func:`reproducibility_profile` summarise them by outlet, platform or
   period. ``codebooks.reproducibility()`` codes the same with people or
   models, and :func:`scicomm.evaluate` tells how far the rules can be trusted.
2. **What did the study do?** :func:`study_practices` reads, for each work
   cited, whether it is open access or a preprint, its design and sample (from
   the abstract), whether it was registered, and whether data and code are
   shared (from the full text in PubMed Central, with rules in the spirit of
   ODDPub, Riedel et al. 2020), whether it was retracted, and how many later
   works that cite it speak of replicating it (OpenAlex).
3. **Does communication carry those practices to the public?**
   :func:`reproducibility_gap` puts both together, one row per piece, work
   and practice: ``reported`` (the study did it and the piece says so),
   ``unreported``, ``claimed`` (the piece says so; the study shows no sign of
   it) or ``absent``.

Rules find words, not meanings: validate them on a sample coded by people
before reporting prevalences, and read the evidence they keep.
"""

from __future__ import annotations

import json
import os
import re
import unicodedata
import warnings
import xml.etree.ElementTree as ET
from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np
import pandas as pd

from . import _net
from ._core import http
from ._core.columns import said
from .links import science_links
from .research import _openalex, _short, _work_id

__all__ = [
    "MENTIONS",
    "TRANSPARENCY_ITEMS",
    "availability",
    "gap_summary",
    "replications",
    "reproducibility_gap",
    "reproducibility_mentions",
    "reproducibility_profile",
    "rules_as_codes",
    "study_practices",
    "transparency",
    "validation_sample",
]


def _fold(text: str) -> str:
    """Lower case without accents, keeping the length so that matches point into the original text."""
    out = []
    for ch in text:
        base = unicodedata.normalize("NFKD", ch)[:1] or ch
        out.append(base.lower() if len(base.lower()) == 1 else ch)
    return "".join(out)


def _rx(*parts: str) -> re.Pattern[str]:
    return re.compile("|".join(parts))


# Patterns run on folded text (lower case, no accents), in Spanish and English.
MENTIONS: dict[str, re.Pattern[str]] = {
    "replication": _rx(
        r"\breplica(?:r|do|da|dos|das|ndo|cion|ciones|ble|bles|bilidad|ron|n)\b",
        r"\breplicat\w*|\breplicab\w*|\bnon-?replica\w*",
        r"\breproducib\w*|\breproducibilidad\b|\bresultados? reproducibles?\b",
        r"\bindependent(?:ly)? (?:confirm|verif|replicat|reproduc)\w*",
        r"\bconfirm\w* (?:by|in) (?:other|independent|later|further|previous) (?:studies|research|teams|groups|work)",
        r"\botros (?:estudios|equipos|grupos|trabajos) (?:ya )?(?:han |habian )?(?:confirmado|replicado|reproducido)",
        r"\bconfirmad\w* por otros (?:estudios|equipos|grupos|trabajos)",
    ),
    "replication_failed": _rx(
        r"fail\w* to (?:replicate|reproduce)|failure to (?:replicate|reproduce)|failed replication",
        r"(?:could|can) ?not be (?:replicated|reproduced)|did not replicate|does not replicate|not replicable",
        r"no (?:se )?(?:ha |han )?(?:podido|pudo|pudieron|logrado|lograron|conseguido|consiguieron) "
        r"(?:replicar|reproducir)",
        r"no se (?:ha |han )?(?:replicado|reproducido|podido replicar|podido reproducir)",
        r"replicacion(?:es)? fallida\w*|no (?:es|son|eran|era) replicables?",
    ),
    "replication_needed": _rx(
        r"(?:needs?|needed|requires?|required|must|should|awaits?|awaiting) (?:to )?(?:be )?"
        r"(?:replicated|reproduced|confirmed|independent confirmation|replication)",
        r"(?:hace|hacen|haran|hara) falta (?:replicar|confirmar|reproducir)|"
        r"(?:habra|habria|hay) que (?:replicar|confirmar|reproducir)",
        r"(?:deben|debera|deberan|deberia|deberian|tendran que|tiene que|tienen que) (?:ser )?"
        r"(?:replicad|confirmad|reproducid|replicar|confirmar|reproducir)\w*",
        r"(?:a falta de|pendiente\w* de|requiere\w*|necesita\w*) (?:su |una |nuevas? )?"
        r"(?:replicacion|confirmacion|reproduccion)",
        r"\bin larger (?:studies|trials|samples)|en (?:muestras|estudios|ensayos) (?:mas )?(?:grandes|amplios)",
    ),
    "reproducibility_debate": _rx(
        r"(?:replication|reproducibility|replicability) crisis",
        r"crisis de (?:la )?(?:replicacion|reproducibilidad|replicabilidad)",
        r"\bp-hacking\b|\bp hacking\b|\bpublication bias\b|\bsesgo de publicacion\b|\bciencia abierta\b|\bopen science\b",
        r"\bmetascien\w*|\bmeta-research\b|\bmetainvestigacion\b",
    ),
    "preregistration": _rx(
        r"\bpre-?regist\w*|\bprerregistr\w*|\bpre-?registr\w*",
        r"\bregistered reports?\b|\binformes? registrados?\b",
        r"\bregistered (?:in advance|beforehand|before (?:the study|data collection|it (?:began|started)))",
        r"\bregistrad\w* (?:previamente|de antemano|con antelacion|antes de (?:empezar|comenzar|iniciar))",
        r"clinicaltrials\.gov|\bnct\d{8}\b|\bisrctn\d*|\bprospero\b|aspredicted|osf\.io/[a-z0-9]{5}\b",
        r"\bregistro (?:publico )?de ensayos\b|\btrial registr\w*",
    ),
    "open_data": _rx(
        r"\b(?:data|datasets?|raw data|datos|base de datos|bases de datos)\b[^.]{0,70}?\b(?:publicly|openly|freely)"
        r" (?:available|accessible|shared|released)",
        r"\b(?:data|datasets?|datos|base de datos|bases de datos)\b[^.]{0,70}?\b(?:"
        r"available (?:online|to (?:other|all|any)|for (?:other|anyone|download))|"
        r"made (?:public|available)|released|shared openly|"
        r"(?:son|estan|seran|se han hecho|se hacen|quedan|han sido|se pondran) "
        r"(?:publicos|abiertos|accesibles|disponibles(?: publicamente| en abierto| para (?:otros|cualquier)| en linea)?)|"
        r"en abierto|en acceso abierto|de libre acceso|publicad\w* en abierto|compartid\w* (?:en abierto|libremente))",
        r"\bopen data\b|\bdatos abiertos\b|\bzenodo\b|\bfigshare\b|\bdryad\b|\bdataverse\b|\bopen science framework\b",
    ),
    "open_code": _rx(
        r"\b(?:code|source code|software|scripts?|codigo|codigo fuente|model weights|pesos del modelo)\b[^.]{0,60}?"
        r"\b(?:open[- ]source|publicly available|freely available|available (?:online|on github|to)|released|"
        r"abiert\w*|libre|publico|publicos|disponibles?|liberad\w*|compartid\w*|en github)",
        r"\bopen[- ]source\b|\bcodigo abierto\b|\bsoftware libre\b|github\.com|\bgithub\b|\bgitlab\b",
    ),
    "open_access": _rx(
        r"\bopen[- ]access\b|\bacceso abierto\b|\bfree to read\b|\bde (?:libre acceso|acceso libre|acceso gratuito)\b",
        r"\b(?:article|study|paper|articulo|estudio|trabajo)\b[^.]{0,40}?\b(?:freely available|"
        r"(?:is|esta|es) (?:free|gratuito|en abierto)|publicad\w* en abierto)",
    ),
    "preprint": _rx(
        r"\bpre-?prints?\b|\bprepublicacion\w*|\bpreimpresi\w*|\bpre-?publicad\w*",
        r"\bnot (?:yet )?(?:been )?peer[- ]reviewed\b|\bnot yet (?:been )?reviewed\b",
        r"(?:aun |todavia )?no (?:ha|han) (?:sido|pasado|superado|sido sometid\w* a)\w* (?:revisad\w* por pares|"
        r"(?:la |una )?revision (?:por|de) pares|(?:la |una )?revision (?:cientifica|de expertos))",
        r"\bsin (?:revision|revisar|haber sido revisad\w*) (?:por|de) pares\b|\bpendiente de revision\b",
        r"\bmedrxiv\b|\bbiorxiv\b|\barxiv\b|\bssrn\b|\bresearch square\b|\bpsyarxiv\b|\bsocarxiv\b|\bchemrxiv\b",
    ),
    "peer_reviewed": _rx(
        r"(?<!not )(?<!not yet )\bpeer[- ]reviewed\b|\bpeer review\b",
        r"(?<!no )(?<!sin )\brevisad\w* por (?:pares|expertos|otros (?:cientificos|investigadores))\b",
        r"\brevision (?:por|de) pares\b|\bevaluad\w* por pares\b",
    ),
    "study_design": _rx(
        r"\brandomi[sz]ed\b|\baleatori[sz]ad\w*|\bcontrolled trials?\b|\bensayos? clinicos?\b|\bclinical trials?\b",
        r"\bplacebo\b|\bdouble[- ]blind\b|\bdoble ciego\b",
        r"\bobservational\b|\bobservacional\w*|\bcohorts?\b|\bcohortes?\b|\bcase[- ]control\b|\bcasos y controles\b",
        r"\bcross[- ]sectional\b|\bestudio transversal\b|\blongitudinal\w*",
        r"\bmeta-?analy\w*|\bmeta-?anali\w*|\bsystematic reviews?\b|\brevision(?:es)? sistematica\w*",
        r"\bsurveys?\b|\bencuestas?\b|\bqualitative\b|\bcualitativ\w*",
        r"\bin mice\b|\ben ratones\b|\ben ratas\b|\bin rats\b|\bmouse models?\b|\bmodelos? (?:animal|de raton)\w*|"
        r"\banimal (?:study|studies|models?)\b|\bin vitro\b|\bcell cultures?\b|\bcultivos? celular\w*|"
        r"\borganoid\w*|\borganoide\w*",
        r"\bsimulations?\b|\bsimulacion\w*|\bcomputer models?\b|\bmodelos? (?:computacional|matematico|informatico)\w*",
        r"\bnatural experiment\b|\bexperimento natural\b|\bcase study\b|\bestudio de caso\b",
    ),
    "sample_size": _rx(
        r"\b\d[\d.,]*\s*(?:mil\s+|thousand\s+|million\s+|millones de\s+)?(?:participants?|participantes|patients|"
        r"pacientes|people|personas|adults|adultos|children|ninos|ninas|menores|women|mujeres|men|hombres|"
        r"volunteers|voluntari[oa]s|subjects|sujetos|individuals|individuos|students|estudiantes|respondents|"
        r"encuestados|mice|ratones|rats|ratas|animals|animales|households|hogares|infants|bebes|twins|gemelos|"
        r"cases|casos|samples|muestras|pregnancies|embarazadas|older adults|mayores)\b",
        r"\bsample (?:size|of (?:about |around |more than |over )?\d)|\bmuestra (?:de|con) (?:unos |mas de )?\d",
        r"\btamano (?:de (?:la )?)?muestr\w*|\bsmall samples?\b|\bmuestras? pequenas?\b|\bn\s*=\s*\d",
    ),
    "limitations": _rx(
        r"\blimitations?\b|\blimitacion\w*|\bcaveats?\b|\bsalvedad\w*|\bwith caution\b|\bcon (?:cautela|precaucion)\b",
        r"\bshould be interpreted\b|\bdeben interpretarse\b|\bhay que tomar\w* con\b",
        r"\bcorrelation (?:is not|does not (?:imply|mean|equal)) caus\w*|\bcorrelacion no (?:implica|significa) causa\w*",
        r"\b(?:association|correlation),? not (?:a )?caus\w*|\b(?:asociacion|correlacion),? no (?:una )?causa\w*",
        r"\bcannot (?:prove|establish|show|determine) (?:that|caus\w*|whether)\b",
        r"\bno (?:puede|pueden|permite|permiten|demuestra|demuestran) (?:demostrar|establecer|probar|afirmar|"
        r"concluir|que)\b",
        r"\b(?:more|further) (?:research|studies|work|data) (?:is|are|will be) needed\b",
        r"\b(?:hacen falta|se necesitan|son necesarios|seran necesarios|habra que hacer) mas (?:estudios|"
        r"investigacion\w*|datos|trabajos)\b",
        r"\bpreliminar\w*|\bpreliminary\b|\bnot (?:yet )?(?:been )?tested in (?:humans|people)\b|"
        r"\b(?:todavia|aun) no se ha (?:probado|ensayado) en (?:humanos|personas)\b",
        r"\bonly (?:in|on) (?:mice|rats|animals|cells)\b|\bsolo en (?:ratones|ratas|animales|celulas)\b",
    ),
    "uncertainty": _rx(
        r"\bconfidence intervals?\b|\bintervalos? de confianza\b|\bmargin of error\b|\bmargen de error\b",
        r"\bstatistically (?:significant|significance)\b|\bestadisticamente significativ\w*|\bsignificacion estadistica\b",
        r"\bp\s*[<=>]\s*0?[.,]\d|\bp-values?\b|\bvalor(?:es)? p\b|\beffect sizes?\b|\btamano del efecto\b",
        r"\bodds ratio\b|\bhazard ratio\b|\briesgo relativo\b|\brelative risk\b|\bstandard deviation\b|"
        r"\bdesviacion (?:estandar|tipica)\b|\buncertaint\w*|\bincertidumbre\w*",
    ),
    "independent_expert": _rx(
        r"\b(?:who|which) (?:was|were) not involved\b|\bnot involved in the (?:study|research|work|paper)\b",
        r"\bindependent (?:expert|researcher|scientist|analysis)\w*|\bexpert\w* independiente\w*|"
        r"\binvestigador\w* independiente\w*",
        r"\b(?:que|quien|quienes) no (?:ha |han |habia )?(?:participado|participo|participaron|intervenido) en "
        r"(?:el|la|este|esta|dicho|dicha) (?:estudio|investigacion|trabajo|articulo)",
        r"\bajen[oa]s? (?:al|a la|a este|a esta) (?:estudio|trabajo|equipo|investigacion)\b|"
        r"\bno vinculad\w* (?:al|con el) (?:estudio|trabajo)\b",
        r"\bscience media cent(?:re|er)\b|\breacciones? de expert\w*|\bexpert reactions?\b|\bopinan? los expertos\b",
    ),
    "funding_conflicts": _rx(
        r"\bconflicts? of interests?\b|\bcompeting interests?\b|\bconflictos? de interes\w*",
        r"\bfunded by\b|\bfinanciad\w* (?:por|con)\b|\bfinanciacion\b|\bfunding (?:from|by)\b|\bsponsored by\b|"
        r"\bpatrocinad\w* por\b|\bpaid for by\b|\bpagad\w* por\b",
        r"\bdeclar\w* no tener conflict\w*|\bdeclared no (?:conflicts|competing)\b",
    ),
    "novelty_claim": _rx(
        r"\bfor the first time\b|\bfirst (?:ever )?(?:study|evidence|proof|time)\b|\bpor primera vez\b|"
        r"\bprimer[oa]? (?:estudio|evidencia|prueba|vez)\b",
        r"\bbreakthrough\w*|\bgroundbreaking\b|\bgame[- ]changer\b|\brevolutionar\w*|\brevolucionari\w*|"
        r"\bpionero\w*|\bpionera\w*|\bsin precedentes\b|\bunprecedented\b|\bmilagros\w*|\bmiracle\b|"
        r"\bcura definitiva\b|\bdefinitive cure\b|\bhito\b|\bavance historico\b",
    ),
    "source_cited": _rx(
        r"\bpublished (?:today |this week |recently )?(?:in|on) (?:the )?(?:journal|revista|[A-Z]?\w+)",
        r"\bpublicad\w* (?:hoy |esta semana |recientemente )?en (?:la revista|el journal|la publicacion|\w+)",
        r"\b(?:la|en la) revista\b|\bthe journal\b|doi\.org/|\bdoi:\s*10\.|\bsegun (?:un|el) (?:estudio|articulo|"
        r"trabajo) publicado\b",
    ),
    "retraction": _rx(
        r"\bretract\w*|\bretractad\w*|\bretractacion\w*|\bretirad\w* (?:por|de) la revista\b|"
        r"\b(?:la revista|the journal) (?:ha )?(?:retirado|withdr\w*)",
        r"\bexpression of concern\b|\bexpresion de preocupacion\b|\berratum\b|\bfe de erratas\b",
        r"\bpaper mills?\b|\bfabricas? de articulos\b|\bscientific misconduct\b|\bmala conducta cientifica\b|"
        r"\bfraude cientifico\b|\bscientific fraud\b|\bmanipulacion de (?:datos|imagenes)\b|"
        r"\bdata fabrication\b|\bfalsificacion de datos\b",
    ),
}

# Catalan, Galician, Portuguese and Basque, added to the Spanish and English patterns (folded text).
_OTHER_LANGUAGES: dict[str, str] = {
    "replication": r"\breplicaci(?:o|ons)\b|\breplicacao\b|\breplicacoes\b|\breproduibilitat\b|"
    r"\breprodutibilidade\b|\breplicabilidade\b|\berreplika\w*",
    "replication_failed": r"no s'ha (?:pogut|aconseguit) (?:replicar|reproduir)|nao (?:foi|foram) (?:possivel )?"
    r"(?:replicar|reproduzir|replicad\w*|reproduzid\w*)|non se (?:puido|puideron|logrou) (?:replicar|reproducir)",
    "replication_needed": r"\bcaldra (?:replicar|confirmar|reproduir)\b|\bcal (?:replicar|confirmar)\b|"
    r"\b(?:e|sera) (?:preciso|necessario) (?:replicar|confirmar)\b|\bprecisa(?:m)? de ser (?:replicad|confirmad)\w*|"
    r"\bcumpre (?:replicar|confirmar)\b",
    "reproducibility_debate": r"crisi de (?:la )?(?:replicacio|reproduibilitat|replicabilitat)|crise de "
    r"(?:replicacao|reprodutibilidade|replicabilidade)|\bciencia oberta\b|\bciencia aberta\b|\bzientzia irekia\b",
    "preregistration": r"\bregistrat (?:previament|amb antelacio)\b|\bregistad[oa] previamente\b|\bpre-?registad\w*",
    "open_data": r"\bdades obertes\b|\bdados abertos\b|\bdatos abertos\b|\bdatu irekiak?\b|\b(?:dades|dados)\b[^.]{0,60}?"
    r"\b(?:disponibles|disponiveis|publiques|publicos|obertes|abertos)\b",
    "open_code": r"\bcodi obert\b|\bcodigo aberto\b|\bprogramari lliure\b|\bsoftware livre\b|\bkode irekia\b",
    "open_access": r"\bacces obert\b|\bacesso aberto\b|\bacceso aberto\b|\bsarbide irekia\b",
    "preprint": r"\bpreimpressio\b|\bsense (?:revisio|revisar) (?:per|d'experts|de parells)\b|\bsem revisao (?:por|de) pares\b|"
    r"\bencara no (?:ha estat|s'ha) revisat\b|\bainda nao (?:foi )?revist\w*|\bnon (?:foi )?revisad\w* por pares\b",
    "peer_reviewed": r"\brevisat per (?:parells|experts|iguals)\b|\brevist[oa] por pares\b|\brevisao por pares\b",
    "study_design": r"\bassaig clinic\b|\bensaio clinico\b|\baleatoritzat\b|\brandomizad\w*|\bcoorte\b|"
    r"\bmetaanalisi\b|\bmeta-analise\b|\ben ratolins\b|\bem ratos\b|\bem camundongos\b|\benquesta\b|\binquerito\b|"
    r"\bsaiakuntza kliniko\w*",
    "sample_size": r"\b\d[\d.,]*\s*(?:participants|pacients|persones|pessoas|doentes|ratolins|camundongos|"
    r"voluntaris|voluntarios|criancas|nens|dones|homes|mulheres|homens|lagun|gaixo)\b",
    "limitations": r"\blimitaci(?:o|ons)\b|\blimitac(?:ao|oes)\b|\bcal (?:mes|mais) (?:recerca|estudis|investigacio)\b|"
    r"\bsao necessarios mais estudos\b|\bfan falta mes estudis\b|\bamb (?:cautela|precaucio)\b|\bcom cautela\b|"
    r"\bpreliminars?\b|\bmugak?\b",
    "uncertainty": r"\binterval de confianca\b|\bintervalo de confianca\b|\bestadisticament significati\w*|"
    r"\bestatisticamente significativ\w*|\bmarge d'error\b|\bmargem de erro\b",
    "independent_expert": r"\bque no (?:ha )?participat (?:en|a) (?:l'estudi|la recerca|el treball)\b|"
    r"\bque nao participou (?:no|do|na) (?:estudo|investigacao|trabalho)\b|\balie(?:n|na) a l'estudi\b",
    "funding_conflicts": r"\bfinancat per\b|\bfinanciad[oa] pol[ao]\b|\bfinanciad[oa] pel[ao]\b|\bfinancament\b|"
    r"\bfinanciamento\b|\bconflictes? d'interes\w*|\bconflitos? de interesses?\b|\bfinantzatu\w*",
    "novelty_claim": r"\bper primera vegada\b|\bpela primeira vez\b|\bpor primeira vez\b|\binedit\w*|"
    r"\brevolucionari\w*|\blehen aldiz\b",
    "source_cited": r"\bpublicat (?:avui )?a la revista\b|\bpublicad[oa] na revista\b|\ba la revista\b|\bna revista\b|"
    r"\baldizkari\w*",
    "retraction": r"\bretractat\b|\bretratad[oa]\b|\bretratacao\b|\bfe d'errates\b|\berratas?\b",
}
for _k, _extra in _OTHER_LANGUAGES.items():
    MENTIONS[_k] = re.compile(MENTIONS[_k].pattern + "|" + _extra)

_BIOLOGY = re.compile(
    r"\bvir(?:us|al|ales|uses)\b|\bdna\b|\badn\b|\brna\b|\barn\b|\bgenom\w*|\bcelula\w*|\bcells?\b|\bbacteri\w*|"
    r"\bcromosom\w*|\bchromosom\w*|\bplasmid\w*|\bpatogen\w*|\bpathogen\w*|\bse replica en\b|\breplicates in\b"
)
_RESEARCH = re.compile(
    r"stud\w*|estudio\w*|result\w*|finding\w*|hallazgo\w*|experiment\w*|research\w*|investigaci\w*|"
    r"trabajo\w*|effect\w*|efecto\w*|evidenc\w*|ensayo\w*|trial\w*|crisis|scien\w*|cienci\w*|laborator\w*|"
    r"equipo\w*|team\w*|psicolog\w*|psycholog\w*"
)

TRANSPARENCY_ITEMS = (
    "source_cited",
    "study_design",
    "sample_size",
    "limitations",
    "uncertainty",
    "review_status",
    "independent_expert",
    "funding_conflicts",
    "open_science",
    "replication_any",
)

_DESIGNS = {
    "trial": r"randomi[sz]ed|aleatori[sz]ad|controlled trial|ensayos? clinico|clinical trial|placebo|doble ciego|"
    r"double[- ]blind",
    "review": r"meta-?anal|systematic review|revision(?:es)? sistematica",
    "observational": r"observational|observacional|cohort|cohorte|case[- ]control|casos y controles|"
    r"cross[- ]sectional|transversal|longitudinal|registry|registro",
    "animal": r"in mice|en ratones|en ratas|in rats|mouse model|modelos? (?:animal|de raton)|animal (?:study|model)|"
    r"\bmice\b|\bratones\b|\brats\b|zebrafish|pez cebra",
    "in_vitro": r"in vitro|cell cultures?|cultivos? celular|organoid|organoide|cell lines?|lineas? celular",
    "simulation": r"simulat|simulacion|computer model|modelos? (?:computacional|matematico)|computational model",
    "qualitative": r"qualitative|cualitativ|interviews|entrevistas|focus groups?|grupos? focal",
    "survey": r"\bsurvey|\bencuesta|questionnaire|cuestionario",
}

_RX_DESIGNS = {k: re.compile(v) for k, v in _DESIGNS.items()}
_N = re.compile(
    r"\b(\d{1,3}(?:[.,]\d{3})+|\d+)\s*(?:participants?|participantes|patients|pacientes|people|personas|adults|"
    r"adultos|children|ninos|women|mujeres|men|hombres|volunteers|voluntarios|subjects|individuals|individuos|"
    r"students|estudiantes|respondents|encuestados|mice|ratones|rats|ratas|animals|cases|casos|"
    r"households|hogares|infants|twins)\b|\bn\s*=\s*(\d{1,3}(?:[.,]\d{3})+|\d+)"
)


def _context_ok(folded: str, m: re.Match[str]) -> bool:
    """A 'replication' match about research, not about viruses or cells copying themselves."""
    window = folded[max(0, m.start() - 90) : m.end() + 90]
    if _BIOLOGY.search(window) and not re.search(r"stud|estudio|result|hallazgo|finding|crisis", window):
        return False
    return bool(_RESEARCH.search(window)) or "reproducib" in m.group(0)


def _snippet(text: str, m: re.Match[str], width: int = 60) -> str:
    a, b = max(0, m.start() - width), min(len(text), m.end() + width)
    return ("..." if a else "") + re.sub(r"\s+", " ", text[a:b]).strip() + ("..." if b < len(text) else "")


def _design(folded: str) -> str | None:
    found = [k for k, rx in _RX_DESIGNS.items() if rx.search(folded)]
    return found[0] if found else None


def _sample(folded: str) -> int | None:
    ns = []
    for m in _N.finditer(folded):
        raw = m.group(1) or m.group(2)
        n = int(re.sub(r"[.,]", "", raw))
        if 1 < n < 50_000_000 and not (
            1900 <= n <= 2100 and raw.isdigit()
        ):  # "in 2020 patients..." is a year
            ns.append(n)
    return max(ns) if ns else None


def _items(x: pd.DataFrame | Sequence[str], columns: Sequence[str]) -> list[tuple[str, str]]:
    if isinstance(x, pd.DataFrame):
        if not len(x.columns):
            raise ValueError("The table has no columns.")
        idcol = "unit_id" if "unit_id" in x else x.columns[0]
        cols = [c for c in columns if c in x]
        texts = (
            x[cols].astype(object).fillna("").astype(str).agg("\n".join, axis=1)
            if cols
            else pd.Series("", index=x.index)
        )
        return list(zip(x[idcol].astype(str), texts, strict=True))
    return [(str(i + 1), str(t or "")) for i, t in enumerate(x)]


def reproducibility_mentions(
    x: pd.DataFrame | Sequence[str],
    *,
    columns: Sequence[str] = ("title", "text"),
    evidence: bool = True,
) -> pd.DataFrame:
    """What a news item, press release or post says about reproducibility and open science.

    Parameters
    ----------
    x
        A post or news table (``unit_id``, ``title``, ``text``; ``links`` is
        also read to find the source), or texts.
    columns
        Columns read.
    evidence
        Keep, for every mention, the words around it (``evidence``, JSON).

    Returns
    -------
    pandas.DataFrame
        One row per unit: ``unit_id``, a column of ``True``/``False`` for each
        of :data:`MENTIONS` (``replication``, ``replication_failed``,
        ``replication_needed``, ``reproducibility_debate``,
        ``preregistration``, ``open_data``, ``open_code``, ``open_access``,
        ``preprint``, ``peer_reviewed``, ``study_design``, ``sample_size``,
        ``limitations``, ``uncertainty``, ``independent_expert``,
        ``funding_conflicts``, ``novelty_claim``, ``source_cited``,
        ``retraction``), and

        * ``review_status``: ``preprint``, ``peer_reviewed`` or ``not_stated``;
        * ``replication_any``: any mention of replication, failed, needed or
          debated;
        * ``open_science``: any of preregistration, open data, open code or
          open access; ``open_practices``: which, separated by spaces;
        * ``design_type`` (trial, review, observational, animal, in_vitro,
          simulation, qualitative, survey) and ``sample_n`` (the largest
          sample mentioned);
        * ``transparency``: the share of :data:`TRANSPARENCY_ITEMS` present
          (0 to 1), a descriptive index, not a validated scale;
        * ``evidence``.

    Notes
    -----
    A link to the study (a DOI or a journal) counts as citing the source.
    "Replication" next to viruses, DNA or cells is not counted unless the
    words around it speak of studies or results.

    """
    items = _items(x, list(columns))
    has_links: dict[str, bool] = {}
    if isinstance(x, pd.DataFrame) and "links" in x:
        sl = science_links(x.assign(unit_id=x["unit_id"].astype(str)) if "unit_id" in x else x)
        has_links = dict(zip(sl["unit_id"].astype(str), sl["cites_research"].astype(bool), strict=False))
    rows = []
    for uid, text in items:
        folded = _fold(text)
        row: dict[str, Any] = {"unit_id": uid}
        ev: dict[str, list[str]] = {}
        for name, rx in MENTIONS.items():
            hits = [m for m in rx.finditer(folded)]
            if name == "replication":
                hits = [m for m in hits if _context_ok(folded, m)]
            row[name] = bool(hits)
            if hits and evidence:
                ev[name] = [_snippet(text, m) for m in hits[:2]]
        if has_links.get(uid):
            row["source_cited"] = True
        if row["replication_failed"] or row["replication_needed"]:
            row["replication"] = True
        row["review_status"] = (
            "preprint" if row["preprint"] else "peer_reviewed" if row["peer_reviewed"] else "not_stated"
        )
        row["replication_any"] = bool(
            row["replication"]
            or row["replication_failed"]
            or row["replication_needed"]
            or row["reproducibility_debate"]
        )
        practices = [p for p in ("preregistration", "open_data", "open_code", "open_access") if row[p]]
        row["open_science"] = bool(practices)
        row["open_practices"] = " ".join(practices) or None
        row["design_type"] = _design(folded)
        row["sample_n"] = _sample(folded)
        present = [row[i] if i != "review_status" else row[i] != "not_stated" for i in TRANSPARENCY_ITEMS]
        row["transparency"] = round(sum(bool(v) for v in present) / len(TRANSPARENCY_ITEMS), 3)
        if evidence:
            row["evidence"] = json.dumps(ev, ensure_ascii=False) if ev else None
        rows.append(row)
    out = pd.DataFrame(rows)
    if len(out):
        out["sample_n"] = out["sample_n"].astype("Int64")
    return out


def transparency(x: pd.DataFrame | Sequence[str], **kwargs: Any) -> pd.Series:
    """The transparency index of each unit (share of :data:`TRANSPARENCY_ITEMS` present), by ``unit_id``."""
    m = reproducibility_mentions(x, evidence=False, **kwargs)
    return m.set_index("unit_id")["transparency"]


def reproducibility_profile(
    posts: pd.DataFrame,
    mentions: pd.DataFrame | None = None,
    *,
    by: str | Sequence[str] = "author_handle",
) -> pd.DataFrame:
    """Share of units that mention each aspect, and mean transparency, per group (outlet, platform, month...).

    ``mentions`` is :func:`reproducibility_mentions` of ``posts``; computed if
    not given. Groups are columns of ``posts``.
    """
    keys = [by] if isinstance(by, str) else list(by)
    m = mentions if mentions is not None else reproducibility_mentions(posts, evidence=False)
    flags = [c for c in [*MENTIONS, "replication_any", "open_science"] if c in m]
    d = posts[["unit_id", *keys]].astype({"unit_id": str}).merge(m.astype({"unit_id": str}), on="unit_id")
    g = d.groupby(keys, dropna=False)
    out = g[flags].mean().round(3).add_prefix("pct_")
    out.insert(0, "units", g.size())
    out["transparency"] = g["transparency"].mean().round(3)
    out["pct_preprint_stated"] = g["review_status"].apply(lambda s: (s == "preprint").mean()).round(3)
    return out.reset_index().sort_values("units", ascending=False).reset_index(drop=True)


# What the studies did --------------------------------------------------------------------------------

DATA_REPOSITORIES = (
    "zenodo", "figshare", "dryad", "datadryad", "osf.io", "open science framework", "dataverse", "pangaea",
    "mendeley data", "data.mendeley", "gene expression omnibus", "ncbi geo", "sequence read archive",
    "arrayexpress", "proteomexchange", "dbgap", "european genome-phenome archive", "genbank",
    "european nucleotide archive", "protein data bank", "icpsr", "uk data service", "openneuro", "neurovault",
    "kaggle", "4tu", "e-cienciadatos", "consorcio madrono", "synapse.org", "metabolights", "physionet", "figshare.com",
    "huggingface.co/datasets", "github.com",
)  # fmt: skip
CODE_REPOSITORIES = (
    "github.com", "gitlab", "bitbucket", "code ocean", "codeocean", "software heritage", "zenodo", "osf.io",
    "cran.r-project.org", "pypi.org", "huggingface.co",
)  # fmt: skip
_DATA_CUE = re.compile(
    r"\b(data|dataset|datasets|raw data|datos|source data|supplementary data)\b[^.]{0,160}"
    r"\b(available|deposited|accessible|shared|archived|provided|disponibles?|depositad[oa]s?)\b",
)
_CODE_CUE = re.compile(
    r"\b(code|scripts?|software|analysis code|codigo)\b[^.]{0,160}"
    r"\b(available|deposited|accessible|shared|archived|provided|released|disponibles?)\b",
)
_REQUEST = re.compile(
    r"(upon|on|by)\s+(reasonable\s+)?request|from the corresponding author|contact the authors|"
    r"previa solicitud|bajo peticion|a peticion|solicitud razonable"
)
_NOT_SHARED = re.compile(
    r"not (publicly )?available|cannot be (publicly )?shared|are not shared|no (estan|son) publicos|"
    r"data sharing (is )?not applicable"
)
_ACCESSION = re.compile(r"\b(GSE\d{3,}|PRJ[END][A-Z]\d+|SR[APRX]\d{5,}|PXD\d{5,}|E-[A-Z]{4}-\d+|EGAS\d+)\b")
_DATA_DOI = re.compile(
    r"10\.(?:5061|5281|6084|7910|17632|18150|15468|7488|17605|21950|34810|25919)/\S+", re.I
)
_REGISTRY = {
    "clinicaltrials_gov": re.compile(r"\bNCT\d{8}\b"),
    "isrctn": re.compile(r"\bISRCTN\d{8}\b"),
    "eu_ctr": re.compile(r"\b20\d{2}-\d{6}-\d{2}\b"),
    "prospero": re.compile(r"\bCRD\d{8,11}\b"),
    "osf_registration": re.compile(r"osf\.io/(?:registries/)?[a-z0-9]{5}\b|\bpre-?regist\w*", re.IGNORECASE),
    "aspredicted": re.compile(r"aspredicted\.org", re.IGNORECASE),
}


def availability(texts: Mapping[str, str] | Sequence[str]) -> pd.DataFrame:
    """Data and code availability, and registrations, from statements or full texts of studies.

    Rules in the spirit of ODDPub (Riedel, Kip & Bobrov, 2020): data or code in
    a repository or with an identifier is ``open``; ``on_request``,
    ``not_shared``, ``supplementary`` (only in supplementary material),
    ``statement_only`` (a statement without a location) or ``none``.
    """
    items = (
        list(texts.items()) if isinstance(texts, Mapping) else [(str(i + 1), t) for i, t in enumerate(texts)]
    )
    rows = []
    for key, t in items:
        t = t or ""
        low = _fold(t)
        repo = next((r for r in DATA_REPOSITORIES if r in low and r != "github.com"), None)
        acc = _ACCESSION.search(t)
        ddoi = _DATA_DOI.search(t)
        data_evidence = repo or (acc.group(0) if acc else None) or (ddoi.group(0) if ddoi else None)
        data_stmt = (
            bool(_DATA_CUE.search(low)) or "data availability" in low or "disponibilidad de datos" in low
        )
        if data_evidence and (data_stmt or acc or ddoi):
            data = "open"
        elif data_stmt and _REQUEST.search(low):
            data = "on_request"
        elif data_stmt and _NOT_SHARED.search(low):
            data = "not_shared"
        elif data_stmt and (
            "supplementary" in low or "supporting information" in low or "suplementari" in low
        ):
            data = "supplementary"
        elif data_stmt:
            data = "statement_only"
        else:
            data = "none"
        code_stmt = bool(_CODE_CUE.search(low)) or "code availability" in low
        code_repo = next((r for r in CODE_REPOSITORIES if r in low), None)
        if code_repo and (code_stmt or code_repo in ("github.com", "gitlab")):
            code = "open"
        elif code_stmt and _REQUEST.search(low):
            code = "on_request"
        elif code_stmt:
            code = "statement_only"
        else:
            code = "none"
        regs = [k for k, rx in _REGISTRY.items() if rx.search(t)]
        rows.append(
            {
                "key": key,
                "data": data,
                "data_evidence": data_evidence,
                "code": code,
                "code_evidence": code_repo,
                "registered": " ".join(regs) or None,
            }
        )
    return pd.DataFrame(rows, columns=["key", "data", "data_evidence", "code", "code_evidence", "registered"])


EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
_AVAIL_TITLES = re.compile(r"availab|sharing|accessib|disponib|code|software|data", re.IGNORECASE)


def _pmc_text(pmcid: str) -> tuple[str | None, str | None]:
    """Full text and availability statements of an open article in PubMed Central (JATS XML from NCBI)."""
    num = re.sub(r"\D", "", pmcid)
    params = {"db": "pmc", "id": num, "retmode": "xml"}
    key = os.environ.get("NCBI_API_KEY")
    if key:
        params["api_key"] = key
    url = EUTILS + "?" + "&".join(f"{k}={v}" for k, v in params.items())
    res = http.get(url, delay=0.12 if key else 0.4, cache=True, headers={"User-Agent": _net.user_agent()})
    if not res.ok or b"<article" not in res.body:
        return None, None
    try:
        root = ET.fromstring(res.body)
    except ET.ParseError:
        return None, None
    statements = []
    for el in root.iter():
        tag = el.tag.rsplit("}", 1)[-1]
        if tag in ("sec", "notes", "fn-group", "custom-meta-group"):
            kind = (el.get("sec-type") or el.get("notes-type") or "").lower()
            title = next((("".join(c.itertext())) for c in el if c.tag.rsplit("}", 1)[-1] == "title"), "")
            if (
                "availab" in kind
                or "data" in kind
                or (title and _AVAIL_TITLES.search(title) and len(title) < 60)
            ):
                statements.append(" ".join("".join(el.itertext()).split()))
    body = " ".join(
        " ".join("".join(e.itertext()).split())
        for e in root.iter()
        if e.tag.rsplit("}", 1)[-1] in ("body", "back")
    )
    return body or None, " ".join(dict.fromkeys(statements)) or None


def replications(
    works: pd.DataFrame | Sequence[str],
    *,
    titles: int = 3,
) -> pd.DataFrame:
    """Later works that cite each study and speak of replicating it (OpenAlex).

    ``replication_citing``: works citing the study whose title or abstract
    mention replication or reproduction; ``failed_replication_citing``:
    those that speak of a failure to replicate; ``replication_titles``: a few
    of them, newest first. They are candidates to read, not verdicts: a work
    may discuss replication in general, or replicate successfully.
    """
    ids = list(works["openalex_id"].dropna()) if isinstance(works, pd.DataFrame) else list(works)
    any_q = "replication|replicate|replicated|replicating|reproducibility|replicability|reproduce"
    fail_q = '"failed to replicate"|"failure to replicate"|"did not replicate"|"failed replication"|"not replicate"'
    rows = []
    failed: list[str] = []
    for w in dict.fromkeys(str(i) for i in ids):
        w = _short(w) or w
        try:
            a = _openalex(
                "works",
                {
                    "filter": f"cites:{w},title_and_abstract.search:{any_q}",
                    "per_page": titles,
                    "sort": "publication_date:desc",
                    "select": "id,display_name,publication_year,doi",
                },
            )
            f = _openalex(
                "works",
                {"filter": f"cites:{w},title_and_abstract.search:{fail_q}", "per_page": 1, "select": "id"},
            )
        except http.SourceError as e:
            failed.append(w)
            if "429" in str(e):  # the daily budget is spent: the rest would fail too
                failed.extend(
                    _short(str(x)) or str(x) for x in ids if (_short(str(x)) or str(x)) not in failed
                )
                break
            continue
        rows.append(
            {
                "openalex_id": w,
                "replication_citing": (a.get("meta") or {}).get("count", 0),
                "failed_replication_citing": (f.get("meta") or {}).get("count", 0),
                "replication_titles": " | ".join(
                    f"{r.get('publication_year')}: {r.get('display_name')}" for r in a.get("results") or []
                )
                or None,
            }
        )
    if failed:
        warnings.warn(
            f"OpenAlex did not answer for {len(set(failed))} works (without OPENALEX_API_KEY the free daily budget "
            "is shared); their replication counts are empty. Run again later or with a key: answers are cached.",
            stacklevel=2,
        )
    return pd.DataFrame(
        rows, columns=["openalex_id", "replication_citing", "failed_replication_citing", "replication_titles"]
    )


def study_practices(
    works: pd.DataFrame,
    *,
    full_text: bool = True,
    replication: bool = True,
) -> pd.DataFrame:
    """What each study cited did for reproducibility: openness, registration, data, code, design and later replications.

    Parameters
    ----------
    works
        Works from :func:`scicomm.papers`, or :func:`scicomm.cited_research`
        (one row per post and work; each work is read once).
    full_text
        Read the full text of open articles in PubMed Central (NCBI; set
        ``NCBI_API_KEY`` to go faster) for data and code statements and
        registrations. Without it, only the abstract is read.
    replication
        Count later works that cite the study and speak of replication
        (:func:`replications`; two OpenAlex requests per work).

    Returns
    -------
    pandas.DataFrame
        One row per work: ``work`` (DOI, or OpenAlex id), ``is_oa``,
        ``oa_status``, ``preprint`` (posted in a repository or of type
        preprint), ``design_type`` and ``sample_n`` (from the abstract),
        ``registered`` (registries found), ``data`` and ``code``
        (``open``, ``on_request``, ``not_shared``, ``supplementary``,
        ``statement_only``, ``none``; ``unknown`` without full text),
        ``data_evidence``, ``code_evidence``, ``full_text`` (read or not),
        ``retracted``, and with ``replication``, ``replication_citing``,
        ``failed_replication_citing`` and ``replication_titles``.

    """
    d = works.copy()
    d["work"] = _work_id(d)
    d = d.drop_duplicates("work").reset_index(drop=True)
    rows = []
    for r in d.to_dict("records"):
        abstract = said(r.get("abstract"))
        title = said(r.get("title"))
        folded = _fold(f"{title}. {abstract}")
        body = statement = None
        pmcid = r.get("pmcid")
        if full_text and isinstance(pmcid, str) and pmcid:
            body, statement = _pmc_text(pmcid)
        avail = availability({"x": statement or body or abstract}).iloc[0]
        regs_text = availability({"x": " ".join(t for t in (abstract, body or "") if t)}).iloc[0][
            "registered"
        ]
        has_full = body is not None
        typ = said(r.get("type"))
        jtype = said(r.get("journal_type"))
        rows.append(
            {
                "work": r["work"],
                "doi": r.get("doi"),
                "openalex_id": r.get("openalex_id"),
                "is_oa": r.get("is_oa"),
                "oa_status": r.get("oa_status"),
                "preprint": typ == "preprint" or jtype == "repository",
                "design_type": _design(folded),
                "sample_n": _sample(folded),
                "registered": regs_text,
                "data": avail["data"] if has_full or avail["data"] != "none" else "unknown",
                "data_evidence": avail["data_evidence"],
                "code": avail["code"] if has_full or avail["code"] != "none" else "unknown",
                "code_evidence": avail["code_evidence"],
                "full_text": has_full,
                "retracted": bool(r.get("is_retracted") is True or r.get("retracted") is True),
            }
        )
    if not rows:
        blank = pd.DataFrame({"doi": ["10.0/none"]})
        return study_practices(blank, full_text=False, replication=False).head(0)
    out = pd.DataFrame(rows)
    if len(out):
        out["sample_n"] = out["sample_n"].astype("Int64")
    if replication and len(out):
        rep = replications(out.dropna(subset=["openalex_id"]))
        out = out.merge(rep, on="openalex_id", how="left")
    return out


# Do pieces carry the practices to the public? --------------------------------------------------------

_GAP: dict[str, tuple[str, str]] = {
    # practice: (column in study_practices, column in reproducibility_mentions)
    "open_access": ("is_oa", "open_access"),
    "open_data": ("data", "open_data"),
    "open_code": ("code", "open_code"),
    "preregistration": ("registered", "preregistration"),
    "preprint": ("preprint", "preprint"),
    "study_design": ("design_type", "study_design"),
    "sample_size": ("sample_n", "sample_size"),
    "retraction": ("retracted", "retraction"),
    "replication": ("replication_citing", "replication_any"),
}


def _did(practice: str, value: Any, full_text: Any = None) -> bool | None:
    if value is None or (isinstance(value, float) and pd.isna(value)) or value is pd.NA:
        # no registry found: absent if the full text was read, otherwise unknown
        return False if practice == "preregistration" and full_text is True else None
    if practice in ("open_data", "open_code"):
        return None if value == "unknown" else value == "open"
    if practice == "preregistration":
        return bool(value)
    if practice == "replication":
        return bool(value and int(value) > 0)
    if practice in ("study_design", "sample_size"):
        return True
    return bool(value)


def reproducibility_gap(
    cited: pd.DataFrame,
    mentions: pd.DataFrame,
    practices: pd.DataFrame,
    *,
    long: bool = True,
) -> pd.DataFrame:
    """Whether each piece tells the public what the study it cites did.

    Parameters
    ----------
    cited
        :func:`scicomm.cited_research` of the pieces (``unit_id`` and the work).
    mentions
        :func:`reproducibility_mentions` of the pieces.
    practices
        :func:`study_practices` of the works.
    long
        One row per piece, work and practice (default), or one row per piece
        and work with a column per practice.

    Returns
    -------
    pandas.DataFrame
        ``status`` for each practice: ``reported`` (the study did it and the
        piece says so), ``unreported`` (the study did it; the piece does not
        say), ``claimed`` (the piece says so; the study shows no sign of it),
        ``absent`` (neither), or ``unknown`` (the study's side is not known,
        e.g. data sharing without full text). For design and sample size the
        study always has one: the status says whether the piece reports it.

    """
    c = cited[["unit_id"]].astype(str).assign(work=_work_id(cited).values)
    c = c.dropna(subset=["work"]).drop_duplicates()
    m = mentions.astype({"unit_id": str})
    d = (
        c.astype({"work": object})
        .merge(practices.astype({"work": object}), on="work", how="left")
        .merge(m, on="unit_id", how="left", suffixes=("_study", ""))
    )
    rows = []
    for r in d.to_dict("records"):
        for practice, (study_col, news_col) in _GAP.items():
            sc = f"{study_col}_study" if f"{study_col}_study" in r else study_col
            did = _did(practice, r.get(sc), r.get("full_text"))
            said = bool(r.get(news_col)) if r.get(news_col) is not None else False
            if did is None:
                status = "unknown"
            elif did and said:
                status = "reported"
            elif did:
                status = "unreported"
            elif said:
                status = "claimed"
            else:
                status = "absent"
            rows.append({"unit_id": r["unit_id"], "work": r["work"], "practice": practice, "status": status})
    out = pd.DataFrame(rows, columns=["unit_id", "work", "practice", "status"])
    if long:
        return out
    return out.pivot_table(
        index=["unit_id", "work"], columns="practice", values="status", aggfunc="first"
    ).reset_index()


def gap_summary(gap: pd.DataFrame, posts: pd.DataFrame | None = None, by: str | None = None) -> pd.DataFrame:
    """For each practice (and group), how many studies did it and the share of pieces that said so."""
    d = gap
    keys = ["practice"]
    if posts is not None and by:
        d = d.merge(posts[["unit_id", by]].astype({"unit_id": str}), on="unit_id", how="left")
        keys = [by, "practice"]
    t = pd.crosstab([d[k] for k in keys], d["status"])
    for s in ("reported", "unreported", "claimed", "absent", "unknown"):
        if s not in t:
            t[s] = 0
    t = t[["reported", "unreported", "claimed", "absent", "unknown"]]
    did = t["reported"] + t["unreported"]
    t["studies_did"] = did
    t["pct_reported"] = (t["reported"] / did.where(did > 0)).round(3)
    return t.reset_index()


# Validating the rules against people ----------------------------------------------------------------

_RULE_VARIABLES = {
    "preregistration": "preregistration",
    "open_data": "open_data",
    "open_code": "open_code",
    "open_access": "open_access",
    "design": "study_design",
    "sample": "sample_size",
    "limitations": "limitations",
    "uncertainty": "uncertainty",
    "independent_voice": "independent_expert",
    "funding_conflicts": "funding_conflicts",
    "novelty_claim": "novelty_claim",
    "source": "source_cited",
}


def _replication_code(r: Mapping[Any, Any]) -> str:
    if r.get("replication_failed"):
        return "not_replicated"
    if r.get("replication_needed"):
        return "needs_replication"
    if r.get("replication"):
        return "replicated"
    if r.get("reproducibility_debate"):
        return "debate"
    return "not_mentioned"


def rules_as_codes(mentions: pd.DataFrame, *, coder: str = "rules") -> pd.DataFrame:
    """The rules' answers as codes of ``codebooks.reproducibility()``, to compare with people.

    Returns the long table of :func:`scicomm.read_codes` (``unit_id``,
    ``coder``, ``variable``, ``value``), so that the rules are one more coder:

    >>> codes = pd.concat([sc.read_codes("coding/*.csv"), sc.rules_as_codes(m)])  # doctest: +SKIP
    >>> sc.evaluate(codes, reference=["ana", "luis"])  # doctest: +SKIP

    ``overall`` is ``low`` below a transparency of 0.3, ``high`` from 0.6.
    """
    rows: list[dict[str, str]] = []
    for r in mentions.to_dict("records"):
        uid = str(r["unit_id"])
        values = {var: "yes" if r.get(col) else "no" for var, col in _RULE_VARIABLES.items()}
        values["replication"] = _replication_code(r)
        values["review_status"] = r.get("review_status") or "not_stated"
        t = float(r.get("transparency") or 0)
        values["overall"] = "low" if t < 0.3 else "medium" if t < 0.6 else "high"
        rows.extend({"unit_id": uid, "coder": coder, "variable": k, "value": v} for k, v in values.items())
    return pd.DataFrame(rows, columns=["unit_id", "coder", "variable", "value"])


def validation_sample(
    posts: pd.DataFrame,
    mentions: pd.DataFrame | None = None,
    *,
    n: int = 200,
    flagged_share: float = 0.5,
    seed: int = 1,
) -> pd.DataFrame:
    """A sample for people to code, with more of the rare mentions than a random sample would give.

    Mentions of replication or open science are rare (a few in a hundred
    pieces): a random sample of 200 would hold too few to tell whether the
    rules find them. Half the sample (``flagged_share``) is drawn from pieces
    where some rule of replication, open science or review status fires,
    spread evenly over those rules; the rest at random from the others.
    ``sampling_weight`` (the inverse of each unit's chance of being drawn)
    lets you estimate prevalences for the whole corpus from the people's codes.
    """
    m = mentions if mentions is not None else reproducibility_mentions(posts, evidence=False)
    m = m.assign(unit_id=[str(u) for u in m["unit_id"]]).drop_duplicates("unit_id")
    d = posts.assign(unit_id=[str(u) for u in posts["unit_id"]]).drop_duplicates("unit_id")
    rare = [
        "replication", "replication_failed", "replication_needed", "reproducibility_debate", "preregistration",
        "open_data", "open_code", "open_access", "preprint", "peer_reviewed", "retraction",
    ]  # fmt: skip
    flags = (
        m.set_index("unit_id")[[c for c in rare if c in m]]
        .reindex(d["unit_id"])
        .eq(True)
        .fillna(False)
        .astype(bool)
    )
    flagged = flags.index[flags.any(axis=1)]
    others = flags.index[~flags.any(axis=1)]
    rng = np.random.default_rng(seed)
    want = min(len(flagged), round(n * flagged_share))
    chosen: list[str] = []
    # round robin over the rules, so that each rare kind of mention is represented
    pools = {c: [str(u) for u in rng.permutation(list(flags.index[flags[c]]))] for c in flags.columns}
    while len(chosen) < want and any(pools.values()):
        for c in list(pools):
            while pools[c] and pools[c][0] in chosen:
                pools[c].pop(0)
            if pools[c] and len(chosen) < want:
                chosen.append(pools[c].pop(0))
    rest = [str(u) for u in rng.choice(list(others), size=min(len(others), n - len(chosen)), replace=False)]
    weight = {u: len(flagged) / max(len(chosen), 1) for u in chosen}
    weight.update({u: len(others) / max(len(rest), 1) for u in rest})
    out = d.set_index("unit_id").loc[chosen + rest].reset_index()
    out["stratum"] = ["flagged"] * len(chosen) + ["other"] * len(rest)
    out["sampling_weight"] = out["unit_id"].map(weight).round(3)
    return out
