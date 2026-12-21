"""The draft of a paper, in Word: method, results with tables and figures, limitations, references.

:func:`paper_draft` turns what was done in the studio into a ``.docx`` that a
researcher who does not program can open, correct and complete: the methods
text with its references, one subsection per result (a sentence that reports
it, an APA table and, when the table has a clear shape, a figure ready for a
journal), the limitations of each method and of these data, and a data
availability statement. :func:`figures` gives the figures on their own, as
300 dpi PNG and SVG. The writing itself is shared with the other studios
(:mod:`scicomm._core.paper`); this module says what each scicomm result is.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

import pandas as pd

from .._core.paper import Result, figure_files, unique_headings, write_paper, zip_files
from .explain import EXPLAIN, MEASURE, functions_by_name, summarise
from .methods import methods_text

__all__ = ["figures", "figures_zip", "paper_draft", "result_tables"]

SOFTWARE = "scicomm studio"


def results_of(
    results: Mapping[str, Any],
    code: Sequence[str],
    lang: str = "en",
    headings: Mapping[str, str] | None = None,
) -> list[Result]:
    """Return each table among the results as a :class:`~scicomm._core.paper.Result`, in order."""
    from .recipes import RECIPES

    i = 0 if lang == "es" else 1
    known = {s.name: s.heading[i] for r in RECIPES.values() for s in r.steps}
    known.update(headings or {})
    made_by = functions_by_name(code)
    out = []
    for name, value in results.items():
        if not isinstance(value, pd.DataFrame | pd.Series):
            continue
        fn = made_by.get(name, "")
        explain = EXPLAIN.get(fn)
        heading = known.get(name) or (
            explain.get("title", lang) if explain else name.replace("_", " ").capitalize()
        )
        limits = f"{explain.get('title', lang)}: {explain.get('limits', lang)}" if explain else ""
        out.append(Result(name, heading, summarise(fn, value), MEASURE.get(fn), limits))
    return unique_headings(out)


def result_tables(
    results: Mapping[str, Any],
    code: Sequence[str],
    lang: str = "en",
    headings: Mapping[str, str] | None = None,
) -> list[tuple[str, str, pd.DataFrame | pd.Series, str | None]]:
    """Return ``(name, heading, table, function)`` for each table among the results."""
    made_by = functions_by_name(code)
    return [
        (r.name, r.heading, r.table, made_by.get(r.name)) for r in results_of(results, code, lang, headings)
    ]


def _data_note(lang: str) -> str:
    if lang == "es":
        return (
            "Las publicaciones se reunieron de las plataformas indicadas en el método, respetando sus condiciones de uso. "
            "Las tablas de resultados (tables.xlsx) y el código en Python que reproduce el análisis (analysis.py), "
            "escrito por scicomm studio, se depositan en [repositorio, p. ej. Zenodo u OSF, con su DOI]. Por la "
            "privacidad de las personas y las condiciones de las plataformas, se comparten los identificadores de las "
            "publicaciones y no sus textos."
        )
    return (
        "The posts were gathered from the platforms given in the method, within their terms of use. The results "
        "tables (tables.xlsx) and the Python code that reproduces the analysis (analysis.py), written by scicomm "
        "studio, are deposited at [repository, e.g. Zenodo or OSF, with its DOI]. For people's privacy and the "
        "platforms' terms, the post identifiers are shared rather than their texts."
    )


def paper_draft(
    results: Mapping[str, Any],
    code: Sequence[str],
    *,
    n: int | None = None,
    lang: str = "en",
    title: str | None = None,
    question: str | None = None,
    headings: Mapping[str, str] | None = None,
) -> bytes:
    """Return the Word draft of a paper made from the studio's results and recorded code."""
    return write_paper(
        results_of(results, code, lang, headings),
        methods_text(code, n=n, lang=lang),
        software=SOFTWARE,
        data_note=_data_note(lang),
        lang=lang,
        title=title,
        question=question,
    )


def figures(
    results: Mapping[str, Any],
    code: Sequence[str],
    lang: str = "en",
    headings: Mapping[str, str] | None = None,
) -> dict[str, bytes]:
    """Return ``{file name: bytes}``: a figure (300 dpi PNG and SVG) for each result table with a clear shape."""
    return figure_files(results_of(results, code, lang, headings), lang)


def figures_zip(results: Mapping[str, Any], code: Sequence[str], lang: str = "en") -> bytes:
    """Return the figures of :func:`figures` as a zip."""
    return zip_files(figures(results, code, lang))
