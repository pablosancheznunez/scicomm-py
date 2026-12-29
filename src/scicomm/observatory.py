# ruff: noqa: E501
"""A standing observatory of science news, an open dataset of its codes, and validation by people.

* :func:`code_corpus` runs every rule of scicomm on a news corpus and gives
  one row per piece with its codes and no text: reproducibility and open
  science, claims and exaggeration, health news criteria, voices and
  gender, institutions and regions.
* :func:`observatory` turns a corpus folder (:func:`scicomm.collect_news`)
  into indicators by month and outlet, an HTML report and a manifest, ready
  to be rebuilt every week.
* :func:`open_dataset` writes the codes and identifiers of the corpus, without
  texts, with a description of every column: a dataset to deposit in Zenodo.
* :func:`validation_kit` prepares a validation study with people: a sample
  that oversamples rare cases, one coding sheet per coder (codebooks of
  reproducibility and claims) and the rules' own answers;
  :func:`rule_accuracy` reads the filled sheets and tells how well each rule
  agrees with people (and how much people agree among themselves).
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pandas as pd

from ._core.coding import Codebook, coding_sheet, evaluate, read_codes, reliability
from ._core.columns import said
from ._version import __version__

__all__ = ["claims_as_codes", "code_corpus", "observatory", "open_dataset", "rule_accuracy", "validation_kit"]

_REPRO = [
    "replication_any", "preregistration", "open_data", "open_code", "open_access", "preprint", "peer_reviewed",
    "study_design", "sample_size", "limitations", "uncertainty", "independent_expert", "funding_conflicts",
    "novelty_claim", "source_cited", "retraction", "transparency",
]  # fmt: skip


def code_corpus(pieces: pd.DataFrame) -> pd.DataFrame:
    """Every rule of scicomm on each piece: one row per piece, codes only (no text).

    Columns: identifiers (``unit_id``, ``url``, ``author_handle``,
    ``created_at``, ``country``, ``feed_lang``, ``feed_kind``), the mentions
    of reproducibility and open science (and ``transparency``), the claims
    (``claim_level``, ``title_level``, ``advice``, ``animal_to_human``,
    ``relative_only``, ``booster``, ``hedge``), health news criteria met
    (``hn_share_met``), voices (``n_quotes``, ``n_speakers``, ``author``,
    ``independent``, ``industry``, ``official``, ``women_sources``,
    ``men_sources``) and institutions (``n_institutions``,
    ``spanish_institution``, ``regions``).
    """
    from .equity import named_institutions, speaker_gender
    from .exaggeration import claim_strength, health_news_criteria
    from .news import feed_origin
    from .reproducibility import reproducibility_mentions
    from .voices import quotes, voices

    d = feed_origin(pieces.astype({"unit_id": str}).drop_duplicates("unit_id").reset_index(drop=True))
    m = reproducibility_mentions(d, evidence=False)
    q = quotes(d)
    v = voices(d, q)
    g = speaker_gender(q)
    cs = claim_strength(d)
    hn = health_news_criteria(d, mentions=m, found_voices=v)
    inst = named_institutions(d)
    ids = [
        c
        for c in ("unit_id", "url", "author_handle", "created_at", "country", "feed_lang", "feed_kind")
        if c in d
    ]
    out = d[ids].copy()
    mm = m.astype({"unit_id": str}).set_index("unit_id")
    for c in _REPRO:
        if c in mm:
            out[c] = out["unit_id"].map(mm[c])
    cc = cs.astype({"unit_id": str}).set_index("unit_id")
    for c in (
        "claim_level",
        "title_level",
        "advice",
        "animal_or_cell",
        "animal_to_human",
        "relative_only",
        "booster",
        "hedge",
    ):
        out[c] = out["unit_id"].map(cc[c])
    out["hn_share_met"] = out["unit_id"].map(hn.set_index("unit_id")["share_met"])
    vv = v.set_index("unit_id")
    for c in ("n_quotes", "n_speakers", "author", "independent", "industry", "official"):
        out[c] = out["unit_id"].map(vv[c])
    people = g.dropna(subset=["speaker"]).drop_duplicates(["unit_id", "speaker"]).astype({"unit_id": str})
    out["women_sources"] = (
        out["unit_id"]
        .map(people[people["gender"] == "female"].groupby("unit_id").size())
        .fillna(0)
        .astype(int)
    )
    out["men_sources"] = (
        out["unit_id"].map(people[people["gender"] == "male"].groupby("unit_id").size()).fillna(0).astype(int)
    )
    ii = inst.astype({"unit_id": str})
    out["n_institutions"] = out["unit_id"].map(ii.groupby("unit_id").size()).fillna(0).astype(int)
    out["spanish_institution"] = out["unit_id"].isin(ii.loc[ii["spanish"], "unit_id"])
    regions = (
        ii.dropna(subset=["region"]).groupby("unit_id")["region"].apply(lambda s: "; ".join(sorted(set(s))))
    )
    out["regions"] = out["unit_id"].map(regions)
    return out


def _indicators(codes: pd.DataFrame, keys: Sequence[str]) -> pd.DataFrame:
    g = codes.groupby(list(keys), dropna=False)
    srcs = g["women_sources"].sum() + g["men_sources"].sum()
    out = pd.DataFrame(
        {
            "pieces": g.size(),
            "transparency": g["transparency"].mean().round(3),
            "pct_replication": g["replication_any"].mean(),
            "pct_open_science": codes[["open_data", "open_code", "preregistration"]]
            .eq(True)
            .fillna(False)
            .astype(bool)
            .any(axis=1)
            .groupby([codes[k] for k in keys], dropna=False)
            .mean(),
            "pct_limitations": g["limitations"].mean(),
            "pct_causal": g["claim_level"].apply(lambda s: (s == "causal").mean()),
            "pct_advice": g["advice"].mean(),
            "pct_relative_only": g["relative_only"].mean(),
            "pct_booster": g["booster"].mean(),
            "pct_independent": g["independent"].mean(),
            "share_women": (g["women_sources"].sum() / srcs.where(srcs > 0)),
            "pct_spanish_institution": g["spanish_institution"].mean(),
            "health_criteria": g["hn_share_met"].mean(),
        }
    )
    for c in out.columns:
        if c.startswith(("pct_", "share_")) or c in ("health_criteria",):
            out[c] = out[c].astype(float).round(3)
    return out.reset_index()


def observatory(
    folder: str | Path,
    out: str | Path | None = None,
    *,
    since: str | None = None,
    title: str = "Observatory of science news",
    notes: str | None = None,
) -> dict[str, pd.DataFrame]:
    """Code a news corpus and write indicators, a report and a manifest.

    Parameters
    ----------
    folder
        A corpus of :func:`scicomm.collect_news`.
    out
        Where to write; ``<folder>/observatory`` by default: ``codes.csv.gz``
        (one row per piece, no text), ``indicators_by_month.csv``,
        ``indicators_by_outlet.csv``, ``indicators_by_country.csv``,
        ``report.html`` and ``manifest.json``.
    since
        Only pieces from this date.
    title, notes
        For the report.

    Returns
    -------
    dict
        The tables written: ``codes``, ``by_month``, ``by_outlet``, ``by_country``.

    """
    from .news import load_news
    from .report import manifest, report

    news = load_news(folder)
    if since:
        when = pd.to_datetime(news["created_at"], utc=True, errors="coerce")
        news = news[when >= pd.to_datetime(since, utc=True)].reset_index(drop=True)
    codes = code_corpus(news)
    when = pd.to_datetime(codes["created_at"], utc=True, errors="coerce")
    codes["month"] = when.dt.strftime("%Y-%m")
    by_month = _indicators(codes, ["month"])
    by_outlet = _indicators(codes, ["author_handle"]).sort_values("pieces", ascending=False)
    by_country = _indicators(codes, ["country"]).sort_values("pieces", ascending=False)
    target = Path(out) if out else Path(folder) / "observatory"
    target.mkdir(parents=True, exist_ok=True)
    codes.to_csv(target / "codes.csv.gz", index=False)
    by_month.to_csv(target / "indicators_by_month.csv", index=False)
    by_outlet.to_csv(target / "indicators_by_outlet.csv", index=False)
    by_country.to_csv(target / "indicators_by_country.csv", index=False)
    regions = (
        codes["regions"]
        .dropna()
        .str.split("; ")
        .explode()
        .value_counts()
        .rename("pieces")
        .rename_axis("region")
        .reset_index()
    )
    report(
        news,
        target / "report.html",
        title=title,
        notes=notes
        or "Indicators found by rules over a corpus collected with scicomm. Validate them before reporting.",
        sections={
            "Indicators by month": by_month,
            "Indicators by outlet": by_outlet.head(40),
            "Indicators by country": by_country,
            "Spanish regions of the institutions named": regions,
        },
    )
    from . import codebooks

    manifest(
        target / "manifest.json",
        {"news": news, "codes": codes},
        codebooks=[codebooks.reproducibility(), codebooks.claims()],
        notes=notes,
    )
    return {"codes": codes, "by_month": by_month, "by_outlet": by_outlet, "by_country": by_country}


_COLUMN_DOCS = {
    "unit_id": "Identifier of the piece (platform and URL or id).",
    "url": "Address of the piece.",
    "author_handle": "Outlet (key of scicomm.FEEDS) or account.",
    "created_at": "Publication time (UTC).",
    "country": "Country of the outlet.",
    "feed_lang": "Language of the outlet's feed.",
    "feed_kind": "Kind of outlet: agency, newspaper, broadcaster, magazine, press_release...",
    "transparency": "Share of ten transparency items mentioned (0-1).",
    "claim_level": "Strongest causal language: none, correlational, hedged, causal.",
    "title_level": "Causal language of the headline.",
    "hn_share_met": "Share of the health news criteria found by rules.",
    "n_quotes": "Direct quotations.",
    "n_speakers": "Distinct people quoted.",
    "women_sources": "Distinct sources described as women (grammatical gender of their role).",
    "men_sources": "Distinct sources described as men.",
    "n_institutions": "Research institutions named.",
    "spanish_institution": "A Spanish institution is named.",
    "regions": "Autonomous communities of the Spanish institutions named.",
    "month": "Month of publication.",
}


def open_dataset(
    folder: str | Path,
    out: str | Path,
    *,
    codes: pd.DataFrame | None = None,
    title: str = "Codes of a corpus of science news",
) -> Path:
    """Write the corpus' codes and identifiers, without texts, ready to deposit (in Zenodo, for example).

    Writes ``codes.csv`` (one row per piece: identifiers and codes of
    :func:`code_corpus`), ``columns.csv`` (what each column means),
    ``manifest.json`` and ``README.md``. Texts are not shared: others rebuild
    them from the URLs. Check the outlets' terms before depositing.
    """
    from .news import load_news
    from .report import manifest

    target = Path(out)
    target.mkdir(parents=True, exist_ok=True)
    if codes is None:
        codes = code_corpus(load_news(folder))
    codes = codes.drop(columns=[c for c in ("text", "title", "evidence") if c in codes])
    codes.to_csv(target / "codes.csv", index=False)
    rows = []
    for c in codes.columns:
        doc = _COLUMN_DOCS.get(c) or (
            "Mention found by rules (True/False); see scicomm.reproducibility_mentions." if c in _REPRO else
            "Found by rules (True/False); see scicomm.claim_strength." if c in ("advice", "animal_or_cell", "animal_to_human", "relative_only", "booster", "hedge") else
            "Kind of voice quoted (True/False); see scicomm.voices." if c in ("author", "independent", "industry", "official") else ""
        )  # fmt: skip
        rows.append({"column": c, "description": doc})
    pd.DataFrame(rows).to_csv(target / "columns.csv", index=False)
    from . import codebooks

    manifest(
        target / "manifest.json",
        {"codes": codes},
        codebooks=[codebooks.reproducibility(), codebooks.claims()],
    )
    created = codes["created_at"] if "created_at" in codes else pd.Series([], dtype=object)
    when = pd.to_datetime(created, utc=True, errors="coerce")
    period = f"{when.min():%Y-%m-%d} to {when.max():%Y-%m-%d}" if when.notna().any() else "unknown"
    (target / "README.md").write_text(
        f"# {title}\n\n"
        f"{len(codes):,} pieces from {codes['author_handle'].nunique() if 'author_handle' in codes else '?'} outlets, "
        f"{period}. Coded with scicomm {__version__} (https://pablosancheznunez.com/scicomm-py/).\n\n"
        "* `codes.csv`: one row per piece, identifiers and codes found by rules. No texts are included: read them "
        "again from the URLs.\n"
        "* `columns.csv`: what each column means.\n"
        "* `manifest.json`: versions, sources, periods and codebooks, to repeat the study.\n\n"
        "Codes come from transparent rules; report their agreement with human coders (see "
        "`scicomm.validation_kit`) when using them.\n",
        "utf-8",
    )
    return target


def claims_as_codes(strengths: pd.DataFrame, *, coder: str = "rules") -> pd.DataFrame:
    """The answers of :func:`scicomm.claim_strength` as codes of :func:`scicomm.codebooks.claims`."""
    rows: list[dict[str, str]] = []
    for r in strengths.to_dict("records"):
        uid = str(r["unit_id"])
        values = {
            "claim_level": said(r.get("claim_level")) or "none",
            "advice": "yes" if r.get("advice") else "no",
            "animal_to_human": "yes"
            if r.get("animal_to_human")
            else "no"
            if r.get("animal_or_cell")
            else "not_applicable",
            "relative_only": "yes"
            if r.get("relative_only")
            else "no"
            if r.get("absolute_risk")
            else "not_applicable",
        }
        rows.extend({"unit_id": uid, "coder": coder, "variable": k, "value": v} for k, v in values.items())
    return pd.DataFrame(rows, columns=["unit_id", "coder", "variable", "value"])


def _book() -> Codebook:
    from . import codebooks

    a, b = codebooks.reproducibility(), codebooks.claims()
    return Codebook(
        variables=[*a.variables, *b.variables],
        title="Reproducibility, open science and claims in science news",
        version=f"{a.version}+{b.version}",
    )


def validation_kit(
    pieces: pd.DataFrame,
    folder: str | Path,
    *,
    n: int = 200,
    coders: Sequence[str] = ("coder_1", "coder_2"),
    overlap: int | None = None,
    seed: int = 1,
) -> dict[str, Any]:
    """Prepare a validation study: a sample, one coding sheet per coder, and the rules' answers.

    Parameters
    ----------
    pieces
        Pieces with ``unit_id``, ``title``, ``text`` (and ``url``).
    folder
        Where to write: ``sample.csv`` (with sampling weights),
        ``sheet_<coder>.csv`` per coder with the codebook beside it,
        ``rules.csv`` (the rules' codes) and ``README.md`` with instructions.
    n
        Pieces in the sample (rare mentions oversampled, see
        :func:`scicomm.validation_sample`).
    coders
        Names of the people who code.
    overlap
        Pieces every coder codes, to measure agreement between people; the
        rest is shared out. By default, all of them.
    seed
        For the sample and the order of each sheet.

    Returns
    -------
    dict
        ``sample``, ``rules`` and the paths of the sheets.

    """
    from .exaggeration import claim_strength
    from .reproducibility import reproducibility_mentions, rules_as_codes, validation_sample

    target = Path(folder)
    target.mkdir(parents=True, exist_ok=True)
    d = pieces.astype({"unit_id": str}).drop_duplicates("unit_id")
    m = reproducibility_mentions(d, evidence=False)
    sample = validation_sample(d, m, n=n, seed=seed)
    sample.to_csv(target / "sample.csv", index=False)
    units = d[d["unit_id"].isin(sample["unit_id"])]
    ms = m[m["unit_id"].astype(str).isin(sample["unit_id"].astype(str))]
    rules = pd.concat([rules_as_codes(ms), claims_as_codes(claim_strength(units))], ignore_index=True)
    rules.to_csv(target / "rules.csv", index=False)
    ids = list(units["unit_id"])
    shared = ids if overlap is None else ids[: max(0, overlap)]
    rest = [] if overlap is None else ids[len(shared) :]
    sheets = {}
    book = _book()
    cols = [c for c in ("unit_id", "url", "title", "text") if c in units]
    for i, coder in enumerate(coders):
        mine = shared + rest[i :: len(coders)]
        path = coding_sheet(
            units[units["unit_id"].isin(mine)][cols],
            book,
            target / f"sheet_{coder}.csv",
            coder=coder,
            seed=seed + i,
        )
        sheets[coder] = path
    (target / "README.md").write_text(
        "# Validation of scicomm's rules\n\n"
        f"{len(units)} pieces, drawn with more of the rare mentions (see `sample.csv` and its `sampling_weight`).\n\n"
        "1. Each coder reads the codebook (`*_codebook.csv`) and fills their sheet, one row per piece, without "
        "looking at the rules' answers (`rules.csv`).\n"
        "2. Code the piece as published: headline and text.\n"
        "3. When done, run `scicomm.rule_accuracy(folder)` to see agreement between people and between the rules "
        "and people.\n",
        "utf-8",
    )
    return {"sample": sample, "rules": rules, "sheets": sheets}


def rule_accuracy(folder: str | Path, *, coders: Sequence[str] | None = None) -> dict[str, pd.DataFrame]:
    """Read the filled sheets of :func:`validation_kit` and compare people with each other and with the rules.

    Returns ``agreement`` (between people: :func:`scicomm.reliability`, when
    two or more coded the same pieces) and ``accuracy`` (the rules against
    the people's majority: :func:`scicomm.evaluate`).
    """
    target = Path(folder)
    sheets = sorted(target.glob("sheet_*.csv"))
    book = _book()
    people = read_codes([p for p in sheets if not p.name.endswith("_codebook.csv")], book=book)
    people = people[people["value"].notna() & (people["value"].astype(str).str.strip() != "")]
    names = list(coders or sorted(people["coder"].dropna().unique()))
    rules = pd.read_csv(target / "rules.csv", dtype=str)
    out: dict[str, pd.DataFrame] = {}
    if len(names) > 1:
        out["agreement"] = reliability(people[people["coder"].isin(names)], book=book)
    codes = pd.concat([people, rules[rules["unit_id"].isin(people["unit_id"])]], ignore_index=True)
    out["accuracy"] = evaluate(
        codes, reference=names if len(names) > 1 else names[0], candidates=["rules"], run=None
    )
    (target / "accuracy.json").write_text(
        json.dumps(
            {k: v.to_dict("records") for k, v in out.items()}, ensure_ascii=False, indent=2, default=str
        ),
        "utf-8",
    )
    return out
