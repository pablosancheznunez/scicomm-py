# ruff: noqa: E501
"""A report to share, and a manifest that makes a study reproducible.

:func:`report` writes one self-contained HTML page with what a study found:
the corpus (pieces per platform, kind and outlet, period), the
reproducibility profile of each outlet, what pieces tell of what studies did,
what press releases lose on the way to the news, and who speaks. It has no
scripts and no external files: open it, send it, print it.

:func:`manifest` writes what someone needs to repeat the study: versions of
scicomm and its dependencies, when and how each table was collected (queries,
sources, periods, sizes), codebooks with their versions, coders and models,
and a fingerprint of the units, without any text.
"""

from __future__ import annotations

import hashlib
import json
import platform
import sys
from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from typing import Any

import pandas as pd

from ._core.coding import Codebook
from ._version import __version__

__all__ = ["manifest", "report"]

_CSS = """
body{font:15px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#1f2328;max-width:1100px;margin:2rem auto;padding:0 1rem}
h1{font-size:1.6rem;margin-bottom:.2rem}h2{font-size:1.2rem;margin-top:2.2rem;border-bottom:1px solid #d0d7de;padding-bottom:.3rem}
.sub{color:#59636e;margin-top:0}.cards{display:flex;gap:1rem;flex-wrap:wrap;margin:1rem 0}
.card{border:1px solid #d0d7de;border-radius:8px;padding:.7rem 1rem;min-width:9rem}.card b{display:block;font-size:1.4rem}
table{border-collapse:collapse;width:100%;font-size:13px;margin:.5rem 0}th,td{padding:.3rem .5rem;border-bottom:1px solid #eaeef2;text-align:left;vertical-align:top}
th{background:#f6f8fa;font-weight:600}td.n{text-align:right;font-variant-numeric:tabular-nums}
.bar{display:inline-block;height:.6rem;background:#2f6feb;border-radius:2px;margin-right:.3rem;vertical-align:middle}
.note{color:#59636e;font-size:13px}
"""


def _pct(v: Any) -> str:
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return ""
    w = max(0.0, min(1.0, float(v)))
    return f'<span class="bar" style="width:{w * 80:.0f}px"></span>{w * 100:.0f}%'


def _table(d: pd.DataFrame, *, pct: Sequence[str] = (), max_rows: int = 40) -> str:
    if d is None or d.empty:
        return '<p class="note">No data.</p>'
    d = d.head(max_rows)
    head = "".join(f"<th>{escape(str(c))}</th>" for c in d.columns)
    body = []
    for r in d.itertuples(index=False):
        cells = []
        for c, v in zip(d.columns, r, strict=True):
            if c in pct or str(c).startswith("pct_"):
                cells.append(f'<td class="n">{_pct(v)}</td>')
            elif isinstance(v, int | float) and not isinstance(v, bool):
                cells.append(
                    f'<td class="n">{"" if pd.isna(v) else f"{v:,.3g}" if isinstance(v, float) else f"{v:,}"}</td>'
                )
            else:
                cells.append(
                    f"<td>{escape('' if v is None or (isinstance(v, float) and pd.isna(v)) else str(v))}</td>"
                )
        body.append("<tr>" + "".join(cells) + "</tr>")
    return f"<table><thead><tr>{head}</tr></thead><tbody>{''.join(body)}</tbody></table>"


