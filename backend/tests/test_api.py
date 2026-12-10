from fastapi.testclient import TestClient

from app.container import Services
from app.errors import IngestionError
from app.services.ingestion import IngestionService
from tests.conftest import FakeChunker


def _upload(client: TestClient, name: str = "notes.md", content: bytes = b"hello"):
    return client.post(
        "/api/documents/upload",
        files={"file": (name, content, "text/markdown")},
    )


def test_upload_list_and_get_document(client: TestClient):
    response = _upload(client)

    assert response.status_code == 201
    payload = response.json()
    assert payload["filename"] == "notes.md"
    assert payload["status"] == "ready"
    assert payload["chunk_count"] == 2
    assert payload["page_count"] == 2

    listing = client.get("/api/documents")
    assert listing.status_code == 200
    assert [item["document_id"] for item in listing.json()] == [payload["document_id"]]

    detail = client.get(f"/api/documents/{payload['document_id']}")
    assert detail.status_code == 200
    assert detail.json()["filename"] == "notes.md"


def test_upload_rejects_unsupported_extension(client: TestClient):
    response = _upload(client, "notes.txt")

    assert response.status_code == 415
    assert response.json()["code"] == "unsupported_document_type"


def test_upload_rejects_empty_document(client: TestClient):
    response = _upload(client, "notes.md", b"")

    assert response.status_code == 422
    assert response.json()["code"] == "ingestion_failed"


def test_failed_ingestion_is_recorded(client: TestClient, services: Services):
    services.ingestion = IngestionService(
        registry=services.registry,
        parser=services.ingestion._parser,
        chunker=FakeChunker(error=IngestionError("bad document")),
        embedder=services.embedder,
        vector_store=services.vector_store,
        documents_dir=services.settings.documents_dir,
    )

    response = _upload(client)

    assert response.status_code == 422
    assert response.json()["detail"] == "bad document"
    documents = client.get("/api/documents").json()
    assert documents[0]["status"] == "failed"
    assert documents[0]["error"] == "bad document"


def test_missing_document_returns_404(client: TestClient):
    response = client.get("/api/documents/does-not-exist")

    assert response.status_code == 404
    assert response.json()["code"] == "document_not_found"


def test_chat_returns_answer_and_sources(client: TestClient):
    _upload(client)

    response = client.post("/api/chat", json={"question": "What is this?"})

    assert response.status_code == 200
    payload = response.json()
    assert payload["answer"] == "Answer from the documents [1]."
    assert len(payload["sources"]) == 2
    source = payload["sources"][0]
    assert source["filename"] == "notes.md"
    assert source["page"] == 1
    assert source["text"]
    assert source["score"] is not None


def test_chat_filters_by_document(client: TestClient):
    first = _upload(client, "first.md", b"first").json()
    _upload(client, "second.md", b"second")

    response = client.post(
        "/api/chat",
        json={"question": "question", "document_id": first["document_id"]},
    )

    assert response.status_code == 200
    assert {source["document_id"] for source in response.json()["sources"]} == {
        first["document_id"]
    }


def test_chat_unknown_document_returns_404(client: TestClient):
    response = client.post(
        "/api/chat", json={"question": "question", "document_id": "missing"}
    )

    assert response.status_code == 404


def test_chat_validates_question_and_top_k(client: TestClient):
    assert client.post("/api/chat", json={"question": "   "}).status_code == 422
    assert client.post(
        "/api/chat", json={"question": "question", "top_k": 11}
    ).status_code == 422


def test_chat_without_documents_returns_insufficient_answer(client: TestClient):
    response = client.post("/api/chat", json={"question": "Anything?"})

    assert response.status_code == 200
    assert "could not find enough information" in response.json()["answer"]
    assert response.json()["sources"] == []


def test_chat_maps_ollama_failure_to_503(client: TestClient, services: Services):
    _upload(client)
    services.ollama.unavailable = True

    response = client.post("/api/chat", json={"question": "question"})

    assert response.status_code == 503
    assert response.json()["code"] == "ollama_unavailable"


def test_delete_document_removes_file_and_chunks(
    client: TestClient, services: Services
):
    document = _upload(client).json()
    document_id = document["document_id"]

    response = client.delete(f"/api/documents/{document_id}")

    assert response.status_code == 204
    assert client.get(f"/api/documents/{document_id}").status_code == 404
    assert client.get("/api/documents").json() == []
    assert not list(services.settings.documents_dir.glob(f"{document_id}.*"))
    chat = client.post(
        "/api/chat", json={"question": "question", "document_id": document_id}
    )
    assert chat.status_code == 404


def test_delete_missing_document_returns_404(client: TestClient):
    assert client.delete("/api/documents/missing").status_code == 404


def test_health_reports_dependencies(client: TestClient, services: Services):
    healthy = client.get("/api/health")
    assert healthy.status_code == 200
    assert healthy.json()["status"] == "ok"
    assert healthy.json()["embedding_model"] == "fake-embed"

    services.ollama.available = False
    degraded = client.get("/api/health")
    assert degraded.json()["status"] == "degraded"
    assert degraded.json()["ollama"] is False
