from app.domain import RetrievedChunk
from app.services.retriever import Retriever


class StubEmbedder:
    def __init__(self):
        self.queries = []

    def embed_query(self, query):
        self.queries.append(query)
        return [0.1, 0.2, 0.3]


class StubStore:
    def __init__(self, results=None):
        self.calls = []
        self.results = results or []

    def search(self, query_vector, top_k, document_id=None):
        self.calls.append((query_vector, top_k, document_id))
        return self.results


def _result(text: str) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id="chunk-1",
        document_id="doc-1",
        filename="doc.pdf",
        text=text,
        score=0.9,
    )


def test_retrieve_embeds_query_and_searches():
    embedder = StubEmbedder()
    store = StubStore([_result("found")])
    retriever = Retriever(embedder, store, default_top_k=3)

    results = retriever.retrieve("what is this?")

    assert results == [_result("found")]
    assert embedder.queries == ["what is this?"]
    assert store.calls == [([0.1, 0.2, 0.3], 3, None)]


def test_retrieve_honours_top_k_and_document_filter():
    embedder = StubEmbedder()
    store = StubStore()
    retriever = Retriever(embedder, store, default_top_k=3)

    retriever.retrieve("question", top_k=7, document_id="doc-9")

    assert store.calls == [([0.1, 0.2, 0.3], 7, "doc-9")]


def test_blank_query_skips_embedding():
    embedder = StubEmbedder()
    store = StubStore()
    retriever = Retriever(embedder, store)

    assert retriever.retrieve("   ") == []
    assert embedder.queries == []
    assert store.calls == []
