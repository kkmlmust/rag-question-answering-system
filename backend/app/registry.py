"""JSON-backed document registry.

The registry stores document metadata and processing status. Chunk text lives in
Qdrant; uploaded files live next to this index on disk.
"""

from __future__ import annotations

import json
import os
import threading
from pathlib import Path

from .domain import DocumentRecord


class DocumentRegistry:
    def __init__(self, index_path: Path) -> None:
        self._index_path = index_path
        self._lock = threading.RLock()
        self._documents: dict[str, DocumentRecord] = {}
        self._index_path.parent.mkdir(parents=True, exist_ok=True)
        self._load()

    def _load(self) -> None:
        if not self._index_path.exists():
            return
        try:
            data = json.loads(self._index_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise RuntimeError(
                f"Cannot read document index {self._index_path}: {exc}"
            ) from exc
        for value in data.get("documents", []):
            record = DocumentRecord.from_dict(value)
            self._documents[record.document_id] = record

    def _flush(self) -> None:
        payload = {
            "documents": [record.as_dict() for record in self._documents.values()]
        }
        tmp_path = self._index_path.with_suffix(".tmp")
        tmp_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        os.replace(tmp_path, self._index_path)

    def list(self) -> list[DocumentRecord]:
        with self._lock:
            return sorted(
                self._documents.values(),
                key=lambda record: record.uploaded_at,
                reverse=True,
            )

    def get(self, document_id: str) -> DocumentRecord | None:
        with self._lock:
            return self._documents.get(document_id)

    def save(self, record: DocumentRecord) -> DocumentRecord:
        with self._lock:
            self._documents[record.document_id] = record
            self._flush()
            return record

    def delete(self, document_id: str) -> None:
        with self._lock:
            self._documents.pop(document_id, None)
            self._flush()
