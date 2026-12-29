# ruff: noqa: E501
"""Who is visible in science news: gender of sources, institutions, regions and countries.

* :func:`speaker_gender` infers the gender of quoted speakers from the
  grammatical gender of the words that describe them in Spanish, Catalan,
  Galician and Portuguese ("investigadora", "la catedrática", "autor
  principal"), and from a list of first names you give. No name is sent to
  any service. Grammatical gender is a cue, not an identity: report it as
  "described as a woman/man" and validate it.
* :func:`gender_balance` summarises the share of women among the sources, by
  outlet or any group.
* :func:`named_institutions` finds the research institutions named in each piece
  (universities, CSIC and its centres, hospitals and research centres) and
  places Spanish ones in their autonomous community.
* :func:`research_origin` tells whether each cited study has authors in a
  given country (Spain by default), from :func:`scicomm.papers`.
"""

from __future__ import annotations

import re
from collections.abc import Mapping

import pandas as pd

from ._core.columns import said
from .reproducibility import _fold

__all__ = ["REGIONS", "gender_balance", "named_institutions", "research_origin", "speaker_gender"]

_FEM = re.compile(
    r"\b(?:la|una|esta|l'|a|outra|dona|mujer|woman|she|her)\s+(?:[a-z]+\s+){0,2}?(?:investigadora|catedratica|"
    r"profesora|doctora|directora|autora|coautora|cientifica|medica|jefa|coordinadora|presidenta|portavoz|experta|"
    r"especialista|epidemiologa|biologa|fisica|quimica|ingeniera|psicologa|astronoma|paleontologa|geologa|"
    r"sociologa|economista|consellera|consejera|ministra|secretaria|decana|rectora|enfermera|farmaceutica|"
    r"pediatra|cardiologa|neurologa|oncologa|investigadora principal)\b|"
    r"\b(?:investigadora|catedratica|profesora|doctora|directora|autora|coautora|cientifica|medica|jefa|coordinadora|"
    r"presidenta|experta|epidemiologa|biologa|ingeniera|psicologa|astronoma|paleontologa|geologa|sociologa|"
    r"consellera|consejera|ministra|decana|rectora|enfermera|cardiologa|neurologa|oncologa|nefrologa|oftalmologa|"
    r"primera autora|investigador[a]? principal\b(?<=a principal)|chairwoman|spokeswoman|congresswoman)\b"
)
_MASC = re.compile(
    r"\b(?:investigador|catedratico|profesor|doctor|director|autor|coautor|cientifico|medico|jefe|coordinador|"
    r"presidente|experto|epidemiologo|biologo|ingeniero|psicologo|astronomo|paleontologo|geologo|sociologo|"
    r"conseller|consejero|ministro|decano|rector|enfermero|cardiologo|neurologo|oncologo|nefrologo|oftalmologo|"
    r"primer autor|chairman|spokesman|congressman)\b"
)


def speaker_gender(found: pd.DataFrame, *, names: Mapping[str, str] | None = None) -> pd.DataFrame:
    """Add ``gender`` (``female``, ``male`` or ``None``) and ``gender_cue`` to :func:`scicomm.quotes`.

    The role is read first (grammatical gender), then ``names``, a mapping of
    first names to ``"female"``/``"male"`` you provide (for example from the
    INE's statistics of names). A speaker keeps the gender found in any of
    their quotes in the same piece.
    """
    out = found.copy()
    first = {_fold(k): v for k, v in (names or {}).items()}
    genders: list[str | None] = []
    cues: list[str | None] = []
    for role, speaker in zip(out["role"], out["speaker"], strict=True):
        f = _fold(str(role)) if isinstance(role, str) else ""
        fem, masc = bool(_FEM.search(f)), bool(_MASC.search(f))
        g: str | None = None
        cue: str | None = None
        if fem and not masc:
            g, cue = "female", "role"
        elif masc and not fem:
            g, cue = "male", "role"
        elif isinstance(speaker, str) and speaker.split() and _fold(speaker.split()[0]) in first:
            g, cue = first[_fold(speaker.split()[0])], "name"
        genders.append(g)
        cues.append(cue)
    out["gender"] = genders
    out["gender_cue"] = cues
    known = out.dropna(subset=["gender", "speaker"]).drop_duplicates(["unit_id", "speaker"])
    fill = {(u, s): g for u, s, g in zip(known["unit_id"], known["speaker"], known["gender"], strict=True)}
    miss = out["gender"].isna() & out["speaker"].notna()
    out.loc[miss, "gender"] = [
        fill.get((u, s)) for u, s in zip(out.loc[miss, "unit_id"], out.loc[miss, "speaker"], strict=True)
    ]
    out.loc[miss & out["gender"].notna(), "gender_cue"] = "same speaker"
    return out


