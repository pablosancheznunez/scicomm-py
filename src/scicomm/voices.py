# ruff: noqa: E501
"""Who speaks in science news: direct quotes, their speakers and the kind of voice.

:func:`quotes` finds direct quotations (between «», “”, "" or ‘’) and who they
are attributed to, with transparent rules for Spanish, English, Catalan and
Portuguese reporting verbs ("explica", "afirma", "said", "according to"...).
Each speaker's description ("investigadora del CSIC y autora principal del
estudio", "who was not involved in the research") classifies the voice:

* ``author``: an author of the study;
* ``independent``: an expert not involved in it;
* ``expert``: a researcher or professional whose relation to the study is not stated;
* ``industry``: a company or its staff;
* ``official``: governments, agencies, international bodies;
* ``patient_public``: patients, participants, members of the public;
* ``unknown``.

:func:`voices` summarises them per piece: how many voices, and whether an
independent one is heard, a key element of quality in health and science
news (Schwitzer, 2008). Rules miss indirect speech and unusual wordings:
validate them on a sample, or ask a model with :func:`scicomm.extract`.
"""

from __future__ import annotations

import re
from typing import Any

import pandas as pd

from ._core.columns import said
from .reproducibility import _fold

__all__ = ["VOICE_KINDS", "quotes", "voices"]

