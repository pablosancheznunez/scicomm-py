"""Language models as research assistants, with people in charge.

* :func:`suggest_codebook` reads a sample of posts and proposes variables and
  categories: a draft for inductive coding, which people revise, pilot and
  version before any coding counts.
* :func:`review_queue` decides where people should look: units on which
  models disagree with each other or with themselves across runs, failed
  answers, and rare categories, ranked so that a limited review time is spent
  where errors are most likely.

Neither replaces the validation of :func:`scicomm.evaluate`: a model's
codebook still needs reliable human coding, and a review queue is a way to
find errors, not to estimate how many there are.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from typing import Any

import pandas as pd

from ._core.coding import Asker, Codebook, asker_for, codebook

__all__ = ["review_queue", "suggest_codebook"]

_SUGGEST = """You are helping researchers build a codebook for a content analysis of social media posts \
about science.

Research question: {question}

Read the {n} posts below and propose up to {max_variables} variables that would help answer the \
question. For each variable give a short identifier (lower case, underscores), a question a coder \
answers, and {min_categories} to {max_categories} mutually exclusive, exhaustive categories, each with \
a one-sentence definition precise enough for two coders to agree. Include a residual category \
("other" or "none") where needed. Prefer variables that can be judged from the post alone. Do not \
invent variables the posts give no evidence for.{language}