def report(
    pieces: pd.DataFrame,
    file: str | Path,
    *,
    title: str = "Science communication report",
    mentions: pd.DataFrame | None = None,
    gap: pd.DataFrame | None = None,
    chain: pd.DataFrame | None = None,
    coverage: pd.DataFrame | None = None,
    voices: pd.DataFrame | None = None,
    by: str = "author_handle",
    notes: str | None = None,
    sections: Mapping[str, pd.DataFrame] | None = None,
) -> Path:
    """Write a self-contained HTML report of a corpus and of what scicomm measured on it.

    Parameters
    ----------
    pieces
        Posts, news items and press releases (the post table).
    file
        Where to write the page.
    title
        Title of the page.
    mentions
        :func:`scicomm.reproducibility_mentions` of the pieces: profile by
        ``by``.
    gap
        :func:`scicomm.reproducibility_gap`: what pieces tell of what studies did.
    chain, coverage
        :func:`scicomm.chain_mentions` and :func:`scicomm.churnalism` (or
        :func:`scicomm.release_coverage`): what is kept and lost from
        releases, and how much is copied.
    voices
        :func:`scicomm.voices`: who speaks, by ``by``.
    by
        Column of ``pieces`` to group by (outlet by default).
    notes
        A paragraph shown under the title (sources, period, caveats).
    sections
        More tables to show, by heading (exaggeration, gender of sources,
        regions...). Columns named ``pct_*`` or ``share_*`` are drawn as bars.

    """
    from .chain import chain_summary
    from .reproducibility import gap_summary, reproducibility_profile

    d = pieces.astype({"unit_id": str})
    when = pd.to_datetime(d["created_at"], utc=True, errors="coerce")
    kinds = d.groupby(["platform", "kind"], dropna=False).size().rename("pieces").reset_index()
    groups = d.groupby(by, dropna=False).size().rename("pieces").sort_values(ascending=False).reset_index()
    parts = [
        f"<h1>{escape(title)}</h1>",
        f'<p class="sub">scicomm {__version__} · {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC</p>',
    ]
    if notes:
        parts.append(f"<p>{escape(notes)}</p>")
    parts.append(
        '<div class="cards">'
        f'<div class="card"><b>{len(d):,}</b>pieces</div>'
        f'<div class="card"><b>{d[by].nunique():,}</b>{escape(by.replace("_", " "))}s</div>'
        f'<div class="card"><b>{when.min():%Y-%m-%d}</b>first</div>'
        f'<div class="card"><b>{when.max():%Y-%m-%d}</b>last</div>'
        "</div>"
        if when.notna().any()
        else f'<div class="cards"><div class="card"><b>{len(d):,}</b>pieces</div></div>'
    )
    parts += ["<h2>Corpus</h2>", _table(kinds), _table(groups, max_rows=30)]
    if mentions is not None:
        prof = reproducibility_profile(d, mentions, by=by)
        cols = [by, "units", "transparency", "pct_replication_any", "pct_open_science", "pct_preprint",
                "pct_study_design", "pct_sample_size", "pct_limitations", "pct_uncertainty",
                "pct_independent_expert", "pct_source_cited", "pct_novelty_claim"]  # fmt: skip
        parts += [
            "<h2>What pieces say about reproducibility and open science</h2>",
            '<p class="note">Share of pieces with each mention, found by rules (validate them before reporting). '
            "Transparency: share of ten items present.</p>",
            _table(prof[[c for c in cols if c in prof]], pct=("transparency",)),
        ]
    if gap is not None and len(gap):
        parts += [
            "<h2>Do pieces tell what the studies did?</h2>",
            '<p class="note">For each practice: studies that did it, and the share of pieces that said so.</p>',
            _table(gap_summary(gap)),
        ]
    if coverage is not None and len(coverage) and "reuse" in coverage:
        reuse = coverage.groupby("outlet", dropna=False).agg(
            links=("unit_id", "size"),
            copied_share=("copied_share", "mean"),
            pct_copy=("reuse", lambda s: (s == "copy").mean()),
            pct_heavy=("reuse", lambda s: (s == "heavy").mean()),
        )
        parts += [
            "<h2>How much do pieces copy press releases?</h2>",
            _table(reuse.sort_values("links", ascending=False).reset_index(), pct=("copied_share",)),
        ]
    if chain is not None and len(chain):
        parts += [
            "<h2>What is kept and lost from release to piece</h2>",
            '<p class="note">pct_kept: of the releases that had it, share of pieces that kept it; pct_added: '
            "of those that lacked it, share of pieces that added it.</p>",
            _table(chain_summary(chain)),
        ]
    if voices is not None and len(voices):
        v = d[["unit_id", by]].merge(voices.astype({"unit_id": str}), on="unit_id")
        kinds_v = [
            c for c in ("author", "independent", "expert", "industry", "official", "patient_public") if c in v
        ]
        g = v.groupby(by)
        tab = g[kinds_v].mean().add_prefix("pct_")
        tab.insert(0, "mean_speakers", g["n_speakers"].mean().round(2))
        tab.insert(0, "pieces", g.size())
        parts += ["<h2>Who speaks</h2>", _table(tab.sort_values("pieces", ascending=False).reset_index())]
    for heading, table in (sections or {}).items():
        pct = [c for c in table.columns if str(c).startswith(("pct_", "share_"))]
        parts += [f"<h2>{escape(heading)}</h2>", _table(table, pct=pct)]
    parts.append('<p class="note">Made with scicomm (https://pablosancheznunez.com/scicomm-py/).</p>')
    html = f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{escape(title)}</title><style>{_CSS}</style></head><body>{"".join(parts)}</body></html>'
    path = Path(file)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html, "utf-8")
    return path