def gender_balance(
    found: pd.DataFrame, pieces: pd.DataFrame | None = None, *, by: str | None = "author_handle"
) -> pd.DataFrame:
    """Women among the distinct sources quoted, overall or by ``by`` (a column of ``pieces``).

    ``found`` is :func:`speaker_gender`. Returns ``sources`` (distinct
    speakers per piece), ``with_gender``, ``women``, ``men``,
    ``share_women`` (of those with a gender) and ``pieces_with_women``.
    """
    q = found.dropna(subset=["speaker"]).drop_duplicates(["unit_id", "speaker"]).astype({"unit_id": str})
    if by and pieces is not None:
        q = q.merge(pieces.astype({"unit_id": str})[["unit_id", by]], on="unit_id", how="left")
        keys: list[str] = [by]
    else:
        q = q.assign(all="all")
        keys = ["all"]
    g = q.groupby(keys)
    out = pd.DataFrame(
        {
            "sources": g.size(),
            "with_gender": g["gender"].count(),
            "women": g["gender"].apply(lambda s: int((s == "female").sum())),
            "men": g["gender"].apply(lambda s: int((s == "male").sum())),
            "pieces_with_women": q[q["gender"] == "female"].groupby(keys)["unit_id"].nunique(),
        }
    ).fillna({"pieces_with_women": 0})
    out["share_women"] = (out["women"] / out["with_gender"].where(out["with_gender"] > 0)).round(3)
    return out.reset_index().sort_values("sources", ascending=False).reset_index(drop=True)


