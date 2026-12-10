"""Query embedding and vector retrieval."""

from __future__ import annotations

from ..domain import RetrievedChunk
from .embeddings import OllamaEmbedder
from .vector_store import QdrantVectorStore


class Retriever:
    def __init__(
        self,
        embedder: OllamaEmbedder,
        vector_store: QdrantVectorStore,
        default_top_k: int = 5,
    ) -> None:
        self._embedder = embedder
        self._vector_store = vector_store
        self._default_top_k = default_top_k

    def retrieve(
        self,
        query: str,
        top_k: int | None = None,
        document_id: str | None = None,
    ) -> list[RetrievedChunk]:
        if not query.strip():
            return []
        limit = top_k or self._default_top_k
        query_vector = self._embedder.embed_query(query)
        return self._vector_store.search(
            query_vector=query_vector,
            top_k=limit,
            document_id=document_id,
        )
