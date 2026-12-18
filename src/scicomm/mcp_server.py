"""scicomm as an MCP server, so that an AI assistant can run studies with it.

Start it with ``scicomm mcp`` (needs ``pip install "scicomm[mcp]"``) and add
it to an assistant that speaks the Model Context Protocol, such as Claude
Desktop or Claude Code::

    {"mcpServers": {"scicomm": {"command": "scicomm", "args": ["mcp"]}}}

The server keeps one set of posts in memory. The assistant gathers it (the
example, Bluesky, Mastodon, YouTube, the news or exported files), asks one of
the ready questions of the studio, and saves the answer as a results pack.
Every step is recorded as Python code, so what the assistant did can be
checked and run again without it. Keys and passwords are read from the
environment (``BLUESKY_HANDLE``, ``BLUESKY_APP_PASSWORD``, ``YOUTUBE_API_KEY``),
never passed through the conversation.

The tools are plain methods of :class:`Assistant`, usable and testable
without the MCP library.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

import scicomm as sc

from . import __version__
from .studio.exports import flat, script
from .studio.methods import methods_text
from .studio.recipes import RECIPES, Step, results_pack, run_recipe

__all__ = ["Assistant", "build_server", "main"]

INSTRUCTIONS = (
    "scicomm studies science communication on social media and in the news: reach, claims and "
    "exaggeration, links to research, voices and reproducibility. Gather posts first (load_example, "
    "search_bluesky, mastodon_hashtag, search_youtube, search_news or read_files), then call questions "
    "and answer. Every step is recorded as Python code (script). Rule-based measures are approximations: "
    "say so when you report them, and cite the package with the reference in the methods text."
)


def _markdown(df: pd.DataFrame | pd.Series, rows: int = 10) -> str:
    table = flat(df).head(rows)
    floats = table.select_dtypes("float").columns
    table[floats] = table[floats].round(3)
    try:
        return str(table.to_markdown(index=False))
    except ImportError:  # tabulate is optional
        return table.to_csv(index=False)


class Assistant:
    """The state of one conversation: the posts, the code that produced them and the last answer."""

    def __init__(self) -> None:
        """Start with no posts."""
        self.posts: pd.DataFrame | None = None
        self.code: list[str] = []
        self.label = ""
        self.answer: tuple[str, dict[str, Any], list[Step]] | None = None

    def _load(self, posts: pd.DataFrame, label: str, code: list[str]) -> str:
        self.posts, self.label, self.code, self.answer = posts.reset_index(drop=True), label, code, None
        return self.summary()

    def _need(self) -> pd.DataFrame:
        if self.posts is None:
            raise ValueError("No posts loaded: call load_example, a search or read_files first.")
        return self.posts

    # gathering -------------------------------------------------------------------------------------

    def load_example(self) -> str:
        """Load the example: 360 invented posts about five real studies, on five platforms."""
        return self._load(sc.example_posts(), "Invented example", ["posts = sc.example_posts()"])

    def search_bluesky(self, query: str, max_results: int = 500) -> str:
        """Search Bluesky posts (signs in with BLUESKY_HANDLE and BLUESKY_APP_PASSWORD from the environment)."""
        sc.bluesky_login()
        posts = sc.bluesky_search(query, max_results=int(max_results))
        code = ["sc.bluesky_login()  # BLUESKY_HANDLE, BLUESKY_APP_PASSWORD",
                f"posts = sc.bluesky_search({query!r}, max_results={int(max_results)})"]  # fmt: skip
        return self._load(posts, f"Bluesky: {query}", code)

    def bluesky_thread(self, link: str) -> str:
        """Gather a Bluesky post and all its replies, from its bsky.app link."""
        posts = sc.bluesky_thread(link)
        return self._load(posts, f"Bluesky thread {link}", [f"posts = sc.bluesky_thread({link!r})"])

    def mastodon_hashtag(
        self, hashtag: str, instance: str = "mastodon.social", max_results: int = 400
    ) -> str:
        """Gather Mastodon posts with a hashtag, from a server's public timeline (no key)."""
        tag = hashtag.lstrip("#")
        posts = sc.mastodon_hashtag(tag, instance=instance, max_results=int(max_results))
        call = f"sc.mastodon_hashtag({tag!r}, instance={instance!r}, max_results={int(max_results)})"
        return self._load(posts, f"Mastodon #{tag}", [f"posts = {call}"])

    def search_youtube(self, query: str, max_results: int = 200, with_comments: bool = False) -> str:
        """Search YouTube videos (YOUTUBE_API_KEY from the environment), optionally with their comments."""
        posts = sc.youtube_search(query, max_results=int(max_results))
        code = [f"posts = sc.youtube_search({query!r}, max_results={int(max_results)})  # YOUTUBE_API_KEY"]
        if with_comments and len(posts):
            comments = sc.youtube_comments(posts["post_id"].dropna().tolist(), max_per_video=100)
            posts = sc.combine(posts, comments)
            code += ["comments = sc.youtube_comments(posts['post_id'].dropna().tolist(), max_per_video=100)",
                     "posts = sc.combine(posts, comments)"]  # fmt: skip
        return self._load(posts, f"YouTube: {query}", code)

    def search_news(self, query: str, language: str = "es", country: str = "ES") -> str:
        """Search recent news headlines through Google News (no key)."""
        posts = sc.google_news(query, lang=language, country=country.upper())
        call = f"sc.google_news({query!r}, lang={language!r}, country={country.upper()!r})"
        return self._load(posts, f"News: {query}", [f"posts = {call}"])

    def read_files(self, paths: list[str], preset: str = "") -> str:
        """Read exported posts (CSV, JSON, Excel, Parquet); ``preset`` names the format (tiktok, x, reddit...)."""
        posts = sc.read_posts([Path(p) for p in paths], preset=preset or None)
        arg = f", preset={preset!r}" if preset else ""
        return self._load(posts, ", ".join(Path(p).name for p in paths),
                          [f"posts = sc.read_posts({[str(p) for p in paths]!r}{arg})"])  # fmt: skip

    # looking ---------------------------------------------------------------------------------------

    def summary(self) -> str:
        """Describe the posts loaded: how many, from which platforms and dates, and the busiest accounts."""
        posts = self._need()
        lines = [f"{len(posts):,} posts loaded ({self.label})."]
        if "platform" in posts:
            lines.append(
                "Platforms: "
                + "; ".join(f"{k} ({v})" for k, v in posts["platform"].value_counts().items())
                + "."
            )
        if "created_at" in posts and posts["created_at"].notna().any():
            dates = pd.to_datetime(posts["created_at"], errors="coerce", utc=True)
            lines.append(f"Dates: {dates.min():%Y-%m-%d} to {dates.max():%Y-%m-%d}.")
        if "author_handle" in posts:
            top = posts["author_handle"].value_counts().head(5)
            lines.append("Busiest accounts: " + "; ".join(f"{k} ({v})" for k, v in top.items()) + ".")
        lines.append("Ready questions: " + ", ".join(RECIPES) + " (see questions).")
        return "\n".join(lines)

    def questions(self) -> str:
        """List the ready research questions that ``answer`` can run."""
        return "\n".join(f"- {r.id}: {r.question[1]}" for r in RECIPES.values())

    def answer_question(self, question: str) -> str:
        """Run every analysis that answers a ready question and return its tables and methods text."""
        posts = self._need()
        if question not in RECIPES:
            raise ValueError(f"Unknown question {question!r}; choose one of {', '.join(RECIPES)}.")
        recipe = RECIPES[question]
        results, skipped = run_recipe(recipe, posts)
        for step in recipe.steps:
            if step.name in results and step.code not in self.code:
                self.code.append(step.code)
        self.answer = (question, results, skipped)
        parts = [f"# {recipe.title[1]}", recipe.question[1], ""]
        for step in recipe.steps:
            if step.name in results:
                value = results[step.name]
                parts += [
                    f"## {step.heading[1]}",
                    _markdown(value) if len(value) else "Nothing to report.",
                    "",
                ]
        if skipped:
            parts.append("Not computed with these data: " + ", ".join(s.heading[1] for s in skipped) + ".")
        parts.append(methods_text(self.code, n=len(posts), lang="en"))
        return "\n".join(parts)

    def save_answer(self, path: str, language: str = "en") -> str:
        """Save the last answer as a zip: report (HTML), tables (Excel), code and methods."""
        if self.answer is None:
            raise ValueError("No answer yet: call answer first.")
        question, results, skipped = self.answer
        data = results_pack(
            RECIPES[question], self._need(), results, self.code, lang=language, skipped=skipped
        )
        out = Path(path).expanduser()
        if out.suffix != ".zip":
            out = out.with_suffix(".zip")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
        return f"Saved {out.resolve()} ({len(data):,} bytes)."

    def methods(self, language: str = "en") -> str:
        """Draft the methods section of what was done, with its references."""
        return methods_text(self.code, n=None if self.posts is None else len(self.posts), lang=language)

    def script(self) -> str:
        """Return the Python code of everything done so far; it repeats the analysis without the assistant."""
        return script(self.code, title=f"Analysis made with scicomm {__version__} through MCP")


TOOLS = ("load_example", "search_bluesky", "bluesky_thread", "mastodon_hashtag", "search_youtube", "search_news",
         "read_files", "summary", "questions", "answer_question", "save_answer", "methods", "script")  # fmt: skip


def build_server(assistant: Assistant | None = None) -> Any:
    """Return the MCP server, with one tool per method of :class:`Assistant`."""
    try:  # mcp 2
        from mcp.server.mcpserver import MCPServer as Server
    except ImportError:  # mcp 1
        from mcp.server.fastmcp import FastMCP as Server  # type: ignore[no-redef,attr-defined,unused-ignore]

    helper = assistant or Assistant()
    server = Server("scicomm", instructions=INSTRUCTIONS)
    for name in TOOLS:
        server.tool(name=name.replace("answer_question", "answer"))(getattr(helper, name))
    return server


def main() -> int:
    """Run the server on standard input and output."""
    try:
        server = build_server()
    except ImportError:
        import sys

        print('The MCP server needs the mcp library: pip install "scicomm[mcp]"', file=sys.stderr)
        return 1
    server.run()
    return 0