# Places and institutions -> autonomous community. Keys are folded.
REGIONS: dict[str, str] = {
    **dict.fromkeys(
        [
            "madrid",
            "complutense",
            "autonoma de madrid",
            "carlos iii",
            "rey juan carlos",
            "politecnica de madrid",
            "alcala",
            "cnio",
            "cnic",
            "isciii",
            "instituto de salud carlos iii",
            "ciemat",
            "uned",
            "la paz",
            "gregorio maranon",
            "12 de octubre",
            "ramon y cajal",
            "clinico san carlos",
            "imdea",
            "cbm",
            "cnb",
            "getafe",
            "leganes",
            "mostoles",
            "alcorcon",
            "csic central",
        ],
        "Comunidad de Madrid",
    ),
    **dict.fromkeys(
        [
            "barcelona",
            "autonoma de barcelona",
            "autonoma de barcelona",
            "pompeu fabra",
            "politecnica de catalunya",
            "politecnica de cataluna",
            "girona",
            "lleida",
            "tarragona",
            "rovira i virgili",
            "isglobal",
            "irb barcelona",
            "crg",
            "icfo",
            "bsc",
            "barcelona supercomputing",
            "creaf",
            "icrea",
            "clinic",
            "vall d'hebron",
            "sant pau",
            "bellvitge",
            "germans trias",
            "idibaps",
            "ice-csic",
            "icm-csic",
            "ibe",
            "catalunya",
            "cataluna",
            "ub",
            "uab",
            "upc",
            "upf",
            "geo3bcn",
            "icn2",
            "ifae",
            "irta",
            "cnag",
        ],
        "Cataluña",
    ),
    **dict.fromkeys(
        [
            "sevilla",
            "granada",
            "malaga",
            "cordoba",
            "cadiz",
            "huelva",
            "jaen",
            "almeria",
            "pablo de olavide",
            "estacion biologica de donana",
            "donana",
            "ebd-csic",
            "andalucia",
            "virgen del rocio",
            "reina sofia",
            "iaa-csic",
            "instituto de astrofisica de andalucia",
            "genyo",
            "cabimer",
            "ibis",
        ],
        "Andalucía",
    ),
    **dict.fromkeys(
        [
            "valencia",
            "politecnica de valencia",
            "alicante",
            "castellon",
            "jaume i",
            "miguel hernandez",
            "elche",
            "la fe",
            "ific",
            "i2sysbio",
            "comunitat valenciana",
            "comunidad valenciana",
            "cipf",
            "fisabio",
        ],
        "Comunitat Valenciana",
    ),
    **dict.fromkeys(
        [
            "pais vasco",
            "euskadi",
            "upv/ehu",
            "ehu",
            "bilbao",
            "san sebastian",
            "donostia",
            "vitoria",
            "deusto",
            "nanogune",
            "biogune",
            "dipc",
            "bcam",
            "basque center",
            "ikerbasque",
            "biocruces",
            "cic biogune",
            "cic nanogune",
            "mondragon",
        ],
        "País Vasco",
    ),
    **dict.fromkeys(
        ["santiago de compostela", "a coruna", "coruna", "vigo", "galicia", "cinbio", "ciqus", "chus"],
        "Galicia",
    ),
    **dict.fromkeys(["zaragoza", "aragon", "ipe-csic", "instituto pirenaico", "iis aragon"], "Aragón"),
    **dict.fromkeys(["oviedo", "asturias", "gijon"], "Principado de Asturias"),
    **dict.fromkeys(["cantabria", "santander", "valdecilla", "ifca"], "Cantabria"),
    **dict.fromkeys(["navarra", "pamplona", "publica de navarra", "cima"], "Navarra"),
    **dict.fromkeys(["la rioja", "logrono"], "La Rioja"),
    **dict.fromkeys(
        ["salamanca", "valladolid", "leon", "burgos", "castilla y leon", "atapuerca", "cenieh"],
        "Castilla y León",
    ),
    **dict.fromkeys(
        [
            "castilla-la mancha",
            "castilla la mancha",
            "toledo",
            "ciudad real",
            "albacete",
            "cuenca",
            "guadalajara",
        ],
        "Castilla-La Mancha",
    ),
    **dict.fromkeys(["extremadura", "badajoz", "caceres"], "Extremadura"),
    **dict.fromkeys(["murcia", "cartagena", "imib"], "Región de Murcia"),
    **dict.fromkeys(
        ["illes balears", "islas baleares", "baleares", "mallorca", "palma", "imedea", "uib"], "Illes Balears"
    ),
    **dict.fromkeys(
        [
            "canarias",
            "la laguna",
            "las palmas",
            "tenerife",
            "gran canaria",
            "iac",
            "instituto de astrofisica de canarias",
        ],
        "Canarias",
    ),
    # adjectives: "Instituto Aragonés de...", "Servicio Andaluz de Salud"
    **{
        "madrileno": "Comunidad de Madrid",
        "madrilena": "Comunidad de Madrid",
        "catalan": "Cataluña",
        "catalana": "Cataluña",
        "andaluz": "Andalucía",
        "andaluza": "Andalucía",
        "valenciano": "Comunitat Valenciana",
        "valenciana": "Comunitat Valenciana",
        "vasco": "País Vasco",
        "vasca": "País Vasco",
        "gallego": "Galicia",
        "gallega": "Galicia",
        "aragones": "Aragón",
        "aragonesa": "Aragón",
        "asturiano": "Principado de Asturias",
        "asturiana": "Principado de Asturias",
        "cantabro": "Cantabria",
        "navarro": "Navarra",
        "navarra": "Navarra",
        "riojano": "La Rioja",
        "castellano y leones": "Castilla y León",
        "extremeno": "Extremadura",
        "extremena": "Extremadura",
        "murciano": "Región de Murcia",
        "murciana": "Región de Murcia",
        "balear": "Illes Balears",
        "canario": "Canarias",
        "canaria": "Canarias",
    },
}
_NATIONAL = re.compile(
    r"\b(?:csic|consejo superior de investigaciones|isciii|ciemat|ieo|inia|aemet|igme|uned|cnio|cnic|nacional)\b"
)
_INST = re.compile(
    r"(?P<inst>(?:Universidad|Universitat|Universidade|Unibertsitatea|University|Hospital(?: Universitario| Universitari)?|"
    r"Instituto|Institut|Institute|Centro|Centre|Center|Estación|Museo|Consejo Superior de Investigaciones Científicas)"
    r"(?:\s+(?:de|del|de la|de los|d'|i|y|e|of|the|for|Universitario|Universitari)?\s*[A-ZÁÉÍÓÚÑ][\w'’\-]+){1,6}"
    r"(?:\s*\([A-Z][\w\-]+\))?)"
    r"|(?P<acr>\b(?:CSIC|CNIO|CNIC|ISCIII|CIEMAT|IAC|BSC|CRG|ICFO|IRB|ISGlobal|CREAF|IDIBAPS|CNB|CBM|IMDEA|DIPC|"
    r"CIC bioGUNE|CIC nanoGUNE|IFIC|IAA|EBD|ICM|IPE|CENIEH|CNAG|ICN2|IFAE|UPV/EHU|UNED|UAB|UPF|UPC|UAM|UCM|UC3M|URJC|UGR|"
    r"US|UMA|UCO|UV|UPV|UA|UMH|UJI|UNIZAR|UNIOVI|USAL|UVa|USC|UDC|UVigo|UPNA|UIB|ULL|ULPGC|UCLM|UEx|UM|UNICAN|"
    r"[A-Z]{2,6}-CSIC)\b)"
)
_ACR_REGION = {
    "cnio": "Comunidad de Madrid", "cnic": "Comunidad de Madrid", "isciii": "Comunidad de Madrid",
    "ciemat": "Comunidad de Madrid", "iac": "Canarias", "bsc": "Cataluña", "crg": "Cataluña", "icfo": "Cataluña",
    "irb": "Cataluña", "isglobal": "Cataluña", "creaf": "Cataluña", "idibaps": "Cataluña", "cnb": "Comunidad de Madrid",
    "cbm": "Comunidad de Madrid", "imdea": "Comunidad de Madrid", "dipc": "País Vasco", "cic biogune": "País Vasco",
    "cic nanogune": "País Vasco", "ific": "Comunitat Valenciana", "iaa": "Andalucía", "ebd": "Andalucía",
    "icm": "Cataluña", "ipe": "Aragón", "cenieh": "Castilla y León", "cnag": "Cataluña", "icn2": "Cataluña",
    "ifae": "Cataluña", "upv/ehu": "País Vasco", "uned": "Comunidad de Madrid", "uab": "Cataluña", "upf": "Cataluña",
    "upc": "Cataluña", "uam": "Comunidad de Madrid", "ucm": "Comunidad de Madrid", "uc3m": "Comunidad de Madrid",
    "urjc": "Comunidad de Madrid", "ugr": "Andalucía", "us": "Andalucía", "uma": "Andalucía", "uco": "Andalucía",
    "uv": "Comunitat Valenciana", "upv": "Comunitat Valenciana", "ua": "Comunitat Valenciana",
    "umh": "Comunitat Valenciana", "uji": "Comunitat Valenciana", "unizar": "Aragón", "uniovi": "Principado de Asturias",
    "usal": "Castilla y León", "uva": "Castilla y León", "usc": "Galicia", "udc": "Galicia", "uvigo": "Galicia",
    "upna": "Navarra", "uib": "Illes Balears", "ull": "Canarias", "ulpgc": "Canarias", "uclm": "Castilla-La Mancha",
    "uex": "Extremadura", "um": "Región de Murcia", "unican": "Cantabria",
}  # fmt: skip
_FOREIGN = re.compile(
    r"\b(?:harvard|stanford|oxford|cambridge|yale|mit|princeton|columbia|california|london|edimburgo|edinburgh|"
    r"toronto|tokio|tokyo|pekin|beijing|melbourne|sydney|paris|berlin|munich|max planck|karolinska|copenhague|"
    r"copenhagen|zurich|eth|amsterdam|leiden|utrecht|chicago|michigan|washington|texas|nueva york|new york|"
    r"estados unidos|reino unido|alemania|francia|italia|china|japon|canada|australia|suecia|suiza|"
    r"paises bajos|dinamarca|noruega|israel|brasil|mexico|argentina|chile|colombia|portugal|lisboa|oporto)\b"
)


