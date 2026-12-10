"""Shared test fixtures and fakes for external dependencies."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from qdrant_client import QdrantClient

from app.config import Settings
from app.container import Services
from app.domain import TextChunk
from app.main import create_app
from app.registry import DocumentRegistry
from app.services.embeddings import OllamaEmbedder
from app.services.generation import Generator
from app.services.ingestion import IngestionService
from app.services.ollama import OllamaUnavailableError
from app.services.parser import ParsedDocument
from app.services.retriever import Retriever
from app.services.vector_store import QdrantVectorStore


def _vector(text: str) -> list[float]:
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    return [byte / 255 for byte in digest[:4]]


class FakeOllama:
    def __init__(self) -> None:
        self.embed_calls: list[list[str]] = []
        self.chat_calls: list[tuple[str, list[dict[str, str]]]] = []
        self.chat_answer = "Answer from the documents [1]."
        self.unavailable = False
        self.available = True

    def embed(self, model: str, texts: list[str]) -> list[list[float]]:
        if self.unavailable:
            raise OllamaUnavailableError("Ollama is down")
        self.embed_calls.append(list(texts))
        return [_vector(text) for text in texts]

    def chat(self, model: str, messages: list[dict[str, str]]) -> str:
        if self.unavailable:
            raise OllamaUnavailableError("Ollama is down")
        self.chat_calls.append((model, messages))
        return self.chat_answer

    def is_available(self) -> bool:
        return self.available


class FakeParser:
    def __init__(self, error: Exception | None = None) -> None:
        self.error = error
        self.paths: list[Path] = []

    def parse(self, path: Path) -> ParsedDocument:
        if self.error:
            raise self.error
        self.paths.append(path)
        return ParsedDocument(document=path.stem, filename=path.name)


class FakeChunker:
    def __init__(self, error: Exception | None = None) -> None:
        self.error = error
        self.documents: list[object] = []

    def chunk(self, document: object) -> list[TextChunk]:
        if self.error:
            raise self.error
        self.documents.append(document)
        return [
            TextChunk(
                index=0,
                text=f"First chunk about {document}.",
                page=1,
                headings=("Introduction",),
            ),
            TextChunk(
                index=1,
                text=f"Second chunk about {document} with more detail.",
                page=2,
                headings=("Details",),
            ),
        ]


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(
        data_dir=tmp_path,
        qdrant_collection="test_documents",
        top_k=2,
        max_top_k=10,
        embedding_dimension=4,
        chunk_max_tokens=64,
    )


@pytest.fixture
def qdrant_client() -> QdrantClient:
    return QdrantClient(location=":memory:")


@pytest.fixture
def services(
    settings: Settings, qdrant_client: QdrantClient
) -> Services:
    registry = DocumentRegistry(settings.index_path)
    ollama = FakeOllama()
    embedder = OllamaEmbedder(
        client=ollama,
        model="fake-embed",
        batch_size=2,
        expected_dimension=4,
    )
    store = QdrantVectorStore(
        url="",
        collection_name=settings.qdrant_collection,
        client=qdrant_client,
    )
    retriever = Retriever(embedder, store, default_top_k=settings.top_k)
    generator = Generator(ollama, "fake-chat")
    ingestion = IngestionService(
        registry=registry,
        parser=FakeParser(),
        chunker=FakeChunker(),
        embedder=embedder,
        vector_store=store,
        documents_dir=settings.documents_dir,
    )
    return Services(
        settings=settings,
        registry=registry,
        ollama=ollama,
        embedder=embedder,
        vector_store=store,
        retriever=retriever,
        generator=generator,
        ingestion=ingestion,
    )


@pytest.fixture
def app(settings: Settings, services: Services):
    return create_app(settings, services)


@pytest.fixture
def client(app) -> TestClient:
    return TestClient(app)
