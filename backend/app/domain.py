"""Internal domain models shared by services."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime


@dataclass(frozen=True)
class TextChunk:
    """A chunk produced by the document chunker, before IDs are assigned."""

    index: int
    text: str
    page: int | None = None
    headings: tuple[str, ...] = ()


@dataclass(frozen=True)
class StoredChunk:
    """A chunk ready to be embedded and stored."""

    chunk_id: str
    document_id: str
    filename: str
    text: str
    index: int
    page: int | None = None
    headings: tuple[str, ...] = ()


@dataclass(frozen=True)
class RetrievedChunk:
    """A search result returned by the vector store."""

    chunk_id: str
    document_id: str
    filename: str
    text: str
    score: float
    page: int | None = None
    headings: tuple[str, ...] = ()


def utc_now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


@dataclass(frozen=True)
class DocumentRecord:
    document_id: str
    filename: str
    status: str = "processing"
    chunk_count: int = 0
    page_count: int = 0
    size_bytes: int = 0
    uploaded_at: str = field(default_factory=utc_now_iso)
    error: str | None = None

    def as_dict(self) -> dict:
        return {
            "document_id": self.document_id,
            "filename": self.filename,
            "status": self.status,
            "chunk_count": self.chunk_count,
            "page_count": self.page_count,
            "size_bytes": self.size_bytes,
            "uploaded_at": self.uploaded_at,
            "error": self.error,
        }

    @classmethod
    def from_dict(cls, value: dict) -> DocumentRecord:
        return cls(
            document_id=value["document_id"],
            filename=value["filename"],
            status=value.get("status", "ready"),
            chunk_count=int(value.get("chunk_count", 0)),
            page_count=int(value.get("page_count", 0)),
            size_bytes=int(value.get("size_bytes", 0)),
            uploaded_at=value.get("uploaded_at", utc_now_iso()),
            error=value.get("error"),
        )
