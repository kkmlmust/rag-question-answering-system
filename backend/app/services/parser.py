"""Document parsing through Docling."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..errors import IngestionError

SUPPORTED_EXTENSIONS = frozenset(
    {
        ".pdf",
        ".docx",
        ".doc",
        ".pptx",
        ".ppt",
        ".xlsx",
        ".xls",
        ".odt",
        ".ods",
        ".odp",
        ".html",
        ".htm",
        ".mhtml",
        ".md",
        ".markdown",
        ".adoc",
        ".asciidoc",
        ".csv",
        ".epub",
        ".rtf",
    }
)


@dataclass(frozen=True)
class ParsedDocument:
    document: Any
    filename: str


class DoclingParser:
    """Converts a file to a DoclingDocument, creating the converter lazily.

    Docling downloads layout/OCR models on first use for some formats (notably
    PDF). That download happens at runtime, never during Docker builds.
    """

    def __init__(self, converter: Any | None = None) -> None:
        self._converter = converter

    def _get_converter(self) -> Any:
        if self._converter is None:
            from docling.document_converter import DocumentConverter

            self._converter = DocumentConverter()
        return self._converter

    def parse(self, path: Path) -> ParsedDocument:
        try:
            result = self._get_converter().convert(str(path))
        except Exception as exc:
            raise IngestionError(f"Docling could not parse {path.name}: {exc}") from exc
        document = getattr(result, "document", None)
        if document is None:
            raise IngestionError(f"Docling returned no document for {path.name}")
        return ParsedDocument(document=document, filename=path.name)
