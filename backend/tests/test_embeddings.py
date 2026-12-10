import httpx
import pytest

from app.errors import ServiceUnavailableError
from app.services.embeddings import EmbeddingError, OllamaEmbedder
from app.services.ollama import OllamaClient


class RecordingOllama:
    def __init__(self, vectors=None):
        self.calls = []
        self.vectors = vectors

    def embed(self, model, texts):
        self.calls.append(list(texts))
        if self.vectors is not None:
            return self.vectors
        return [[float(len(text)), 1.0, 2.0] for text in texts]


def test_embeddings_are_batched_and_validated():
    ollama = RecordingOllama()
    embedder = OllamaEmbedder(ollama, "model", batch_size=2)

    vectors = embedder.embed(["a", "bb", "ccc", "dddd", "eeeee"])

    assert ollama.calls == [["a", "bb"], ["ccc", "dddd"], ["eeeee"]]
    assert len(vectors) == 5
    assert all(len(vector) == 3 for vector in vectors)


def test_embed_query_uses_same_model():
    ollama = RecordingOllama()
    embedder = OllamaEmbedder(ollama, "nomic-embed-text")

    vector = embedder.embed_query("hello")

    assert vector == [5.0, 1.0, 2.0]
    assert ollama.calls == [["hello"]]


def test_empty_input_skips_ollama():
    ollama = RecordingOllama()
    embedder = OllamaEmbedder(ollama, "model")

    assert embedder.embed([]) == []
    assert ollama.calls == []


def test_embedding_count_mismatch_is_rejected():
    ollama = RecordingOllama(vectors=[[1.0, 2.0]])
    embedder = OllamaEmbedder(ollama, "model")

    with pytest.raises(EmbeddingError, match="returned 1 vectors for 2 inputs"):
        embedder.embed(["a", "b"])


def test_inconsistent_dimensions_are_rejected():
    ollama = RecordingOllama(vectors=[[1.0], [1.0, 2.0]])
    embedder = OllamaEmbedder(ollama, "model")

    with pytest.raises(EmbeddingError, match="inconsistent dimensions"):
        embedder.embed(["a", "b"])


def test_empty_vector_is_rejected():
    ollama = RecordingOllama(vectors=[[]])
    embedder = OllamaEmbedder(ollama, "model")

    with pytest.raises(EmbeddingError, match="empty vector"):
        embedder.embed(["a"])


def test_expected_dimension_is_enforced():
    ollama = RecordingOllama()
    embedder = OllamaEmbedder(ollama, "model", expected_dimension=4)

    with pytest.raises(EmbeddingError, match="EMBEDDING_DIMENSION=4"):
        embedder.embed(["a"])


def test_ollama_connection_failure_is_service_unavailable():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    http_client = httpx.Client(transport=httpx.MockTransport(handler))
    client = OllamaClient("http://ollama:11434", client=http_client)

    with pytest.raises(ServiceUnavailableError, match="Ollama request"):
        client.embed("model", ["hello"])
