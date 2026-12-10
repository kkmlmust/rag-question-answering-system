"""End-to-end document ingestion."""

from __future__ import annotations

import hashlib
import uuid
from dataclasses import replace
from pathlib import Path

from ..domain import DocumentRecord, StoredChunk
from ..errors import (
    DocumentNotFoundError,
    IngestionError,
    ServiceUnavailableError,
    UnsupportedDocumentTypeError,
)
from ..registry import DocumentRegistry
from .chunking import DocumentChunker
from .embeddings import OllamaEmbedder
from .parser import SUPPORTED_EXTENSIONS, DoclingParser
from .vector_store import QdrantVectorStore


class IngestionService:
    def __init__(
        self,
        registry: DocumentRegistry,
        parser: DoclingParser,
        chunker: DocumentChunker,
        embedder: OllamaEmbedder,
        vector_store: QdrantVectorStore,
        documents_dir: Path,
    ) -> None:
        self._registry = registry
        self._parser = parser
        self._chunker = chunker
        self._embedder = embedder
        self._vector_store = vector_store
        self._documents_dir = documents_dir
        self._documents_dir.mkdir(parents=True, exist_ok=True)

    def ingest(self, filename: str, content: bytes) -> DocumentRecord:
        safe_name = Path(filename).name
        suffix = Path(safe_name).suffix.lower()
        if not safe_name or suffix not in SUPPORTED_EXTENSIONS:
            raise UnsupportedDocumentTypeError(
                f"Unsupported document type {suffix or '(none)'}. "
                f"Supported: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
            )
        if not content:
            raise IngestionError(f"{safe_name} is empty")

        document_id = str(
            uuid.uuid5(
                uuid.NAMESPACE_URL,
                f"rag-doc:{hashlib.sha256(content).hexdigest()}",
            )
        )
        path = self._documents_dir / f"{document_id}{suffix}"
        record = DocumentRecord(
            document_id=document_id,
            filename=safe_name,
            status="processing",
            size_bytes=len(content),
        )
        self._registry.save(record)

        try:
            path.write_bytes(content)
            parsed = self._parser.parse(path)
            text_chunks = self._chunker.chunk(parsed.document)
            if not text_chunks:
                raise IngestionError(f"No text could be extracted from {safe_name}")

            vectors = self._embedder.embed([chunk.text for chunk in text_chunks])
            self._vector_store.ensure_collection(len(vectors[0]))
            chunks = [
                StoredChunk(
                    chunk_id=str(
                        uuid.uuid5(
                            uuid.NAMESPACE_URL,
                            f"rag-chunk:{document_id}:{chunk.index}",
                        )
                    ),
                    document_id=document_id,
                    filename=safe_name,
                    text=chunk.text,
                    index=chunk.index,
                    page=chunk.page,
                    headings=chunk.headings,
                )
                for chunk in text_chunks
            ]
            # Re-ingestion must not leave stale or duplicate points behind.
            self._vector_store.delete_document(document_id)
            self._vector_store.upsert(chunks, vectors)
        except ServiceUnavailableError:
            self._mark_failed(record)
            raise
        except IngestionError as exc:
            self._mark_failed(record, str(exc))
            raise
        except Exception as exc:
            self._mark_failed(record, str(exc))
            raise IngestionError(f"Failed to ingest {safe_name}: {exc}") from exc

        ready = replace(
            record,
            status="ready",
            chunk_count=len(text_chunks),
            page_count=len(
                {chunk.page for chunk in text_chunks if chunk.page is not None}
            ),
            error=None,
        )
        self._registry.save(ready)
        self._remove_other_files(document_id, keep=path)
        return ready

    def delete(self, document_id: str) -> None:
        record = self._registry.get(document_id)
        if record is None:
            raise DocumentNotFoundError(f"Document {document_id} was not found")
        self._vector_store.delete_document(document_id)
        for path in self._documents_dir.glob(f"{document_id}.*"):
            path.unlink(missing_ok=True)
        self._registry.delete(document_id)

    def _mark_failed(
        self, record: DocumentRecord, error: str = "Ingestion failed"
    ) -> None:
        self._registry.save(
            replace(record, status="failed", error=error[:500])
        )

    def _remove_other_files(self, document_id: str, keep: Path) -> None:
        for path in self._documents_dir.glob(f"{document_id}.*"):
            if path != keep:
                path.unlink(missing_ok=True)
