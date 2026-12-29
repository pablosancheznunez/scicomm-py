"""Files scicomm studio writes: spreadsheets, coding sheets, reports, projects and code.

These functions do not need Streamlit, so they can be tested and used on
their own.
"""

from __future__ import annotations

import io
import json
import re
import tempfile
import zipfile
from collections.abc import Iterable, Mapping
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .._core.coding import Codebook, coding_sheet
from .._core.columns import excel_ready
from .._version import __version__
from ..schema import conform

__all__ = [
    "PROJECT_VERSION",
    "coding_pack",
    "flat",
    "load_project",
    "posts_html",
    "save_project",
    "script",
    "to_excel",
]

PROJECT_VERSION = 1


def _cell(value: Any) -> Any:
    if isinstance(value, list | tuple | set | np.ndarray):
        return "; ".join(str(v) for v in value)
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False, default=str)
    return value


def flat(table: pd.DataFrame | pd.Series) -> pd.DataFrame:
    """Return a copy with list and dict cells as text, as spreadsheets need."""
    df = table.to_frame() if isinstance(table, pd.Series) else table
    if not isinstance(df.index, pd.RangeIndex):
        df = df.reset_index(drop=all(n is None for n in df.index.names))
    out = df.copy()
    out.attrs = {}
    for col in out.columns:
        if out[col].dtype == object:
            out[col] = out[col].map(_cell)
    return out


def to_excel(sheets: Mapping[str, pd.DataFrame | pd.Series]) -> bytes:
    """Return an Excel workbook with one sheet per table (needs openpyxl)."""
    buffer = io.BytesIO()
    used: set[str] = set()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        for name, table in sheets.items():
            sheet = re.sub(r"[\[\]:*?/\\]", " ", str(name))[:31] or "Sheet"
            base, n = sheet, 2
            while sheet.lower() in used:  # Excel does not tell capitals apart
                sheet = f"{base[:28]} {n}"
                n += 1
            used.add(sheet.lower())
            excel_ready(flat(table)).to_excel(writer, sheet_name=sheet, index=False)
    return buffer.getvalue()


def coding_pack(table: pd.DataFrame, book: Codebook, *, n: int | None = None, seed: int = 1) -> bytes:
    """Return a zip with a coding sheet (Excel and CSV) and its codebook, for people to code by hand.

    With ``n``, a random sample of ``n`` units (always the same for the same
    ``seed``) is drawn first. Give every coder the same file; read the filled
    sheets back with :func:`scicomm.read_codes`.
    """
    units = table.sample(n=min(n, len(table)), random_state=seed) if n else table
    buffer = io.BytesIO()
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for suffix in (".xlsx", ".csv"):
            coding_sheet(units, book, Path(tmp) / f"coding_sheet{suffix}", seed=seed)
        for p in sorted(Path(tmp).iterdir()):
            zf.write(p, arcname=p.name)
    return buffer.getvalue()


def _text(value: Any) -> str:
    """Return a value as text, empty when it is missing."""
    return "" if pd.api.types.is_scalar(value) and pd.isna(value) else str(value)


def _esc(text: Any) -> str:
    from html import escape

    return escape(_text(text))


def posts_html(
    posts: pd.DataFrame,
    colours: Mapping[str, str],
    *,
    limit: int = 8,
    labels: Mapping[str, str] | None = None,
) -> str:
    """Return posts as speech bubbles (HTML), each with its platform's colour, author, date and counts.

    ``labels`` names the counts (``views``, ``likes``, ``shares``, ``replies``)
    in the language of the page.
    """
    names = {"views": "views", "likes": "likes", "shares": "shares", "replies": "replies", **(labels or {})}
    parts = []
    for _, row in posts.head(limit).iterrows():
        platform = _text(row.get("platform")) or "other"
        text = _text(row.get("title")) if platform in ("youtube", "tiktok", "news") else ""
        text = text or _text(row.get("text"))
        text = text if len(text) <= 320 else text[:317].rstrip() + "…"
        when = _text(row.get("created_at"))[:10]
        counts = [
            f"{int(row[c]):,} {names[c]}"
            for c in ("views", "likes", "shares", "replies")
            if c in row and pd.notna(row[c])
        ]
        colour = colours.get(platform, colours.get("other", "#888888"))
        parts.append(
            f'<div class="sc-post" style="--c:{colour}">'
            f'<span class="who">{_esc(row.get("author_handle"))}</span> '
            f'<span class="when">{_esc(platform)}, {_esc(when)}</span>'
            f'<div class="what">{_esc(text)}</div>'
            f'<div class="counts">{", ".join(counts)}</div></div>'
        )
    return "\n".join(parts)


def script(code: Iterable[str], *, title: str = "Analysis made with scicomm studio") -> str:
    """Return a Python script that repeats, step by step, what was done in the studio."""
    created = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    head = [
        f"# {title}",
        f"# Written by scicomm {__version__} on {created}.",
        "# Run it with Python after: pip install scicomm",
        "",
        "import pandas as pd",
        "",
        "import scicomm as sc",
        "",
    ]
    return "\n".join(head + list(code)) + "\n"


def save_project(
    posts: pd.DataFrame, code: Iterable[str], *, settings: Mapping[str, Any] | None = None
) -> bytes:
    """Return a project file (zip): the posts, the code that made them and the settings."""
    buffer = io.BytesIO()
    meta = {
        "project_version": PROJECT_VERSION,
        "scicomm_version": __version__,
        "saved": datetime.now(timezone.utc).isoformat(),
        "provenance": posts.attrs.get("provenance"),
        "settings": dict(settings or {}),
    }
    code = list(code)
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("posts.json", flat(posts).to_json(orient="records", force_ascii=False))
        zf.writestr("analysis.py", script(code))
        zf.writestr("code.json", json.dumps(code, ensure_ascii=False, indent=1))
        zf.writestr("project.json", json.dumps(meta, ensure_ascii=False, indent=1, default=str))
    return buffer.getvalue()


def load_project(data: bytes) -> tuple[pd.DataFrame, list[str], dict[str, Any]]:
    """Read a project file: the posts, the code and the project's metadata."""
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        meta = json.loads(zf.read("project.json"))
        if meta.get("project_version", 0) > PROJECT_VERSION:
            raise ValueError("The project was saved by a newer scicomm; update scicomm to open it.")
        posts = conform(pd.read_json(io.BytesIO(zf.read("posts.json")), orient="records", dtype=False))
        code = json.loads(zf.read("code.json"))
    if meta.get("provenance"):
        posts.attrs["provenance"] = meta["provenance"]
    return posts, code, meta
