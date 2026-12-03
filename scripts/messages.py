"""Localization helpers: the UI language comes from `UI_LANG` (`en` or `ru`).

Every script and check keeps its own catalog `{"en": {...}, "ru": {...}}` and
binds it with `t = localize(MESSAGES)`; only the strings shared by more than
one module live in `SHARED`.
"""

from __future__ import annotations

import os
from functools import partial
from typing import Callable

# Strings used by more than one module; a module catalog takes precedence.
SHARED = {
    "en": {
        "cannot_parse": "cannot parse {path}: {exc}",
        "revision_mismatch": (
            "ZMK revision differs: config/west.yml pins {manifest}, "
            "but .github/workflows/build.yml uses {workflow}. Keep them in sync."
        ),
    },
    "ru": {
        "cannot_parse": "не удалось разобрать {path}: {exc}",
        "revision_mismatch": (
            "ревизия ZMK расходится: config/west.yml указывает {manifest}, "
            "а .github/workflows/build.yml использует {workflow}. Синхронизируйте их."
        ),
    },
}


def lang() -> str:
    """Return the active UI language (only `ru` and `en` are supported)."""
    return "ru" if os.environ.get("UI_LANG") == "ru" else "en"


def localize(catalog: dict) -> Callable[..., str]:
    """Bind `t(name, **kwargs)` to one module's catalog."""
    return partial(_text, catalog)


def _text(catalog: dict, name: str, /, **kwargs: object) -> str:
    text = catalog[lang()].get(name) or SHARED[lang()].get(name) or catalog["en"][name]
    return text.format(**kwargs) if kwargs else text
