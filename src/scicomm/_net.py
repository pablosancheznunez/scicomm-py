"""Requests made by scicomm, identified as scicomm, through the polite access of scicomm._core.http."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any
from urllib.parse import urlencode

from ._core import http
from ._version import __version__


def user_agent() -> str:
    """Return the user agent of scicomm's requests, with the contact set by ``configure``."""
    who = http._settings.contact
    base = f"scicomm/{__version__} (https://github.com/pablosancheznunez/scicomm-py"
    return base + (f"; {who})" if who else ")")


def get_object(url: str, params: Mapping[str, Any] | None = None, **kwargs: Any) -> dict[str, Any]:
    """Do as :func:`get_json`, for answers that must be a JSON object."""
    data = get_json(url, params, **kwargs)
    if not isinstance(data, dict):
        raise http.SourceError(f"{http._redact(url)} did not return the answer expected.")
    return data


def get_json(
    url: str,
    params: Mapping[str, Any] | None = None,
    *,
    headers: Mapping[str, str] | None = None,
    delay: float = 1.0,
    cache: bool = False,
) -> Any:
    """GET ``url`` with ``params`` (missing values left out) and parse JSON."""
    if params:
        clean = {k: v for k, v in params.items() if v is not None}
        url = url + ("&" if "?" in url else "?") + urlencode(clean, doseq=True)
    h = {"User-Agent": user_agent(), **(headers or {})}
    return http.get_json(url, headers=h, delay=delay, cache=cache)
