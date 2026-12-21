"""Ready questions: one click runs a whole study and returns its results pack.

A recipe is a research question and the analyses that answer it. Each step
is one line of Python, and that line is what runs: the code the studio
records and exports is the analysis itself. Steps whose columns the data
lack, or that fail on them, are skipped and said so. :func:`results_pack`
puts the answer in one zip: a report, every table in Excel, the code and a
draft of the methods section.
"""

from __future__ import annotations

import io
import zipfile
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from html import escape
from typing import Any

import pandas as pd

import scicomm as sc

from .exports import flat, script, to_excel
from .methods import methods_text

__all__ = ["RECIPES", "Recipe", "Step", "results_pack", "run_recipe"]


@dataclass(frozen=True)
class Step:
    """One analysis: its line of code, the columns it needs and the heading of its table."""

    code: str
    needs: tuple[str, ...]
    heading: tuple[str, str]

    @property
    def name(self) -> str:
        """The variable the step assigns."""
        return self.code.split("=", 1)[0].strip()


@dataclass(frozen=True)
class Recipe:
    """A research question and the analyses that answer it."""

    id: str
    title: tuple[str, str]
    question: tuple[str, str]
    steps: tuple[Step, ...]


RECIPES: dict[str, Recipe] = {
    r.id: r
    for r in (
        Recipe(
            "hype",
            ("¿Se exagera la ciencia?", "Is the science exaggerated?"),
            (
                "¿Cuánto afirman las publicaciones frente a lo que permiten los estudios, y se premia la exageración?",
                "How strongly do posts claim compared with what the studies allow, and is exaggeration rewarded?",
            ),
            (
                Step("strength = sc.claim_strength(posts)", ("text",), ("Fuerza de las afirmaciones", "Claim strength")),
                Step("eng = sc.engagement(posts)", ("platform",), ("Interacción", "Engagement")),
                Step('by_claim = sc.compare(strength.merge(eng.drop(columns="platform"), on="unit_id"), "percentile", "claim_level")', ("text", "platform"), ("Interacción según la fuerza de la afirmación", "Engagement by claim strength")),
                Step("claims = sc.claims(posts)", ("text",), ("Afirmaciones verificables", "Checkable claims")),
                Step("mentions = sc.reproducibility_mentions(posts)", ("text",), ("Menciones a la reproducibilidad", "Reproducibility mentions")),
                Step("criteria = sc.health_news_criteria(posts, mentions=mentions)", ("text",), ("Criterios de calidad en salud", "Health news quality criteria")),
            ),
        ),
        Recipe(
            "voices",
            ("¿Quién habla?", "Who speaks?"),
            (
                "¿A quién se cita, con qué papel y con qué equilibrio de género e instituciones?",
                "Who is quoted, in what role, and with what balance of gender and institutions?",
            ),
            (
                Step("found = sc.quotes(posts)", ("text",), ("Citas directas", "Direct quotes")),
                Step("voices = sc.voices(posts, found)", ("text",), ("Voces por pieza", "Voices per piece")),
                Step("gender = sc.gender_balance(sc.speaker_gender(found))", ("text",), ("Equilibrio de género de las fuentes", "Gender balance of sources")),
                Step("institutions = sc.named_institutions(posts)", ("text",), ("Instituciones mencionadas", "Institutions named")),
            ),
        ),
        Recipe(
            "reach",
            ("Alcance y conversación", "Reach and conversation"),
            (
                "¿Dónde y cuándo se habla de la investigación, cuánta interacción logra y cuánto enlaza a las fuentes?",
                "Where and when is the research discussed, how much engagement does it get, and how often does it link to sources?",
            ),
            (
                Step('per_month = sc.over_time(posts, freq="MS", by="platform")', ("created_at", "platform"), ("Publicaciones por mes", "Posts per month")),
                Step("eng = sc.engagement(posts)", ("platform",), ("Interacción", "Engagement")),
                Step('by_platform = sc.compare(eng, "percentile", "platform")', ("platform",), ("Interacción por plataforma", "Engagement by platform")),
                Step("links = sc.science_links(posts)", ("text",), ("Enlaces a investigación", "Links to research")),
                Step("features = sc.text_features(posts)", ("text",), ("Rasgos del texto", "Text features")),
                Step('profile = sc.reproducibility_profile(posts, sc.reproducibility_mentions(posts))', ("text", "author_handle"), ("Perfil de las cuentas", "Account profile")),
            ),
        ),
    )
}  # fmt: skip


def run_recipe(recipe: Recipe, posts: pd.DataFrame) -> tuple[dict[str, Any], list[Step]]:
    """Run the steps of ``recipe`` that the data allow; return their results and the steps skipped."""
    space: dict[str, Any] = {"sc": sc, "posts": posts}
    results: dict[str, Any] = {}
    skipped: list[Step] = []
    for step in recipe.steps:
        if not all(c in posts.columns for c in step.needs):
            skipped.append(step)
            continue
        try:
            exec(step.code, space)  # the recipe's own constant code, never text from the user
        except Exception:  # a step that fails on these data is skipped, not fatal
            skipped.append(step)
            continue
        results[step.name] = space[step.name]
    return results, skipped