Posts:
{posts}"""

_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "variables": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "question": {"type": "string"},
                    "categories": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {"name": {"type": "string"}, "definition": {"type": "string"}},
                            "required": ["name", "definition"],
                            "additionalProperties": False,
                        },
                    },
                },
                "required": ["name", "question", "categories"],
                "additionalProperties": False,
            },
        },
        "rationale": {"type": "string"},
    },
    "required": ["variables", "rationale"],
    "additionalProperties": False,
}


def _ident(name: str) -> str:
    import re

    out = re.sub(r"[^a-z0-9_]+", "_", name.strip().lower()).strip("_")
    return out if out and not out[0].isdigit() else f"v_{out}"


def suggest_codebook(
    posts: pd.DataFrame,
    question: str,
    *,
    text: str = "text",
    sample: int = 60,
    max_variables: int = 5,
    categories: tuple[int, int] = (3, 7),
    language: str = "en",
    ask: Asker | None = None,
    model: str | None = None,
    seed: int = 1,
    max_chars: int = 600,
) -> Codebook:
    """Draft a codebook from a sample of posts with a language model.

    Parameters
    ----------
    posts
        A post table.
    question
        The research question the codebook should help answer.
    text
        Column with the text.
    sample
        Posts shown to the model (a random sample, ``seed`` fixed).
    max_variables, categories
        Most variables, and fewest and most categories per variable.
    language
        ``"es"`` asks for questions and definitions in Spanish (identifiers
        stay in lower-case ASCII).
    ask, model
        The model, as in :func:`scicomm.code_texts` (by default :func:`scicomm.default_model`).
    seed
        Seed of the sample.
    max_chars
        Characters kept of each post.

    Returns
    -------
    Codebook
        Version ``"draft"``, titled after the question. Revise it, save it
        (``book.save("codebook.json")``), pilot it with people and give it a
        version before coding.

    """
    d = posts.dropna(subset=[text])
    d = d[d[text].astype(str).str.strip() != ""]
    if d.empty:
        raise ValueError("suggest_codebook() needs posts with text.")
    s = d.sample(min(sample, len(d)), random_state=seed)
    shown = "\n".join(
        f"[{i + 1}] " + " ".join(str(t).split())[:max_chars] for i, t in enumerate(s[text].tolist())
    )
    lang = " Write the questions and definitions in Spanish." if language.lower().startswith("es") else ""
    prompt = _SUGGEST.format(
        question=question,
        n=len(s),
        max_variables=max_variables,
        min_categories=categories[0],
        max_categories=categories[1],
        language=lang,
        posts=shown,
    )
    asker = ask or asker_for(model)
    answer = dict(asker(prompt, _SCHEMA, None))
    if answer.get("_status", "ok") != "ok":
        raise RuntimeError(f"The model gave no codebook ({answer['_status']}).")
    spec: dict[str, Any] = {}
    for v in answer.get("variables") or []:
        cats = {
            _ident(c["name"]): c.get("definition", "") for c in v.get("categories") or [] if c.get("name")
        }
        if len(cats) >= 2:
            spec[_ident(v["name"])] = {"question": v.get("question", v["name"]), "categories": cats}
    if not spec:
        raise RuntimeError("The model's answer had no usable variables: " + json.dumps(answer)[:300])
    title = question if len(question) <= 80 else question[:77] + "..."
    return codebook(dict(list(spec.items())[:max_variables]), title=title, version="draft")


def _modal(s: pd.Series) -> Any:
    """Return the most frequent value (the first, on ties), or None."""
    m = s.mode()
    return m.iloc[0] if len(m) else None


def review_queue(
    codes: pd.DataFrame,
    *,
    people: Sequence[str] = (),
    rare: float = 0.05,
    limit: int | None = None,
) -> pd.DataFrame:
    """Rank coded units for human review, most likely errors first.

    Parameters
    ----------
    codes
        Codes from :func:`scicomm.code_texts`, :func:`scicomm.code_images` or
        :func:`scicomm.code_fidelity`, of one or several models, with one or
        several runs; codes of people may be included.
    people
        Coders who are people: units they already coded are left out, and
        their codes are not counted as model disagreement.
    rare
        Categories given to fewer than this share of units by a model are
        flagged: rare categories are where models err most and samples are
        thinnest.
    limit
        Rows returned (all by default).

    Returns
    -------
    pandas.DataFrame
        One row per unit and variable that deserves a look: ``unit_id``,
        ``variable``, ``values`` (``coder=value`` for every model and run),
        ``reasons`` (``failed``, ``unstable``, ``models_disagree``,
        ``rare_category``) and ``priority`` (higher first).

    """
    d = codes.copy()
    if "run" not in d:
        d["run"] = 1
    if "status" not in d:
        d["status"] = "ok"
    human_units = set(d.loc[d["coder"].isin(people), "unit_id"])
    m = d[~d["coder"].isin(people) & ~d["unit_id"].isin(human_units)].copy()
    if m.empty:
        return pd.DataFrame(columns=["unit_id", "variable", "values", "reasons", "priority"])
    m["value"] = m["value"].astype("object")
    ok = m[m["status"] == "ok"]
    share = (
        ok.groupby(["coder", "variable"])["value"].value_counts(normalize=True).rename("share").reset_index()
    )
    rare_keys = {
        (str(c), str(v), x)
        for c, v, x, sh in share[["coder", "variable", "value", "share"]].itertuples(index=False)
        if float(sh) < rare
    }
    rows = []
    for (uid, var), g in m.groupby(["unit_id", "variable"], sort=False):
        reasons, priority = [], 0.0
        if (g["status"] != "ok").any():
            reasons.append("failed")
            priority += 3
        good = g[g["status"] == "ok"]
        runs = good.groupby("coder")["value"].nunique()
        if (runs > 1).any():
            reasons.append("unstable")
            priority += 2 * float((runs > 1).sum())
        modal = good.groupby("coder")["value"].agg(_modal)
        if modal.nunique() > 1:
            reasons.append("models_disagree")
            priority += 2 + modal.nunique() - 2
        if any((str(r["coder"]), str(var), r["value"]) in rare_keys for r in good.to_dict("records")):
            reasons.append("rare_category")
            priority += 1
        if reasons:
            values = " ".join(f"{r['coder']}#{r['run']}={r['value']}" for r in g.to_dict("records"))
            rows.append(
                {
                    "unit_id": uid,
                    "variable": var,
                    "values": values,
                    "reasons": " ".join(reasons),
                    "priority": priority,
                }
            )
    out = pd.DataFrame(rows, columns=["unit_id", "variable", "values", "reasons", "priority"])
    out = out.sort_values(["priority", "unit_id"], ascending=[False, True], kind="stable").reset_index(
        drop=True
    )
    return out.head(limit) if limit else out
