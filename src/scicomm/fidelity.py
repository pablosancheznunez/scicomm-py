"""Fidelity: whether a post reports the research it cites as the research reports itself.

:func:`code_fidelity` gives a coder, model or person, each post together with
the title and abstract of the work it cites, and codes them with
:func:`scicomm.codebooks.fidelity` (or your own codebook): whether the main
finding is kept, whether causal language, certainty or the population are
stretched, whether advice is added and limitations mentioned (Sumner et al.,
2014; Haber et al., 2018). :func:`fidelity_pairs` builds the pairs for people
(``coding_sheet``) and models alike, so both code exactly the same material.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from . import codebooks
from ._core.coding import Asker, Codebook, code_texts
from .research import _work_id

__all__ = ["code_fidelity", "fidelity_pairs"]

INSTRUCTIONS = {
    "en": (
        "You are coding how faithfully a social media post reports a scientific study, for a content "
        "analysis study. You are given the post and the title and abstract of the study it cites. Judge "
        "the post only against the abstract: do not use what you know about the study or the topic. An "
        "abstract is a summary, so when it does not settle a question, choose 'unclear' where the "
        "codebook offers it. Simplifying is not distorting. Answer every variable with exactly one of "
        "its categories."
    ),
    "es": (
        "Estás codificando con qué fidelidad una publicación en redes sociales informa de un estudio "
        "científico, para un estudio de análisis de contenido. Se te dan la publicación y el título y el "
        "resumen del estudio que cita. Juzga la publicación solo frente al resumen: no uses lo que sepas "
        "del estudio o del tema. Un resumen es una síntesis: si no permite decidir, elige 'unclear' "
        "cuando el libro de códigos lo ofrezca. Simplificar no es distorsionar. Responde cada variable "
        "con exactamente una de sus categorías, escrita tal como aparece. La justificación (rationale) "
        "puede ir en español."
    ),
}


def fidelity_pairs(cited: pd.DataFrame, *, max_abstract: int = 4000, max_post: int = 3000) -> pd.DataFrame:
    """One unit per post and cited work with an abstract, ready to code.

    Parameters
    ----------
    cited
        The table of :func:`scicomm.cited_research` (with abstracts).
    max_abstract, max_post
        Characters kept of each abstract and post.

    Returns
    -------
    pandas.DataFrame
        ``unit_id`` (``<post unit_id>|<work>``), ``post_unit_id``, ``work``
        (DOI or OpenAlex id), ``title`` (of the work) and ``text`` (the post
        and the abstract, labelled), as :func:`code_texts` and
        ``coding_sheet`` expect. Works without an abstract are left out.

    """
    need = {"unit_id", "text", "abstract", "title"}
    if not need <= set(cited.columns):
        raise ValueError("fidelity_pairs() needs cited_research(posts) with abstracts=True.")
    d = cited.dropna(subset=["abstract"]).copy()
    d["work"] = _work_id(d)
    d = d.drop_duplicates(["unit_id", "work"])
    rows: list[dict[str, Any]] = []
    for r in d.to_dict("records"):
        year = r.get("year")
        year = int(year) if pd.notna(year) and year else None  # 2024, not 2024.0
        source = ", ".join(str(x) for x in (r.get("journal"), year) if pd.notna(x) and x)
        post = r["text"] if isinstance(r["text"], str) else ""
        body = (
            f"Post:\n{post[:max_post]}\n\n"
            f"Study cited: {r['title']}" + (f" ({source})" if source else "") + "\n"
            f"Abstract:\n{str(r['abstract'])[:max_abstract]}"
        )
        rows.append(
            {
                "unit_id": f"{r['unit_id']}|{r['work']}",
                "post_unit_id": r["unit_id"],
                "work": r["work"],
                "title": r["title"],
                "text": body,
            }
        )
    return pd.DataFrame(rows, columns=["unit_id", "post_unit_id", "work", "title", "text"])


def code_fidelity(
    cited: pd.DataFrame,
    book: Codebook | None = None,
    *,
    ask: Asker | None = None,
    model: str | None = None,
    coder: str | None = None,
    runs: int = 1,
    language: str = "en",
    cache: str | Path | None = None,
) -> pd.DataFrame:
    """Code how faithfully each post reports the work it cites.

    Parameters
    ----------
    cited
        The table of :func:`scicomm.cited_research`, or pairs from
        :func:`fidelity_pairs`.
    book
        The codebook; by default :func:`scicomm.codebooks.fidelity`.
    ask, model, coder, runs, cache
        As in :func:`scicomm.code_texts`.
    language
        Language of the instructions, ``"en"`` or ``"es"``.

    Returns
    -------
    pandas.DataFrame
        The long table of codes of :func:`code_texts`, plus ``post_unit_id``
        and ``work``, to join codes back to posts and works.

    """
    pairs = cited if {"post_unit_id", "work"} <= set(cited.columns) else fidelity_pairs(cited)
    book = book or codebooks.fidelity()
    lang = "es" if language.lower().startswith("es") else "en"
    codes = code_texts(
        pairs,
        book,
        context=(),
        ask=ask,
        model=model,
        coder=coder,
        runs=runs,
        instructions=INSTRUCTIONS[lang],
        cache=cache,
        max_chars=10000,
    )
    if codes.empty:  # no post cites a work with an abstract
        return codes.assign(post_unit_id=None, work=None)
    keys = pairs[["unit_id", "post_unit_id", "work"]].astype({"unit_id": str})
    return codes.merge(keys, on="unit_id", how="left")