_QUOTE = re.compile(r"«([^«»]{15,800})»|“([^“”]{15,800})”|\"([^\"“”«»]{15,800})\"|‘([^‘’]{15,800})’")
_CAP = r"[A-ZÁÉÍÓÚÑÇÀÈÒÏÜ][\w'’\-]+"
_PART = r"(?:de|del|de la|de los|la|las|los|y|i|e|van|von|da|das|do|dos|di|le|du|ben|al|el)"
_NAME = rf"(?:(?:Dr|Dra|Prof|Profa|Sr|Sra)\.?\s+)?{_CAP}(?:\s+(?:{_PART}\s+|[A-Z]\.\s+)?{_CAP}){{1,3}}"
_VERBS = (
    r"dice|dijo|explica|explicó|afirma|afirmó|señala|señaló|asegura|aseguró|apunta|apuntó|advierte|advirtió|"
    r"comenta|comentó|subraya|subrayó|destaca|destacó|añade|añadió|indica|indicó|sostiene|sostuvo|reconoce|"
    r"reconoció|precisa|precisó|matiza|matizó|concluye|concluyó|recuerda|recordó|insiste|insistió|aclara|"
    r"aclaró|resume|resumió|valora|valoró|opina|opinó|detalla|detalló|argumenta|argumentó|cuenta|contó|"
    r"says|said|explains|explained|adds|added|notes|noted|warns|warned|told|tells|argues|argued|"
    r"cautions|cautioned|stresses|stressed|points out|pointed out|comments|commented|"
    r"diu|va dir|explica|afirma|assenyala|adverteix|afegeix|"
    r"diz|disse|explica|afirma|sublinha|acrescenta|alerta|refere|referiu"
)
_V = rf"(?i:{_VERBS})"
# "explica en declaraciones a SMC España", "valora para SINC", "told the BBC": skipped between verb and name
_TO = r"(?:\s+(?i:en declaraciones\s+)?(?i:a|al|a la|para|para la|to|to the|told)\s+(?:[\w()\-]+\s+){0,4}?)?"
_AFTER = re.compile(
    rf"^\s*[,.]?\s*(?:—|–|-)?\s*(?:{_V}{_TO}\s*(?P<n1>{_NAME})(?=\s*[,.;:()]|\s*$)|(?P<n2>{_NAME})\s*,?\s*{_V}\b)",
)
_AFTER_SURNAME = re.compile(
    rf"^\s*[,.]?\s*(?:—|–|-)?\s*(?:{_V}\s+(?P<n1>{_CAP})\b|(?P<n2>{_CAP})\s*,?\s*{_V}\b)"
)
_BEFORE = re.compile(
    rf"(?:(?P<n1>{_NAME})(?P<role>,[^.\"«“]{{0,160}},)?\s*{_V}\s*(?:a\s+\w+\s*)?:?\s*$|"
    rf"(?i:según|segons|according to|segundo|de acuerdo con)\s+(?P<n2>{_NAME})(?P<role2>,[^.\"«“]{{0,160}})?,?\s*:?\s*$)",
)
_ART = r"(?:el|la|los|las|l'|the|o|a|els|les|un|una|an)"
# "», explica la autora del trabajo e investigadora en la universidad Yue Ni." (role, then name)
_AFTER_ROLE_NAME = re.compile(
    rf"^\s*[,.]?\s*(?:—|–|-)?\s*{_V}{_TO}\s*(?P<role>(?i:{_ART})\s+[^.\"«“]{{3,160}}?)\s*,?\s+(?P<n1>{_NAME})(?=\s*[,.;:()]|\s*$)"
)
# "La epidemióloga Ana Pérez explica: «...»": words before the name describe the speaker
_ROLE_BEFORE = re.compile(rf"(?i:{_ART})\s+([^.\"«“»”]{{3,120}})\s*$")
_ROLE_AFTER = re.compile(r"^\s*[,(]([^\"«“]{3,300}?)(?:\.(?:\s|$)|$|[«“\"])")
# The quote's own sentence: "Para María Pascual, investigadora del ICM-CSIC que no ha participado, se trata de «...»"
_IN_SENTENCE = re.compile(
    rf"(?:^|[.!?…»”]\s+|\n)(?P<lead>(?i:(?:para|per a|for|segun|según|segons|according to)\s+[^.!?\n«“\"»”]{{0,80}}?)?)"
    rf"(?P<n1>{_NAME})(?P<role>\s*,[^.!?\n«“\"]{{3,300}}|\s+\((?:[^)]{{3,200}})\)[^.!?\n«“\"]{{0,200}})?[^.!?\n«“\"]*$"
)
_NOT_NAME = re.compile(
    r"\b(?:Universidad|Universitat|Universidade|University|Instituto|Institut|Institute|Hospital|Centro|Center|Centre|"
    r"Historia|Ciencias|Science|Sciences|Fundación|Foundation|International|Nacional|National|Agencia|Agency|Sociedad|"
    r"Society|Departamento|Department|Museo|Museum|Consejo|Council|Real|Royal|Ocean|Medicina|Medicine|Biología|"
    r"Física|Química|Facultad|Escuela|School|College|Colegio|Academia|Academy|Laboratorio|Laboratory|Organización|"
    r"Gobierno|Ministerio|Comisión|Unión|Europea|European|España|Estados Unidos|Reino Unido|Madrid|Barcelona|"
    r"Lunes|Martes|Miércoles|Jueves|Viernes|Sábado|Domingo|Según|Para|Por|Aun|Así|Además|Pero|Sin|Con|En|El|La|Los|Las)\b"
)

