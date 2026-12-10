import pytest
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams

from app.domain import StoredChunk
from app.errors import IncompatibleCollectionError
from app.services.vector_store import QdrantVectorStore

COLLECTION = "test_documents"


@pytest.fixture
def store(qdrant_client: QdrantClient) -> QdrantVectorStore:
    return QdrantVectorStore("", COLLECTION, client=qdrant_client)


def _chunk(chunk_id: str, document_id: str, text: str, page: int = 1) -> StoredChunk:
    return StoredChunk(
        chunk_id=chunk_id,
        document_id=document_id,
        filename=f"{document_id}.pdf",
        text=text,
        index=0,
        page=page,
        headings=("Heading",),
    )


def test_creates_collection_with_cosine_and_dimension(store, qdrant_client):
    store.ensure_collection(4)

    info = qdrant_client.get_collection(COLLECTION)
    vectors = info.config.params.vectors
    assert vectors.size == 4
    assert vectors.distance == Distance.COSINE


def test_upsert_and_search_returns_metadata_and_score(store, qdrant_client):
    store.ensure_collection(3)
    store.upsert(
        [_chunk("11111111-1111-1111-1111-111111111111", "doc-a", "alpha")],
        [[1.0, 0.0, 0.0]],
    )

    results = store.search([1.0, 0.0, 0.0], top_k=5)

    assert len(results) == 1
    assert results[0].text == "alpha"
    assert results[0].filename == "doc-a.pdf"
    assert results[0].page == 1
    assert results[0].headings == ("Heading",)
    assert results[0].score == pytest.approx(1.0)


def test_search_is_filtered_by_document(store, qdrant_client):
    store.ensure_collection(3)
    store.upsert(
        [
            _chunk("11111111-1111-1111-1111-111111111111", "doc-a", "alpha"),
            _chunk("22222222-2222-2222-2222-222222222222", "doc-b", "beta"),
        ],
        [[1.0, 0.0, 0.0], [1.0, 0.0, 0.0]],
    )

    results = store.search([1.0, 0.0, 0.0], top_k=5, document_id="doc-b")

    assert [result.text for result in results] == ["beta"]
    assert results[0].document_id == "doc-b"


def test_reupsert_does_not_duplicate_points(store, qdrant_client):
    store.ensure_collection(3)
    chunk = _chunk("11111111-1111-1111-1111-111111111111", "doc-a", "alpha")
    store.upsert([chunk], [[1.0, 0.0, 0.0]])
    store.upsert([chunk], [[0.0, 1.0, 0.0]])

    assert qdrant_client.count(COLLECTION).count == 1


def test_delete_document_removes_only_its_chunks(store, qdrant_client):
    store.ensure_collection(3)
    store.upsert(
        [
            _chunk("11111111-1111-1111-1111-111111111111", "doc-a", "alpha"),
            _chunk("22222222-2222-2222-2222-222222222222", "doc-b", "beta"),
        ],
        [[1.0, 0.0, 0.0], [1.0, 0.0, 0.0]],
    )

    store.delete_document("doc-a")

    results = store.search([1.0, 0.0, 0.0], top_k=5)
    assert [result.document_id for result in results] == ["doc-b"]


def test_search_and_delete_without_collection_are_noops(store):
    assert store.search([1.0, 0.0, 0.0], top_k=5) == []
    store.delete_document("missing")


def test_incompatible_dimension_is_not_recreated(store, qdrant_client):
    qdrant_client.create_collection(
        COLLECTION, vectors_config=VectorParams(size=8, distance=Distance.COSINE)
    )

    with pytest.raises(IncompatibleCollectionError, match="size=8"):
        store.ensure_collection(4)

    assert qdrant_client.get_collection(COLLECTION).config.params.vectors.size == 8


def test_incompatible_distance_is_not_recreated(store, qdrant_client):
    qdrant_client.create_collection(
        COLLECTION, vectors_config=VectorParams(size=4, distance=Distance.DOT)
    )

    with pytest.raises(IncompatibleCollectionError, match="distance"):
        store.ensure_collection(4)
