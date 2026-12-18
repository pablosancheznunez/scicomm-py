"""Command line of scicomm: ``scicomm app`` opens the studio; ``scicomm mcp`` serves AI assistants."""

from __future__ import annotations

import argparse
import importlib.util
import subprocess
import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    """Run the command line."""
    parser = argparse.ArgumentParser(prog="scicomm", description="Science communication research.")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("app", help="open scicomm studio, the web interface, in the browser")
    sub.add_parser("mcp", help="serve scicomm to AI assistants over MCP (needs scicomm[mcp])")
    args = parser.parse_args(argv)
    if args.command == "mcp":
        from .mcp_server import main as serve

        return serve()
    if args.command == "app":
        if importlib.util.find_spec("streamlit") is None:
            print('The studio needs Streamlit: pip install "scicomm[app]"', file=sys.stderr)
            return 1
        from .studio.theme import STREAMLIT_FLAGS

        app = Path(__file__).with_name("app.py")
        return subprocess.call([sys.executable, "-m", "streamlit", "run", str(app), *STREAMLIT_FLAGS])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