def _versions() -> dict[str, str]:
    out = {"scicomm": __version__, "python": sys.version.split()[0], "platform": platform.platform()}
    for mod in (
        "pandas",
        "numpy",
        "requests",
        "PIL",
        "anthropic",
        "sentence_transformers",
        "faster_whisper",
        "trafilatura",
    ):
        try:
            m = __import__(mod)
            out[mod] = str(getattr(m, "__version__", "?"))
        except ImportError:
            continue
    return out


def _describe(name: str, t: pd.DataFrame) -> dict[str, Any]:
    info: dict[str, Any] = {"rows": len(t), "columns": list(map(str, t.columns))}
    if "unit_id" in t:
        ids = sorted(map(str, t["unit_id"].dropna().unique()))
        info["units"] = len(ids)
        info["units_sha256"] = hashlib.sha256("\n".join(ids).encode("utf-8")).hexdigest()
    for col in ("platform", "kind", "author_handle", "coder", "variable"):
        if col in t and t[col].nunique() <= 200:
            info[f"{col}_counts"] = {str(k): int(v) for k, v in t[col].value_counts(dropna=False).items()}
    if "query" in t:
        info["queries"] = sorted(map(str, t["query"].dropna().unique()))[:500]
    for col in ("created_at", "retrieved_at"):
        if col in t:
            w = pd.to_datetime(t[col], utc=True, errors="coerce")
            if w.notna().any():
                info[f"{col}_range"] = [f"{w.min():%Y-%m-%dT%H:%M:%SZ}", f"{w.max():%Y-%m-%dT%H:%M:%SZ}"]
    if "run" in t:
        info["runs"] = sorted(map(str, t["run"].dropna().unique()))
    return info


def manifest(
    file: str | Path,
    tables: Mapping[str, pd.DataFrame],
    *,
    codebooks: Sequence[Codebook] = (),
    models: Mapping[str, str] | None = None,
    notes: str | None = None,
) -> dict[str, Any]:
    """Write a JSON manifest of a study: versions, tables (sources, queries, periods, sizes), codebooks and models.

    Parameters
    ----------
    file
        Where to write it (``.json``).
    tables
        The study's tables by name (posts, news, codes...). Only their
        descriptions are written, with a SHA-256 fingerprint of the
        ``unit_id`` list, never texts: share the manifest and the identifiers,
        not the content.
    codebooks
        Codebooks used, saved whole (questions, categories, examples, version).
    models
        Coders that are models, and what they were: ``{"qwen": "qwen2.5:14b via Ollama 0.6, seed 1"}``.
    notes
        Free text: decisions, exclusions, preregistration.

    """
    out: dict[str, Any] = {
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "versions": _versions(),
        "tables": {k: _describe(k, v) for k, v in tables.items()},
        "codebooks": [
            {
                "title": b.title,
                "version": b.version,
                "variables": [v.__dict__ for v in b.variables],
                "examples": b.examples,
            }
            for b in codebooks
        ],
        "models": dict(models or {}),
        "notes": notes,
    }
    path = Path(file)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2, default=str), "utf-8")
    return out
