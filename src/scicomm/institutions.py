"""Science communication by institutions and funders: SINC, the ERC, the MSCA, Horizon Europe, CSIC...

Two ways in, which can be combined:

* **Accounts.** :data:`INSTITUTIONS` lists the verified accounts of science
  communication agencies, funders and research bodies;
  :func:`institution_posts` collects their posts into the post table, with an
  ``institution`` column. :func:`codebooks.institutional` codes what an
  institutional post does (a result, a call, a grant, an event...).
* **Funding.** OpenAlex records who funded each work and the award: for EU
  programmes the award is the CORDIS project number. :func:`funded_works`
  lists the works of a funder (all ERC, MSCA or AEI research, by year);
  :func:`funded_by` marks, in :func:`scicomm.cited_research`, the posts that
  point to research a funder paid for. Together they answer questions such
  as "how much ERC-funded research reaches social media, through whom, and
  how fast?" or "does SINC communicate the research of Spanish ERC grantees?".

The accounts were checked in December 2026; accounts change, so
:func:`institution_posts` reports any it cannot read. Add your own with
``extra={"key": {...}}``.
"""

from __future__ import annotations

import warnings
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

import pandas as pd

from .research import _now, _openalex, _paper_row
from .schema import combine
from .sources import bluesky_author

__all__ = ["INSTITUTIONS", "funded_by", "funded_works", "institution_posts"]

INSTITUTIONS: dict[str, dict[str, Any]] = {
    "sinc": {
        "name": "Agencia SINC (FECYT)",
        "kind": "science news agency",
        "country": "ES",
        "bluesky": ["agenciasinc.es"],
        "funders": [],
    },
    "smc_es": {
        "name": "Science Media Centre España",
        "kind": "science media centre",
        "country": "ES",
        "bluesky": ["sciencemediacentre.es"],
        "funders": [],
    },
    "erc": {
        "name": "European Research Council",
        "kind": "funder",
        "country": "EU",
        "bluesky": ["erc.europa.eu"],
        # ERC as a whole, and as recorded under FP7, H2020 and Horizon Europe
        "funders": ["F4320334678", "F4320338352", "F4320338335", "F4320338453"],
    },
    "msca": {
        "name": "Marie Skłodowska-Curie Actions",
        "kind": "funder",
        "country": "EU",
        "bluesky": [],  # no official account found on Bluesky; projects and networks post on their own
        "funders": ["F4320338368", "F4320338337", "F4320338438"],  # FP7, H2020, Horizon Europe
    },
    "horizon_europe": {
        "name": "Horizon Europe / EU Science, Research & Innovation",
        "kind": "funder",
        "country": "EU",
        "bluesky": ["horizoneu.bsky.social", "scienceinnovation.ec.europa.eu"],
        "funders": [],
    },
    "aei": {
        "name": "Agencia Estatal de Investigación",
        "kind": "funder",
        "country": "ES",
        "bluesky": [],
        "funders": ["F4320335598"],
    },
    "csic": {
        "name": "Consejo Superior de Investigaciones Científicas",
        "kind": "research organisation",
        "country": "ES",
        "bluesky": ["csic.es", "csicdivulga.bsky.social"],
        "funders": [],
    },
    "isciii": {
        "name": "Instituto de Salud Carlos III",
        "kind": "research organisation",
        "country": "ES",
        "bluesky": ["isciiisalud.bsky.social"],
        "funders": [],
    },
}


def _registry(extra: Mapping[str, Mapping[str, Any]] | None) -> dict[str, dict[str, Any]]:
    reg = {k: dict(v) for k, v in INSTITUTIONS.items()}
    for k, v in (extra or {}).items():
        reg[k] = {"name": k, "kind": "other", "country": None, "bluesky": [], "funders": [], **v}
    return reg


def institution_posts(
    keys: str | Iterable[str] = ("sinc", "erc", "horizon_europe", "csic"),
    *,
    max_results: int = 300,
    include_reposts: bool = False,
    extra: Mapping[str, Mapping[str, Any]] | None = None,
) -> pd.DataFrame:
    """Posts of institutions' accounts, with ``institution`` and ``institution_kind`` columns.

    Parameters
    ----------
    keys
        Keys of :data:`INSTITUTIONS` (``"sinc"``, ``"erc"``, ``"csic"``...).
    max_results
        Posts per account.
    include_reposts
        Keep what the accounts repost (their amplification of others).
    extra
        More institutions, ``{"key": {"name": ..., "bluesky": [handles]}}``.

    """
    reg = _registry(extra)
    wanted = [keys] if isinstance(keys, str) else list(keys)
    unknown = [k for k in wanted if k not in reg]
    if unknown:
        raise KeyError(f"Unknown institutions {unknown}; known: {sorted(reg)}")
    tables = []
    owners: list[tuple[str, str]] = []
    for k in wanted:
        for handle in reg[k].get("bluesky") or []:
            try:
                t = bluesky_author(handle, max_results=max_results, include_reposts=include_reposts)
            except Exception as e:  # an account that moved must not stop the others
                warnings.warn(f"{k}: could not read Bluesky account {handle} ({e})", stacklevel=2)
                continue
            tables.append(t)
            owners += [(u, k) for u in t["unit_id"]]
    out = combine(*tables)
    who = dict(owners)
    out["institution"] = out["unit_id"].map(who)
    out["institution_kind"] = out["institution"].map(lambda k: reg[k]["kind"] if k in reg else None)
    return out


