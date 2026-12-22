"""Visual identity of scicomm studio: a conversation, told in speech bubbles.

Aubergine and raspberry on lilac paper, Bricolage Grotesque for what is said
loud and Figtree for what is read. Each platform keeps one colour across every
chart and post, and claims worth checking are underlined with a wavy line, the
way an editor marks a sentence to verify. metascience and image-archive have
identities of their own.
"""

from __future__ import annotations

from typing import Any

__all__ = [
    "COLOURS",
    "CSS",
    "PALETTE",
    "PLATFORM_COLOURS",
    "STREAMLIT_FLAGS",
    "altair_theme",
    "platform_scale",
]

COLOURS = {
    "paper": "#F5F3FA",
    "mist": "#EBE6F5",
    "aubergine": "#24163A",
    "raspberry": "#B3195C",
    "muted": "#6B6280",
    "line": "#D9D2E6",
}

#: One colour per platform, the same in every chart and post.
PLATFORM_COLOURS = {
    "youtube": "#E0452F",
    "bluesky": "#1F78E8",
    "mastodon": "#7357D8",
    "tiktok": "#0E9F9A",
    "news": "#4A4458",
    "instagram": "#C13584",
    "facebook": "#3D5A98",
    "x": "#2B2B2B",
    "reddit": "#F2600C",
    "web": "#8A7FA0",
    "other": "#A39BB5",
}

#: Categorical colours for anything that is not a platform.
PALETTE = ["#B3195C", "#7357D8", "#0E9F9A", "#D99A1E", "#1F78E8", "#6B6280", "#5C9E31", "#E0452F"]

#: Options for ``streamlit run`` that set the base theme before any CSS loads.
STREAMLIT_FLAGS = [
    "--theme.base=light",
    f"--theme.primaryColor={COLOURS['raspberry']}",
    f"--theme.backgroundColor={COLOURS['paper']}",
    f"--theme.secondaryBackgroundColor={COLOURS['mist']}",
    f"--theme.textColor={COLOURS['aubergine']}",
    "--server.showEmailPrompt=false",
    "--browser.gatherUsageStats=false",
]

_FONTS = (
    "https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,800"
    "&family=Figtree:wght@400;600;700&display=swap"
)