VOICE_KINDS: dict[str, re.Pattern[str]] = {
    "independent": re.compile(
        r"no (?:ha )?(?:participado|participo|participaron|intervenido)|ajen[oa]|not involved|independent|"
        r"no vinculad|que no forma parte|no ha estat implicat|nao participou|externa? al estudio"
    ),
    "author": re.compile(
        r"\bautor[ae]?s?\b|\bcoautor|\bfirmante|\bfirma el (?:estudio|trabajo)|lidera(?:do)? (?:el|la|este|esta) "
        r"(?:estudio|investigacion|trabajo)|(?:dirige|coordina|ha dirigido|ha coordinado) (?:el|la) (?:estudio|"
        r"investigacion|trabajo|proyecto)|investigador[a]? principal|lead author|first author|senior author|"
        r"co-?author|who led|principal investigator|study author|led the (?:study|research|work)|"
        r"\bautor[a]? principal|primer[a]? autor[a]?|autor[a]? senior|responsable del (?:estudio|trabajo)"
    ),
    "industry": re.compile(
        r"\bempresa\b|\bcompania\b|farmaceutic|\bceo\b|consejer[oa] delegad|director[a]? ejecutiv|\bstartup\b|"
        r"chief executive|\bexecutive\b|\bfounder\b|\bfundador|director[a]? general de (?:la empresa|la compania)|"
        r"\bcompany\b|\bpharma|\binc\b|\bs\.a\b|\bltd\b|\bcorp\b"
    ),
    "official": re.compile(
        r"ministr|consejer[oa] de|\bgobierno\b|\bgovernment\b|portavoz de(?:l)? (?:ministerio|gobierno|agencia)|"
        r"\boms\b|\bnasa\b|agencia espacial|space agency|\baemps\b|\bfda\b|\bcdc\b|\becdc\b|secretari[oa] de estado|comisari"
    ),
    "patient_public": re.compile(
        r"\bpaciente|\bpatient|\bmadre de|\bpadre de|\bvecin|\bafectad|participante en el ensayo|"
        r"\bvoluntari[oa] del|\btrial participant"
    ),
    "expert": re.compile(
        r"[a-z]olog[oa]s?\b|[a-z]ologist|astronom|astrofisic|geolog|climatolog|veterinari|enfermer|farmaceutic[oa] (?:del|de la)|presidente|"
        r"presidenta|portavoz de la sociedad|sociedad espanola|asociacion|colegio de|academia|investigador|cientific|catedratic|profesor|\bdoctor|\bmedic[oa]|expert|epidemiolog|researcher|"
        r"scientist|professor|physician|specialist|especialista|jefe de servicio|psicolog|biolog|fisic[oa]|"
        r"quimic|ingenier|universidad|university|hospital|instituto|institute|csic|cnio|centre|centro"
    ),
}


# Agencies whose names are common words without capitals ("who studies", "de esa universidad")
_AGENCY = re.compile(r"\b(?:WHO|EMA|ESA)\b")


def _clean_name(name: str | None) -> str | None:
    if not name:
        return None
    name = re.sub(r"^(?:Dr|Dra|Prof|Profa|Sr|Sra)\.?\s+", "", name.strip())
    # "SMC Consuelo Giménez", "Subraya Lluís Gallart": an acronym or a verb before the name
    words = name.split()
    while words and (re.fullmatch(r"[A-Z0-9]{2,}", words[0]) or re.fullmatch(_V, words[0])):
        words = words[1:]
    name = " ".join(words)
    if len(words) < 2:
        return None
    if _NOT_NAME.search(name):
        # "Historia Económica Juan Pérez": keep what follows the last institution or place word
        tail = _NOT_NAME.split(name)[-1].strip()
        tail = re.sub(rf"^(?:{_PART}\s+)+", "", tail).strip()
        return tail if len(tail.split()) >= 2 and not _NOT_NAME.search(tail) else None
    return name


def _voice(context: str) -> str:
    f = _fold(context)
    for kind, rx in VOICE_KINDS.items():
        if rx.search(f) or (kind == "official" and _AGENCY.search(context)):
            return kind
    return "unknown"


