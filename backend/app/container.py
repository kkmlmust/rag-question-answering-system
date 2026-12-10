"""Service container wired once at application startup."""

from __future__ import annotations

from dataclasses import dataclass

from .config import Settings
from .registry import DocumentRegistry
from .services.chunking import DocumentChunker
from .services.embeddings import OllamaEmbedder
from .services.generation import Generator
from .services.ingestion import IngestionService
from .services.ollama import OllamaClient
from .services.parser import DoclingParser
from .services.retriever import Retriever
from .services.vector_store import QdrantVectorStore


@dataclass
class Services:
    settings: Settings
    registry: DocumentRegistry
    ollama: OllamaClient
    embedder: OllamaEmbedder
    vector_store: QdrantVectorStore
    retriever: Retriever
    generator: Generator
    ingestion: IngestionService


def build_services(settings: Settings) -> Services:
    settings.documents_dir.mkdir(parents=True, exist_ok=True)
    registry = DocumentRegistry(settings.index_path)
    ollama = OllamaClient(
        settings.ollama_base_url, timeout_seconds=settings.ollama_timeout_seconds
    )
    embedder = OllamaEmbedder(
        client=ollama,
        model=settings.ollama_embedding_model,
        batch_size=settings.embedding_batch_size,
        expected_dimension=settings.embedding_dimension,
    )
    vector_store = QdrantVectorStore(
        url=settings.qdrant_url,
        collection_name=settings.qdrant_collection,
        api_key=settings.qdrant_api_key,
    )
    retriever = Retriever(embedder, vector_store, default_top_k=settings.top_k)
    generator = Generator(ollama, settings.ollama_generation_model)
    ingestion = IngestionService(
        registry=registry,
        parser=DoclingParser(),
        chunker=DocumentChunker(max_tokens=settings.chunk_max_tokens),
        embedder=embedder,
        vector_store=vector_store,
        documents_dir=settings.documents_dir,
    )
    return Services(
        settings=settings,
        registry=registry,
        ollama=ollama,
        embedder=embedder,
        vector_store=vector_store,
        retriever=retriever,
        generator=generator,
        ingestion=ingestion,
    )