CSS = f"""
<style>
@import url('{_FONTS}');

.stApp *:not([data-testid="stIconMaterial"]):not(code):not(pre *) {{
  font-family: "Figtree", "Segoe UI", system-ui, sans-serif;
}}
.stApp h1, .stApp h2, .stApp h3, .stApp h1 *, .stApp h2 *, .stApp h3 * {{
  font-family: "Bricolage Grotesque", "Arial Narrow", sans-serif !important;
  letter-spacing: -0.02em;
}}
.stApp h3 {{ font-weight: 800; font-size: 1.3rem; color: {COLOURS["aubergine"]}; }}

/* The one memorable thing: every page opens with what it says, in a bubble. */
.stApp h2 {{
  display: inline-block;
  position: relative;
  background: {COLOURS["raspberry"]};
  color: #FFFFFF !important;
  font-weight: 800;
  font-size: 2.1rem;
  padding: 0.35rem 1.1rem 0.45rem;
  border-radius: 26px 26px 26px 6px;
  margin: 0.4rem 0 1.4rem;
}}
.stApp h2::after {{
  content: "";
  position: absolute;
  left: 0;
  bottom: -14px;
  border-width: 14px 18px 0 0;
  border-style: solid;
  border-color: {COLOURS["raspberry"]} transparent transparent transparent;
}}
.stApp h2 [data-testid="stHeaderActionElements"] {{ display: none; }}

/* The sidebar is the room where the conversation happens. */
[data-testid="stSidebar"] {{ background: {COLOURS["aubergine"]}; }}
[data-testid="stSidebar"] h1, [data-testid="stSidebar"] h1 *,
[data-testid="stSidebar"] label, [data-testid="stSidebar"] p,
[data-testid="stSidebar"] [data-testid="stCaptionContainer"],
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] * {{ color: {COLOURS["paper"]} !important; }}
[data-testid="stSidebar"] a {{ color: #F7B6D2 !important; }}
[data-testid="stSidebar"] [data-baseweb="select"] * {{ color: {COLOURS["aubergine"]} !important; }}
[data-testid="stSidebar"] [data-testid="stExpander"] details {{ border-color: #4A3A63; }}
[data-testid="stSidebar"] summary, [data-testid="stSidebar"] summary:hover {{ background: #3A2A55; }}
[data-testid="stSidebar"] summary * {{ color: #FFFFFF !important; }}
[data-testid="stSidebar"] .stButton button {{ background: transparent; border: 1px solid #F7B6D2; }}
[data-testid="stSidebar"] .stButton button:hover {{ background: #3A2A55; }}
[data-testid="stSidebar"] h1 {{ font-weight: 800; font-size: 1.7rem; }}
[data-testid="stSidebar"] hr {{ border-color: #4A3A63; }}
[data-testid="stSidebar"] [data-testid="stAlert"] > div {{ background: #3A2A55; }}
[data-testid="stSidebar"] [data-testid="stAlert"] * {{ color: #FFFFFF !important; font-weight: 600; }}

.block-container {{ max-width: 1120px; }}
[data-testid="stMetricValue"], [data-testid="stMetricValue"] * {{
  font-family: "Bricolage Grotesque", sans-serif !important;
  font-weight: 800; color: {COLOURS["aubergine"]};
}}
[data-testid="stCaptionContainer"] {{ color: {COLOURS["muted"]}; }}
.stTabs [data-baseweb="tab"] {{ font-weight: 700; }}

/* Posts, as they were said. */
.sc-post {{
  position: relative;
  background: #FFFFFF;
  border: 2px solid var(--c);
  border-radius: 20px 20px 20px 4px;
  padding: 0.7rem 1rem 0.6rem;
  margin: 0 0 1.4rem;
  max-width: 46rem;
  line-height: 1.5;
}}
.sc-post::after {{
  content: "";
  position: absolute;
  left: -2px;
  bottom: -12px;
  border-width: 12px 14px 0 0;
  border-style: solid;
  border-color: var(--c) transparent transparent transparent;
}}
.sc-post .who {{ font-weight: 700; color: var(--c); }}
.sc-post .when, .sc-post .counts {{ color: {COLOURS["muted"]}; font-size: 0.85rem; }}
.sc-post .what {{ margin: 0.25rem 0 0.35rem; color: {COLOURS["aubergine"]}; overflow-wrap: anywhere; }}

/* A claim to check, marked as an editor would. */
.sc-check {{
  text-decoration: underline wavy {COLOURS["raspberry"]};
  text-decoration-thickness: 1.5px;
  text-underline-offset: 4px;
  line-height: 1.9;
}}
:focus-visible {{ outline: 3px solid {COLOURS["raspberry"]} !important; outline-offset: 2px; }}
</style>
"""


def platform_scale(platforms: list[str] | None = None) -> dict[str, list[str]]:
    """Altair scale arguments that give each platform its colour."""
    names = list(platforms) if platforms is not None else list(PLATFORM_COLOURS)
    return {
        "domain": names,
        "range": [PLATFORM_COLOURS.get(p, PLATFORM_COLOURS["other"]) for p in names],
    }


def altair_theme() -> dict[str, Any]:
    """Altair theme of the studio: plain axes, Figtree, colours of the conversation."""
    font = "Figtree, Segoe UI, sans-serif"
    return {
        "config": {
            "background": "#FFFFFF",
            "font": font,
            "padding": 10,
            "range": {"category": PALETTE},
            "mark": {"color": COLOURS["raspberry"]},
            "bar": {"color": COLOURS["raspberry"], "cornerRadiusEnd": 3},
            "axis": {
                "labelColor": COLOURS["aubergine"],
                "titleColor": COLOURS["muted"],
                "domain": False,
                "gridColor": COLOURS["line"],
                "gridDash": [2, 3],
                "ticks": False,
                "labelFontSize": 11,
                "titleFontWeight": "normal",
            },
            "legend": {"labelColor": COLOURS["aubergine"], "titleColor": COLOURS["muted"], "orient": "top"},
            "title": {
                "font": "Bricolage Grotesque, sans-serif",
                "color": COLOURS["aubergine"],
                "fontSize": 16,
                "fontWeight": 800,
                "anchor": "start",
            },
            "view": {"stroke": None},
        }
    }