_CSS = """
body{font-family:'Trebuchet MS',sans-serif;color:#24163A;background:#F5F3FA;max-width:960px;margin:2rem auto;padding:0 1rem;line-height:1.5}
h1{font-size:2rem;color:#B3195C;margin-bottom:.2rem}h2{display:inline-block;background:#fff;border:2px solid #24163A;border-radius:14px 14px 14px 2px;padding:.2rem .8rem;margin-top:2rem;font-size:1.15rem}
table{border-collapse:collapse;font-size:.85rem;background:#fff;margin:.6rem 0}td,th{border:1px solid #E1DCEC;padding:.25rem .5rem;text-align:left}
th{background:#EDE8F6}.q{font-size:1.15rem;font-style:italic}.note{color:#6B5F80;font-size:.9rem}
"""


def _md_to_html(text: str) -> str:
    out = []
    for block in text.strip().split("\n\n"):
        if block.startswith("## "):
            out.append(f"<h2>{escape(block[3:])}</h2>")
        elif block.startswith("- "):
            items = "".join(f"<li>{escape(x[2:])}</li>" for x in block.splitlines())
            out.append(f"<ul>{items}</ul>")
        else:
            out.append(f"<p>{escape(block)}</p>")
    return "\n".join(out)


def _number(x: float) -> str:
    return f"{x:,.3g}"


def results_pack(
    recipe: Recipe,
    posts: pd.DataFrame,
    results: dict[str, Any],
    code: Sequence[str],
    *,
    lang: str = "en",
    skipped: Sequence[Step] = (),
    paper: bool = True,
) -> bytes:
    """Return the answer to a recipe as a zip: report (HTML), tables (Excel), code, methods and paper draft.

    ``code`` is the whole analysis as recorded (loading the data included), so
    that ``analysis.py`` runs on its own.

    With ``paper`` (and python-docx and matplotlib installed), the zip also
    holds ``paper.docx``, a Word draft of the paper, and its figures.
    """
    es = lang == "es"
    i = 0 if es else 1
    tables = {k: v for k, v in results.items() if isinstance(v, pd.DataFrame | pd.Series)}
    methods = methods_text(code, n=len(posts), lang=lang)
    head = recipe.title[i]
    parts = [
        f"<h1>{escape(head)}</h1>",
        f'<p class="q">{escape(recipe.question[i])}</p>',
        f'<p class="note">{len(posts):,} {"publicaciones" if es else "posts"}, '
        f"{datetime.now(timezone.utc):%Y-%m-%d}</p>",
    ]
    headings = {s.name: s.heading[i] for s in recipe.steps}
    for name, value in tables.items():
        parts.append(f"<h2>{escape(headings.get(name, name))}</h2>")
        if len(value) == 0:
            nothing = "Nada que señalar con estos datos." if es else "Nothing to report with these data."
            parts.append(f'<p class="note">{nothing}</p>')
            continue
        shown = flat(value).head(30)
        parts.append(shown.to_html(index=False, border=0, float_format=_number, na_rep=""))
    if skipped:
        names = ", ".join(s.heading[i] for s in skipped)
        lead = "No se pudo calcular con estos datos" if es else "Could not be computed with these data"
        parts.append(f'<p class="note">{lead}: {escape(names)}.</p>')
    parts.append(_md_to_html(methods))
    html = (
        f'<!DOCTYPE html><html lang="{lang}"><head><meta charset="utf-8"><title>{escape(head)}</title>'
        f"<style>{_CSS}</style></head><body>{''.join(parts)}</body></html>"
    )
    readme = (
        "report.html: el informe. tables.xlsx: todas las tablas. analysis.py: el código que lo repite.\n"
        "methods.md: un borrador de la sección de métodos, con sus referencias.\n"
        if es
        else "report.html: the report. tables.xlsx: every table. analysis.py: the code that repeats it.\n"
        "methods.md: a draft of the methods section, with its references.\n"
    )
    draft = _paper(tables, code, len(posts), lang, recipe, headings) if paper else None
    if draft:
        readme += (
            "paper.docx: un borrador del artículo en Word, con tablas APA y figuras. figures/: las figuras (PNG y SVG).\n"
            if es
            else "paper.docx: a Word draft of the paper, with APA tables and figures. figures/: the figures (PNG and SVG).\n"
        )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("report.html", html)
        zf.writestr("tables.xlsx", to_excel(tables or {"posts": posts}))
        zf.writestr("analysis.py", script(code))
        zf.writestr("methods.md", methods)
        if draft:
            zf.writestr("paper.docx", draft[0])
            for fname, data in draft[1].items():
                zf.writestr(f"figures/{fname}", data)
        zf.writestr("README.txt", readme)
    return buffer.getvalue()


def _paper(
    tables: dict[str, Any], code: Sequence[str], n: int, lang: str, recipe: Recipe, headings: dict[str, str]
) -> tuple[bytes, dict[str, bytes]] | None:
    """The Word draft and its figures, or None when python-docx or matplotlib is missing."""
    try:
        import docx  # noqa: F401
        import matplotlib  # noqa: F401
    except ImportError:
        return None
    from .draft import figures, paper_draft

    i = 0 if lang == "es" else 1
    doc = paper_draft(
        tables, code, n=n, lang=lang, title=recipe.title[i], question=recipe.question[i], headings=headings
    )
    return doc, figures(tables, code, lang, headings)
