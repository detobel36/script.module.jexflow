from __future__ import annotations

from typing import Any

import elementpath
import htmlement
from elementpath import ElementPathError, XPath1Parser

from jexflow.errors import ExtractionError, ParsingError
from jexflow.parser.base import BaseDocument, SelectorEngine


class HTMLDocument(BaseDocument):
    """Encapsulates an HTMLement ElementTree for unified XPath querying."""

    def __init__(self, content: str) -> None:
        """Init.

        Args:
            content: The HTML content string.
        """
        try:
            self.tree = htmlement.fromstring(content)
        except Exception as e:
            msg = f"Failed to parse HTML document: {e}"
            raise ParsingError(msg) from e

    @property
    def raw_content(self) -> Any:  # noqa: ANN401
        """Return the underlying ElementTree root element."""
        return self.tree


class XPathSelectorEngine(SelectorEngine):
    """XPath 1.0 selector engine using ElementPath."""

    def select(self, root: Any, selector: str) -> list[Any]:  # noqa: ANN401
        """Return matching DOM nodes or elements from root."""
        tree = root.tree if isinstance(root, HTMLDocument) else root
        try:
            return elementpath.select(tree, selector, parser=XPath1Parser)
        except ElementPathError as e:
            msg = f"Invalid XPath selector {selector!r}: {e}"
            raise ExtractionError(msg) from e
