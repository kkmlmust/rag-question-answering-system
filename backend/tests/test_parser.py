from pathlib import Path

import pytest

from app.errors import IngestionError
from app.services.parser import DoclingParser


class StubResult:
    def __init__(self, document):
        self.document = document


class StubConverter:
    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error
        self.paths = []

    def convert(self, path):
        self.paths.append(path)
        if self.error:
            raise self.error
        return self.result


def test_parse_returns_docling_document(tmp_path: Path):
    converter = StubConverter(result=StubResult(document="parsed-doc"))
    parser = DoclingParser(converter=converter)
    path = tmp_path / "sample.pdf"
    path.write_bytes(b"%PDF")

    parsed = parser.parse(path)

    assert parsed.document == "parsed-doc"
    assert parsed.filename == "sample.pdf"
    assert converter.paths == [str(path)]


def test_parse_wraps_converter_error(tmp_path: Path):
    converter = StubConverter(error=RuntimeError("broken file"))
    parser = DoclingParser(converter=converter)
    path = tmp_path / "sample.pdf"
    path.write_bytes(b"not a pdf")

    with pytest.raises(IngestionError, match="broken file"):
        parser.parse(path)


def test_parse_rejects_missing_document(tmp_path: Path):
    converter = StubConverter(result=StubResult(document=None))
    parser = DoclingParser(converter=converter)
    path = tmp_path / "sample.pdf"
    path.write_bytes(b"data")

    with pytest.raises(IngestionError, match="no document"):
        parser.parse(path)