def quotes(x: pd.DataFrame, *, text: str = "text", min_words: int = 4, continued: int = 300) -> pd.DataFrame:
    """Direct quotations in each piece, with their speaker and kind of voice.

    Returns one row per quotation: ``unit_id``, ``quote``, ``speaker`` (as
    written, without titles; ``None`` if not attributed), ``role`` (the words
    describing the speaker), ``voice`` (see :data:`VOICE_KINDS`),
    ``attribution`` and ``position`` (character where the quote starts).
    ``attribution`` is ``explicit`` (a name with a reporting verb),
    ``sentence`` (the person the quote's sentence is about: "Para Ana Pérez,
    investigadora del CSIC, se trata de «...»"), ``surname`` (a speaker quoted before, by surname) or ``continued`` (no
    attribution, but a quote of the same speaker ended less than ``continued``
    characters before: news often run one speaker's words over several
    quotes). A speaker quoted again without a description keeps the voice
    found the first time.
    """
    rows = []
    for r in x.to_dict("records"):
        t = said(r.get(text))
        known: dict[str, tuple[str | None, str]] = {}
        last: tuple[str, int] | None = None
        for m in _QUOTE.finditer(t):
            q = next(g for g in m.groups() if g)
            if len(q.split()) < min_words or q.lstrip()[:1] in ",;:":
                continue
            how: str | None = "explicit"
            after, before = t[m.end() : m.end() + 220], t[max(0, m.start() - 220) : m.start()]
            name = role = None
            a = _AFTER.search(after)
            rn = None if a else _AFTER_ROLE_NAME.search(after)
            if rn:
                name, role = rn.group("n1"), rn.group("role").strip(" ,")
            elif not a:
                single = _AFTER_SURNAME.search(after)
                surname = (single.group("n1") or single.group("n2")) if single else None
                full = next((k for k in known if surname and k.split()[-1] == surname), None)
                if full:
                    name, role, how = full, None, "surname"
            if a:
                name = a.group("n1") or a.group("n2")
                rest = after[a.end() :]
                ra = _ROLE_AFTER.search(rest)
                role = ra.group(1).strip() if ra else None
            elif name is None:
                b = _BEFORE.search(before)
                sent = None if b else _IN_SENTENCE.search(before)
                if sent and (sent.group("role") or "").strip() and _clean_name(sent.group("n1")):
                    name, how = sent.group("n1"), "sentence"
                    role = (sent.group("role") or "").strip(" ,()") or None
                    lead = sent.group("lead").strip()
                    if lead and len(lead.split()) > 1:
                        role = ", ".join(p for p in (lead, role) if p)
                if b:
                    name = b.group("n1") or b.group("n2")
                    role = (b.group("role") or b.group("role2") or "").strip(" ,") or None
                    pre = _ROLE_BEFORE.search(before[: b.start()]) if b.group("n1") else None
                    if pre:
                        role = ", ".join(p for p in (pre.group(1).strip(), role) if p)
            if name is None and last is not None and m.start() - last[1] <= continued:
                name, how = last[0], "continued"
            name = _clean_name(name)
            if name is None:
                how = None
            context = role or ""
            if name and name in known and not role:
                role, voice = known[name]
            else:
                voice = _voice(context) if name else "unknown"
                if name:
                    known[name] = (role, voice)
            if name:
                last = (name, m.end())
            rows.append(
                {
                    "unit_id": r.get("unit_id"),
                    "quote": q.strip(),
                    "speaker": name,
                    "role": role,
                    "voice": voice,
                    "attribution": how,
                    "position": m.start(),
                }
            )
    return pd.DataFrame(
        rows, columns=["unit_id", "quote", "speaker", "role", "voice", "attribution", "position"]
    )


def voices(x: pd.DataFrame, found: pd.DataFrame | None = None, **kwargs: Any) -> pd.DataFrame:
    """Per piece: quotations, distinct speakers, and whether each kind of voice is heard.

    ``found`` is :func:`quotes` of ``x``; computed if not given. Returns
    ``unit_id``, ``n_quotes``, ``n_speakers``, a ``True``/``False`` column per
    kind of voice (``author``, ``independent``, ``expert``, ``industry``,
    ``official``, ``patient_public``) and ``only_authors`` (every attributed
    voice is an author of the study).
    """
    q = found if found is not None else quotes(x, **kwargs)
    ids = x["unit_id"].astype(str)
    q = q.assign(unit_id=q["unit_id"].astype(str))
    g = q.groupby("unit_id")
    out = pd.DataFrame({"unit_id": ids})
    out["n_quotes"] = out["unit_id"].map(g.size()).fillna(0).astype(int)
    out["n_speakers"] = out["unit_id"].map(g["speaker"].nunique()).fillna(0).astype(int)
    for kind in VOICE_KINDS:
        has = q[q["voice"] == kind].groupby("unit_id").size()
        out[kind] = out["unit_id"].isin(has.index)
    named = q.dropna(subset=["speaker"])
    only = named.groupby("unit_id")["voice"].apply(lambda v: bool(len(v)) and (v == "author").all())
    out["only_authors"] = out["unit_id"].map(only).eq(True).fillna(False).astype(bool)
    return out.reset_index(drop=True)
