"""Validation study: whether language models code science communication as people do.

Run the steps in order from the repository root::

    python validation/study.py collect  --query "vacunas" --query "mRNA" --since 2025-01-01
    python validation/study.py sample   --n 200
    python validation/study.py sheets   --coders ana luis
    #   ... two people fill validation/work/sheets/<coder>.csv ...
    python validation/study.py models   --ollama qwen2.5:14b --ollama llama3.1:8b --claude
    python validation/study.py evaluate

Everything is written under ``validation/work/`` (ignored by git: it holds
posts of real people). ``evaluate`` writes ``results/`` with reliability
among people, each model and the rule baseline against them, and each model's
stability, plus ``summary.md`` for the methods section.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

import scicomm as sc

WORK = Path(__file__).parent / "work"
CODEBOOKS = {
    "science_frames": sc.codebooks.science_frames,
    "checkworthy": sc.codebooks.checkworthy,
    "sentiment": sc.codebooks.sentiment,
    "purpose": sc.codebooks.purpose,
    "generic_frames": sc.codebooks.generic_frames,
    "institutional": sc.codebooks.institutional,
}


def _book(name: str) -> sc.Codebook:
    return CODEBOOKS[name]()


def _log(step: str, **info: object) -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    entry = {
        "step": step,
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "scicomm": sc.__version__,
        **info,
    }
    with (WORK / "log.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False, default=str) + "\n")


def collect(a: argparse.Namespace) -> None:
    """Collect posts from Bluesky (and YouTube if a key is set) for each query."""
    import os

    tables = []

    def take(label: str, fetch: Callable[[], pd.DataFrame]) -> None:
        try:
            t = fetch()
        except Exception as e:  # one failing source must not stop the others
            print(f"{label}: failed ({type(e).__name__}: {str(e)[:120]})")
            return
        print(f"{label}: {len(t)} posts")
        tables.append(t)

    if os.environ.get("BLUESKY_HANDLE") and os.environ.get("BLUESKY_APP_PASSWORD"):
        take("Bluesky login", lambda: (sc.bluesky_login(), pd.DataFrame())[1])
        for q in a.query:
            take(
                f"Bluesky search {q!r}",
                lambda q=q: sc.bluesky_search(q, since=a.since, lang=a.lang, max_results=a.max),
            )
    elif a.query:
        print("Bluesky search: no BLUESKY_HANDLE / BLUESKY_APP_PASSWORD, skipped.")
    for actor in a.account or []:
        take(f"Bluesky account {actor}", lambda actor=actor: sc.bluesky_author(actor, max_results=a.max))
    if os.environ.get("YOUTUBE_API_KEY") and a.query:
        for q in a.query:
            take(
                f"YouTube {q!r}",
                lambda q=q: sc.youtube_search(
                    q, published_after=a.since, language=a.lang, max_results=min(a.max, 300)
                ),
            )
    elif a.query:
        print("YouTube: no YOUTUBE_API_KEY, skipped.")
    if not tables:
        sys.exit("Nothing collected: set credentials or give --account.")
    posts = sc.combine(*tables)
    posts = posts[posts["text"].fillna("").str.len() >= a.min_chars]
    WORK.mkdir(parents=True, exist_ok=True)
    posts.to_csv(WORK / "posts.csv", index=False)
    _log(
        "collect",
        queries=a.query,
        accounts=a.account,
        since=a.since,
        lang=a.lang,
        posts=len(posts),
        by_platform=posts["platform"].value_counts().to_dict(),
    )
    print(f"{len(posts)} posts -> {WORK / 'posts.csv'}")


def sample(a: argparse.Namespace) -> None:
    """Draw a sample stratified by platform."""
    posts = pd.read_csv(WORK / "posts.csv")
    per = max(1, a.n // posts["platform"].nunique())
    parts = [g.sample(min(len(g), per), random_state=a.seed) for _, g in posts.groupby("platform")]
    s = pd.concat(parts).sample(frac=1, random_state=a.seed).head(a.n)
    s.to_csv(WORK / "sample.csv", index=False)
    _log("sample", n=len(s), seed=a.seed, by_platform=s["platform"].value_counts().to_dict())
    print(f"{len(s)} posts -> {WORK / 'sample.csv'}")


def sheets(a: argparse.Namespace) -> None:
    """Write one coding sheet per coder (shuffled differently) with the codebook beside it."""
    s = pd.read_csv(WORK / "sample.csv")
    book = _book(a.codebook)
    for i, coder in enumerate(a.coders, start=1):
        path = sc.coding_sheet(s, book, WORK / "sheets" / f"{coder}.csv", coder=coder, seed=i)
        print(f"{coder}: {path}")
    _log("sheets", coders=a.coders, codebook=f"{book.title} v{book.version}")


def models(a: argparse.Namespace) -> None:
    """Code the sample with each model, several runs each."""
    s = pd.read_csv(WORK / "sample.csv")
    book = _book(a.codebook)
    out = WORK / "models"
    out.mkdir(parents=True, exist_ok=True)
    jobs = [(f"ollama:{m}", sc.openai_asker(m, base_url=a.ollama_url, seed=a.seed)) for m in a.ollama or []]
    if a.claude:
        jobs.append((f"claude:{a.claude_model}", sc.claude_asker(a.claude_model)))
    for name, ask in jobs:
        codes = sc.code_texts(s, book, ask=ask, coder=name, runs=a.runs)
        codes.to_csv(out / f"{name.replace(':', '_').replace('/', '_')}.csv", index=False)
        print(f"{name}: {codes['status'].value_counts().to_dict()}")
    _log(
        "models",
        models=[n for n, _ in jobs],
        runs=a.runs,
        seed=a.seed,
        codebook=f"{book.title} v{book.version}",
    )


def _markdown(t: pd.DataFrame) -> str:
    """A table as Markdown, without extra dependencies."""
    if t.empty:
        return "(none)"
    cols = [str(c) for c in t.columns]
    rows = [" | ".join("" if pd.isna(v) else str(v) for v in r) for r in t.itertuples(index=False)]
    return "\n".join(["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)] + [f"| {r} |" for r in rows])


def _rule_codes(s: pd.DataFrame) -> pd.DataFrame:
    """The rule baseline for check-worthiness: a post is check-worthy if claims() finds a sentence."""
    found = set(sc.claims(s)["unit_id"])
    return pd.DataFrame(
        {
            "unit_id": s["unit_id"],
            "coder": "rules:claims",
            "variable": "checkworthy",
            "value": ["yes" if u in found else "no" for u in s["unit_id"]],
            "run": 1,
        }
    )


def evaluate(a: argparse.Namespace) -> None:
    """Reliability among people, models and rules against people, stability of models."""
    book = _book(a.codebook)
    s = pd.read_csv(WORK / "sample.csv")
    sheet_files = [p for p in sorted((WORK / "sheets").glob("*.csv")) if not p.stem.endswith("_codebook")]
    humans = sc.read_codes(sheet_files, book=book)
    people = sorted(humans["coder"].unique())
    model_files = sorted((WORK / "models").glob("*.csv"))
    machine = (
        pd.concat([pd.read_csv(p) for p in model_files], ignore_index=True) if model_files else humans.head(0)
    )
    parts = [humans, machine]
    if "checkworthy" in book.names:
        parts.append(_rule_codes(s))
    codes = pd.concat(parts, ignore_index=True)
    res = WORK / "results"
    res.mkdir(parents=True, exist_ok=True)
    rel = sc.reliability(humans, book=book)
    ev = sc.evaluate(codes, reference=people)
    stab = sc.stability(machine) if len(machine) and machine["run"].max() > 1 else pd.DataFrame()
    per_cat = (
        pd.concat(
            [
                sc.compare_coders(codes, c, people, per_category=True).assign(coder=c)
                for c in ev["coder"].unique()
            ],
            ignore_index=True,
        )
        if len(ev)
        else pd.DataFrame()
    )
    for name, t in [
        ("reliability_people", rel),
        ("models_vs_people", ev),
        ("stability", stab),
        ("per_category", per_cat),
    ]:
        t.to_csv(res / f"{name}.csv", index=False)
    platforms = ", ".join(f"{k}: {v}" for k, v in s["platform"].value_counts().items())
    lines = [
        f"# Validation: {book.title} v{book.version}",
        "",
        f"- Sample: {len(s)} posts ({platforms})",
        f"- Human coders: {', '.join(people)}",
        f"- Automatic coders: {', '.join(sorted(set(codes['coder']) - set(people)))}",
        f"- scicomm {sc.__version__}, {datetime.now(timezone.utc):%Y-%m-%d}",
        "",
        "## Reliability among people",
        "",
        _markdown(rel),
        "",
        "## Models and rules against people (majority of coders)",
        "",
        _markdown(ev),
        "",
    ]
    if len(stab):
        lines += ["## Stability of models across runs", "", _markdown(stab), ""]
    (res / "summary.md").write_text("\n".join(lines), "utf-8")
    _log("evaluate", people=people, coders=sorted(set(codes["coder"])))
    print((res / "summary.md").read_text("utf-8"))


def main(argv: list[str] | None = None) -> None:
    """Run one step of the study from the command line."""
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--codebook", default="checkworthy", choices=sorted(CODEBOOKS))
    sub = p.add_subparsers(dest="step", required=True)
    c = sub.add_parser("collect")
    c.add_argument("--query", action="append", default=[])
    c.add_argument("--account", action="append")
    c.add_argument("--since", default="2025-01-01")
    c.add_argument("--lang", default=None)
    c.add_argument("--max", type=int, default=500)
    c.add_argument("--min-chars", type=int, default=40)
    s = sub.add_parser("sample")
    s.add_argument("--n", type=int, default=200)
    s.add_argument("--seed", type=int, default=1)
    sh = sub.add_parser("sheets")
    sh.add_argument("--coders", nargs="+", required=True)
    m = sub.add_parser("models")
    m.add_argument("--ollama", action="append")
    m.add_argument("--ollama-url", default=sc.OLLAMA)
    m.add_argument("--claude", action="store_true")
    m.add_argument("--claude-model", default="claude-opus-5-5")
    m.add_argument("--runs", type=int, default=3)
    m.add_argument("--seed", type=int, default=1)
    sub.add_parser("evaluate")
    a = p.parse_args(argv)
    {"collect": collect, "sample": sample, "sheets": sheets, "models": models, "evaluate": evaluate}[a.step](
        a
    )


if __name__ == "__main__":
    main()