def _funder_ids(
    funder: str | Sequence[str], extra: Mapping[str, Mapping[str, Any]] | None = None
) -> list[str]:
    reg = _registry(extra)
    items = [funder] if isinstance(funder, str) else list(funder)
    ids: list[str] = []
    for f in items:
        if f in reg:
            if not reg[f].get("funders"):
                raise ValueError(f"{f}: no OpenAlex funder id recorded (it is not a funder in OpenAlex)")
            ids += reg[f]["funders"]
        else:
            ids.append(f.rsplit("/", 1)[-1])  # an OpenAlex funder id, F...
    return list(dict.fromkeys(ids))


def funded_works(
    funder: str | Sequence[str],
    *,
    since: str | None = None,
    until: str | None = None,
    country: str | None = None,
    max_results: int = 1000,
    extra_filter: str | None = None,
) -> pd.DataFrame:
    """Works funded by a funder, from OpenAlex, newest first.

    Parameters
    ----------
    funder
        A key of :data:`INSTITUTIONS` (``"erc"``, ``"msca"``, ``"aei"``), an
        OpenAlex funder id (``"F4320334678"``), or several.
    since, until
        Publication dates (``YYYY-MM-DD``).
    country
        Only works with an author in this country (ISO code: ``"ES"``).
    max_results
        Most works returned (OpenAlex pages of 200).
    extra_filter
        Any other OpenAlex filter, appended (``"is_oa:true"``).

    Returns
    -------
    pandas.DataFrame
        The columns of :func:`scicomm.papers`, including ``funders``,
        ``funder_ids`` and ``awards`` (CORDIS project numbers for EU
        programmes); ``cordis_urls`` links the EU projects.

    """
    ids = _funder_ids(funder)
    parts = ["funders.id:" + "|".join(ids)]
    if since:
        parts.append(f"from_publication_date:{since}")
    if until:
        parts.append(f"to_publication_date:{until}")
    if country:
        parts.append(f"authorships.countries:{country.upper()}")
    if extra_filter:
        parts.append(extra_filter)
    when = _now()
    rows: list[dict[str, Any]] = []
    cursor: str | None = "*"
    while cursor and len(rows) < max_results:
        data = _openalex(
            "works",
            {
                "filter": ",".join(parts),
                "sort": "publication_date:desc",
                "per_page": min(200, max_results - len(rows)),
                "cursor": cursor,
            },
        )
        res = data.get("results") or []
        rows += [_paper_row(w, when) for w in res]
        cursor = (data.get("meta") or {}).get("next_cursor")
        if not res:
            break
    out = pd.DataFrame(rows[:max_results])
    if out.empty:
        return out
    eu = set(INSTITUTIONS["erc"]["funders"]) | set(INSTITUTIONS["msca"]["funders"])

    def cordis(awards: Any) -> str | None:
        if not isinstance(awards, str):
            return None
        urls = [
            f"https://cordis.europa.eu/project/id/{a.split(':', 1)[1]}"
            for a in awards.split()
            if a.split(":", 1)[0] in eu and a.split(":", 1)[1].isdigit()
        ]
        return " ".join(dict.fromkeys(urls)) or None

    out["cordis_urls"] = out["awards"].map(cordis)
    return out


def funded_by(
    cited: pd.DataFrame,
    funder: str | Sequence[str],
    *,
    column: str | None = None,
    extra: Mapping[str, Mapping[str, Any]] | None = None,
) -> pd.DataFrame:
    """Mark rows of :func:`scicomm.cited_research` whose work a funder paid for.

    Adds a boolean column (by default ``funded_<funder>``, or ``column``).
    Works without funding data in OpenAlex count as not funded: funding
    acknowledgements are incomplete, so shares are lower bounds.
    """
    ids = set(_funder_ids(funder, extra))
    name = column or ("funded_" + (funder if isinstance(funder, str) else "_".join(funder)))
    d = cited.copy()
    d[name] = d["funder_ids"].map(lambda v: isinstance(v, str) and bool(ids & set(v.split())))
    return d
