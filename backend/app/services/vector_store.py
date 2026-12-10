"""Qdrant vector store with document filtering and idempotent upserts."""

from __future__ import annotations

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchValue,
    PointStruct,
    VectorParams,
)

from ..domain import RetrievedChunk, StoredChunk
from ..errors import IncompatibleCollectionError, ServiceUnavailableError


class VectorStoreError(ServiceUnavailableError):
    code = "vector_store_unavailable"


class QdrantVectorStore:
    def __init__(
        self,
        url: str,
        collection_name: str,
        api_key: str | None = None,
        client: QdrantClient | None = None,
    ) -> None:
        self._collection = collection_name
        self._client = client or QdrantClient(
            url=url, api_key=api_key, timeout=30
        )

    @property
    def collection_name(self) -> str:
        return self._collection

    def _exists(self) -> bool:
        try:
            return self._client.collection_exists(self._collection)
        except Exception as exc:
            raise VectorStoreError(f"Cannot reach Qdrant: {exc}") from exc

    def ensure_collection(self, dimension: int) -> None:
        if dimension < 1:
            raise ValueError("Vectors must have a positive dimension")
        try:
            if not self._client.collection_exists(self._collection):
                self._client.create_collection(
                    collection_name=self._collection,
                    vectors_config=VectorParams(
                        size=dimension, distance=Distance.COSINE
                    ),
                )
                return
            collection = self._client.get_collection(self._collection)
            vectors = collection.config.params.vectors
        except IncompatibleCollectionError:
            raise
        except Exception as exc:
            raise VectorStoreError(f"Cannot inspect Qdrant collection: {exc}") from exc

        if not isinstance(vectors, VectorParams):
            raise IncompatibleCollectionError(
                f"Collection '{self._collection}' uses named vectors; "
                "this application requires a single unnamed vector"
            )
        if vectors.size != dimension or vectors.distance != Distance.COSINE:
            raise IncompatibleCollectionError(
                f"Collection '{self._collection}' has vector size={vectors.size}, "
                f"distance={vectors.distance}; expected size={dimension}, "
                f"distance={Distance.COSINE}. Delete or point QDRANT_COLLECTION "
                "at a compatible collection."
            )

    def upsert(self, chunks: list[StoredChunk], vectors: list[list[float]]) -> None:
        if len(chunks) != len(vectors):
            raise ValueError("Each chunk must have exactly one vector")
        if not chunks:
            return
        points = [
            PointStruct(
                id=chunk.chunk_id,
                vector=vector,
                payload={
                    "document_id": chunk.document_id,
                    "filename": chunk.filename,
                    "chunk_id": chunk.chunk_id,
                    "chunk_index": chunk.index,
                    "text": chunk.text,
                    "page": chunk.page,
                    "headings": list(chunk.headings),
                },
            )
            for chunk, vector in zip(chunks, vectors, strict=True)
        ]
        try:
            self._client.upsert(collection_name=self._collection, points=points)
        except Exception as exc:
            raise VectorStoreError(f"Qdrant upsert failed: {exc}") from exc

    def search(
        self,
        query_vector: list[float],
        top_k: int,
        document_id: str | None = None,
    ) -> list[RetrievedChunk]:
        if not self._exists():
            return []
        query_filter = None
        if document_id:
            query_filter = Filter(
                must=[
                    FieldCondition(
                        key="document_id", match=MatchValue(value=document_id)
                    )
                ]
            )
        try:
            points = self._client.query_points(
                collection_name=self._collection,
                query=query_vector,
                limit=top_k,
                query_filter=query_filter,
                with_payload=True,
            ).points
        except Exception as exc:
            raise VectorStoreError(f"Qdrant search failed: {exc}") from exc

        results: list[RetrievedChunk] = []
        for point in points:
            payload = point.payload or {}
            text = payload.get("text")
            if not text:
                continue
            results.append(
                RetrievedChunk(
                    chunk_id=str(payload.get("chunk_id", point.id)),
                    document_id=str(payload.get("document_id", "")),
                    filename=str(payload.get("filename", "")),
                    text=str(text),
                    score=float(point.score),
                    page=payload.get("page"),
                    headings=tuple(payload.get("headings") or ()),
                )
            )
        return results

    def delete_document(self, document_id: str) -> None:
        if not self._exists():
            return
        try:
            self._client.delete(
                collection_name=self._collection,
                points_selector=Filter(
                    must=[
                        FieldCondition(
                            key="document_id", match=MatchValue(value=document_id)
                        )
                    ]
                ),
            )
        except Exception as exc:
            raise VectorStoreError(f"Qdrant delete failed: {exc}") from exc

    def health(self) -> bool:
        try:
            self._client.get_collections()
            return True
        except Exception:
            return False
