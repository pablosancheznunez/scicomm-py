# ruff: noqa: E501
"""The images of science news: which pictures illustrate science, and where they come from.

:func:`article_images` reads the images of each article's page: the lead
image (``og:image``, schema.org), the figures with their alt text, captions
and credits, and whether they come from stock agencies (Getty, iStock,
Shutterstock...) or from the researchers. :func:`code_news_images` codes them
with CLIP, without training, by :func:`scicomm.codebooks.news_images`
(scientists at work, laboratory, patients, nature, data, microscopy, space,
stock symbols...): validate it with people, as any zero-shot coding.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from html import unescape
from typing import Any
from urllib.parse import urljoin

import pandas as pd

from ._core import http

__all__ = ["STOCK", "article_images", "code_news_images", "images_from_html"]

STOCK = re.compile(
    r"getty|istock|shutterstock|adobe ?stock|stock\.adobe|depositphotos|dreamstime|123rf|alamy|pixabay|unsplash|"
    r"pexels|freepik|envato|bigstock|europa press|reuters|associated press|\bap\b|agencias?|(?<![a-z])(?:efe|afp|canva)(?![a-z])",
    re.I,
)
_RESEARCH = re.compile(
    r"universi|csic|instituto|institut|hospital|nasa|esa\b|eso\b|cern|autor|author|investigador|researcher|"
    r"laborator|museo|museum|courtesy|cortes[ií]a|cedida|fuente: (?!getty)|source:|nature|science\b|cell\b|"
    r"the lancet|plos|elife|ncbi|wikimedia|creative commons|cc by",
    re.I,
)
_META = re.compile(
    r'<meta[^>]+(?:property|name)=["\'](?:og:image|twitter:image)(?::src)?["\'][^>]*content=["\']([^"\']+)["\']'
    r'|<meta[^>]+content=["\']([^"\']+)["\'][^>]*(?:property|name)=["\'](?:og:image|twitter:image)["\']',
    re.I,
)
_FIGURE = re.compile(r"<figure\b.*?</figure>", re.I | re.S)
_IMG = re.compile(r"<img\b[^>]*>", re.I)
_ATTR = re.compile(r'([\w:-]+)\s*=\s*("([^"]*)"|\'([^\']*)\')')
_CAPTION = re.compile(r"<figcaption\b[^>]*>(.*?)</figcaption>", re.I | re.S)
_CREDIT = re.compile(
    r"(?:foto|fotograf[ií]a|imagen|image|photo|credit|cr[eé]dito|ilustraci[oó]n|illustration|gr[aá]fico|fuente|source)\s*[:/]\s*"
    r"([^.|<]{2,80})|©\s*([^.|<]{2,80})",
    re.I,
)
_TAG = re.compile(r"<[^>]+>")
_LD = re.compile(r"<script[^>]+application/ld\+json[^>]*>(.*?)</script>", re.I | re.S)


def _attrs(tag: str) -> dict[str, str]:
    return {
        m.group(1).lower(): unescape(m.group(3) if m.group(3) is not None else m.group(4))
        for m in _ATTR.finditer(tag)
    }


def _text(html: str) -> str:
    return re.sub(r"\s+", " ", unescape(_TAG.sub(" ", html))).strip()


def _ld_images(html: str) -> list[str]:
    out: list[str] = []
    for block in _LD.findall(html):
        try:
            data = json.loads(block.strip())
        except ValueError:
            continue
        items = (
            data if isinstance(data, list) else data.get("@graph", [data]) if isinstance(data, dict) else []
        )
        for it in items:
            img = it.get("image") if isinstance(it, dict) else None
            for v in img if isinstance(img, list) else [img]:
                url = v.get("url") if isinstance(v, dict) else v
                if isinstance(url, str):
                    out.append(url)
    return out


def images_from_html(html: str, base_url: str | None = None) -> list[dict[str, Any]]:
    """Images of a page: lead image and figures, with ``alt``, ``caption``, ``credit`` and ``source_kind``."""
    seen: dict[str, dict[str, Any]] = {}

    def add(url: str | None, role: str, alt: str | None = None, caption: str | None = None) -> None:
        if not url or url.startswith("data:"):
            return
        full = urljoin(base_url or "", url.strip())
        if re.search(r"\.svg(?:\?|$)|logo|icon|avatar|sprite|pixel|1x1|blank\.gif", full, re.I):
            return
        if full in seen:
            row = seen[full]
            row["alt"] = row["alt"] or alt
            row["caption"] = row["caption"] or caption
            return
        seen[full] = {"image_url": full, "role": role, "alt": alt or None, "caption": caption or None}

    for m in _META.finditer(html):
        add(m.group(1) or m.group(2), "lead")
    for url in _ld_images(html):
        add(url, "lead")
    for fig in _FIGURE.findall(html):
        img = _IMG.search(fig)
        if not img:
            continue
        a = _attrs(img.group(0))
        cap = _CAPTION.search(fig)
        add(
            a.get("data-src") or a.get("src") or (a.get("srcset") or "").split(" ")[0] or None,
            "figure",
            a.get("alt"),
            _text(cap.group(1)) if cap else None,
        )
    rows = list(seen.values())
    for r in rows:
        words = " ".join(str(r.get(k) or "") for k in ("caption", "alt"))
        cr = _CREDIT.search(str(r.get("caption") or "")) or _CREDIT.search(str(r.get("alt") or ""))
        credit = (cr.group(1) or cr.group(2)).strip() if cr else None
        r["credit"] = credit
        probe = f"{credit or ''} {words} {r['image_url']}"
        r["source_kind"] = (
            "stock_or_agency" if STOCK.search(probe) else "research" if _RESEARCH.search(probe) else "unknown"
        )
    return rows


def article_images(
    articles: pd.DataFrame,
    *,
    fetch: Callable[[str], str | None] | None = None,
) -> pd.DataFrame:
    """Images of each article's page (``unit_id``, ``url``), one row per image.

    Columns: ``unit_id``, ``image_url``, ``role`` (``lead`` or ``figure``),
    ``alt``, ``caption``, ``credit``, ``source_kind`` (``stock_or_agency``,
    ``research`` or ``unknown``) and ``position``. ``fetch`` (``url ->
    html``) replaces the network.
    """

    def get(url: str) -> str | None:
        res = http.get(url, delay=1.0, cache=True, headers={"Accept": "text/html"})
        return http.decode(res) if res.ok else None

    reader = fetch or get
    rows = []
    for r in articles.to_dict("records"):
        url = r.get("url")
        if not isinstance(url, str):
            continue
        html = reader(url)
        if not html:
            continue
        for i, img in enumerate(images_from_html(html, url), start=1):
            rows.append({"unit_id": r.get("unit_id"), **img, "position": i})
    return pd.DataFrame(
        rows, columns=["unit_id", "image_url", "role", "alt", "caption", "credit", "source_kind", "position"]
    )


def code_news_images(
    images: pd.DataFrame, *, lead_only: bool = True, **kwargs: Any
) -> pd.DataFrame:  # pragma: no cover - needs CLIP
    """Code the images with CLIP by :func:`scicomm.codebooks.news_images` (``pip install "scicomm[embeddings]"``).

    Each image is a unit (its URL); give ``embeddings`` from
    :func:`scicomm.embed` to reuse them. Returns the long table of codes.
    """
    from . import codebooks
    from ._core.coding import code_clip

    d = images[images["role"] == "lead"] if lead_only else images
    units = d.drop_duplicates("image_url").assign(
        unit_id=lambda t: t["image_url"], image=lambda t: t["image_url"]
    )
    return code_clip(units, codebooks.news_images(), **kwargs)
