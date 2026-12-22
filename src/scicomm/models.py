"""The language models suggested when the user names none.

Providers retire models every year or two. Their names are therefore a
reference table (``models.csv``) that :func:`scicomm.update_catalogs` keeps up
to date without a new release. ``configure(model=...)`` and the environment
variable ``SCICOMM_MODEL`` always win over it.
"""

from __future__ import annotations

from ._core import coding
from .catalogs import on_change, read_catalog

__all__ = ["suggested_models"]


def suggested_models() -> dict[str, str]:
    """Return the model suggested for each provider (``anthropic``, ``ollama``, ``openai``)."""
    table = read_catalog("models.csv")
    return dict(zip(table["provider"], table["model"], strict=True))


@on_change
def _use_suggested() -> None:
    coding.suggest_model(suggested_models().get("anthropic"))


_use_suggested()
