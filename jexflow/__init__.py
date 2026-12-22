from __future__ import annotations

import sys

if sys.version_info < (3, 8):
    raise RuntimeError(
        "script.module.jexflow requires Python 3.8 or newer; "
        f"Python {sys.version_info.major}.{sys.version_info.minor} is not supported."
    )

from jexflow.errors import JexflowError, ScraperEngineError  # noqa: E402
from jexflow.scraper import Scraper  # noqa: E402

__all__ = ["JexflowError", "Scraper", "ScraperEngineError"]