def _kind(inst: str) -> str:
    f = _fold(inst)
    if re.match(r"universi|unibert|u[a-z]{1,4}$|upv/ehu|uned|uc3m|ucm|uam|uab|upf|upc", f):
        return "university"
    if "csic" in f or "consejo superior" in f:
        return "csic"
    if f.startswith("hospital"):
        return "hospital"
    return "research_centre"


def _region(inst: str) -> str | None:
    f = _fold(inst)
    if f in _ACR_REGION:
        return _ACR_REGION[f]
    acr = re.search(r"\(([\w\-/]+)\)", inst)
    if acr and _fold(acr.group(1)) in _ACR_REGION:
        return _ACR_REGION[_fold(acr.group(1))]
    if _FOREIGN.search(f):
        return None
    for key in sorted(REGIONS, key=len, reverse=True):
        if re.search(rf"(?<![a-z]){re.escape(key)}(?![a-z])", f):
            return REGIONS[key]
    return None


def named_institutions(x: pd.DataFrame, *, text: str = "text") -> pd.DataFrame:
    """Research institutions named in each piece, with their kind and, for Spanish ones, region.

    Returns one row per piece and institution: ``unit_id``, ``institution``
    (as written), ``kind`` (``university``, ``csic``, ``hospital``,
    ``research_centre``), ``region`` (autonomous community, ``None`` if
    foreign, national or unknown), ``spanish`` (a region was found, or a
    national body such as the CSIC) and ``mentions``.
    Rules over names: check unusual institutions, and add places to
    :data:`REGIONS`.
    """
    rows = []
    for r in x.to_dict("records"):
        t = said(r.get(text))
        seen: dict[str, int] = {}
        for m in _INST.finditer(t):
            inst = (m.group("inst") or m.group("acr") or "").strip()
            inst = re.sub(r"\s+(?:y|e|and|i)$", "", inst)
            if len(inst) < 3:
                continue
            seen[inst] = seen.get(inst, 0) + 1
        for inst, n in seen.items():
            region = _region(inst)
            national = (
                region is None and not _FOREIGN.search(_fold(inst)) and bool(_NATIONAL.search(_fold(inst)))
            )
            rows.append(
                {
                    "unit_id": r.get("unit_id"),
                    "institution": inst,
                    "kind": _kind(inst),
                    "region": region,
                    "spanish": region is not None or national,
                    "mentions": n,
                }
            )
    return pd.DataFrame(rows, columns=["unit_id", "institution", "kind", "region", "spanish", "mentions"])


def research_origin(works: pd.DataFrame, *, country: str = "ES") -> pd.DataFrame:
    """Whether each cited study has authors in ``country``: ``domestic``, ``with_foreign`` and ``foreign_only``.

    ``works`` is :func:`scicomm.papers` or :func:`scicomm.cited_research`,
    with ``countries`` (ISO codes separated by ``;`` or ``,``). Adds
    ``domestic`` (any author there), ``domestic_only``, ``international``
    (authors in several countries) and ``foreign_only``; ``None`` when
    countries are unknown.
    """
    out = works.copy()
    sets = out["countries"].map(
        lambda v: (
            {c.strip().upper() for c in re.split(r"[;,|\s]+", v) if c.strip()}
            if isinstance(v, str) and v.strip()
            else None
        )
    )
    code = country.upper()
    out["domestic"] = sets.map(lambda s: None if s is None else code in s)
    out["domestic_only"] = sets.map(lambda s: None if s is None else s == {code})
    out["international"] = sets.map(lambda s: None if s is None else len(s) > 1)
    out["foreign_only"] = sets.map(lambda s: None if s is None else code not in s)
    return out
