from pathlib import Path

from app.domain import TextChunk
from app.errors import DocumentNotFoundError
from app.registry import DocumentRegistry
from app.services.embeddings import OllamaEmbedder
from app.services.ingestion import IngestionService
from app.services.parser import DoclingParser
from app.services.vector_store import QdrantVectorStore
from tests.conftest import FakeChunker, FakeOllama, FakeParser


def _service(
    tmp_path: Path,
    qdrant_client,
    parser=None,
    chunker=None,
    filename_for_parse: str = "doc.md",
) -> tuple[IngestionService, DocumentRegistry]:
    registry = DocumentRegistry(tmp_path / "index.json")
    parser = parser or FakeParser()
    chunker = chunker or FakeChunker()
    embedder = OllamaEmbedder(FakeOllama(), "fake", expected_dimension=4)
    store = QdrantVectorStore("", "test_ingest", client=qdrant_client)
    service = IngestionService(
        registry=registry,
        parser=DoclingParser() if parser == "real" else parser,
        chunker=chunker,
        embedder=embedder,
        vector_store=store,
        documents_dir=tmp_path / "documents",
    )
    return service, registry


def test_ingestion_stores_document_and_chunks(tmp_path: Path, qdrant_client):
    service, registry = _service(tmp_path, qdrant_client)

    record = service.ingest("doc.md", b"content")

    assert record.status == "ready"
    assert record.chunk_count == 2
    assert record.page_count == 2
    stored = registry.get(record.document_id)
    assert stored is not None
    assert (tmp_path / "documents" / f"{record.document_id}.md").exists()


def test_reingestion_is_idempotent(tmp_path: Path, qdrant_client):
    service, _ = _service(tmp_path, qdrant_client)

    first = service.ingest("doc.md", b"content")
    second = service.ingest("doc.md", b"content")

    assert first.document_id == second.document_id
    assert qdrant_client.count("test_ingest").count == 2


def test_ingestion_rejects_path_traversal_filename(tmp_path: Path, qdrant_client):
    service, registry = _service(tmp_path, qdrant_client)

    record = service.ingest("../../evil.md", b"content")

    assert record.filename == "evil.md"
    assert not (tmp_path.parent / "evil.md").exists()
    assert registry.get(record.document_id) is not None


def test_ingestion_marks_failure(tmp_path: Path, qdrant_client):
    service, registry = _service(
        tmp_path, qdrant_client, parser=FakeParser(error=RuntimeError("parse boom"))
    )

    try:
        service.ingest("doc.md", b"content")
    except Exception:
        pass
    else:
        raise AssertionError("ingestion should fail")

    records = registry.list()
    assert len(records) == 1
    assert records[0].status == "failed"
    assert "parse boom" in (records[0].error or "")


def test_delete_unknown_document_raises(tmp_path: Path, qdrant_client):
    service, _ = _service(tmp_path, qdrant_client)

    try:
        service.delete("missing")
    except DocumentNotFoundError:
        pass
    else:
        raise AssertionError("delete should raise DocumentNotFoundError")


def test_delete_removes_registry_and_files(tmp_path: Path, qdrant_client):
    service, registry = _service(tmp_path, qdrant_client)
    record = service.ingest("doc.md", b"content")

    service.delete(record.document_id)

    assert registry.get(record.document_id) is None
    assert not list((tmp_path / "documents").glob(f"{record.document_id}.*"))


def test_chunker_receives_supported_formats(tmp_path: Path, qdrant_client):
    chunker = FakeChunker()
    service, _ = _service(tmp_path, qdrant_client, chunker=chunker)

    record = service.ingest("doc.docx", b"content")

    assert chunker.documents == [record.document_id]


def test_chunker_output_is_mapped_to_stored_chunks(tmp_path: Path, qdrant_client):
    class PageChunker:
        def chunk(self, document):
            return [
                TextChunk(index=0, text="first", page=None),
                TextChunk(index=1, text="second", page=3),
            ]

    service, _ = _service(tmp_path, qdrant_client, chunker=PageChunker())

    record = service.ingest("doc.md", b"content")

    assert record.chunk_count == 2
    assert record.page_count == 1
