"""Batch embedding through Ollama with dimension validation."""

from __future__ import annotations

from .ollama import OllamaClient


class EmbeddingError(ValueError):
    """Raised when the embedding model returns an unusable response."""


class OllamaEmbedder:
    def __init__(
        self,
        client: OllamaClient,
        model: str,
        batch_size: int = 16,
        expected_dimension: int | None = None,
    ) -> None:
        self._client = client
        self._model = model
        self._batch_size = batch_size
        self._expected_dimension = expected_dimension

    @property
    def model(self) -> str:
        return self._model

    def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        vectors: list[list[float]] = []
        for start in range(0, len(texts), self._batch_size):
            batch = texts[start : start + self._batch_size]
            vectors.extend(self._client.embed(self._model, batch))
        self._validate(vectors, expected_count=len(texts))
        return vectors

    def embed_query(self, query: str) -> list[float]:
        return self.embed([query])[0]

    def _validate(self, vectors: list[list[float]], expected_count: int) -> None:
        if len(vectors) != expected_count:
            raise EmbeddingError(
                f"Embedding model returned {len(vectors)} vectors for "
                f"{expected_count} inputs"
            )
        dimensions = set()
        for vector in vectors:
            if not isinstance(vector, list) or not vector:
                raise EmbeddingError("Embedding model returned an empty vector")
            dimensions.add(len(vector))
        if len(dimensions) != 1:
            raise EmbeddingError(
                f"Embedding model returned inconsistent dimensions: "
                f"{sorted(dimensions)}"
            )
        dimension = dimensions.pop()
        if (
            self._expected_dimension is not None
            and dimension != self._expected_dimension
        ):
            raise EmbeddingError(
                f"Embedding dimension {dimension} does not match "
                f"EMBEDDING_DIMENSION={self._expected_dimension}"
            )
