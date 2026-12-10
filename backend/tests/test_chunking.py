from docling_core.types.doc import DoclingDocument
from docling_core.types.doc.base import BoundingBox
from docling_core.types.doc.common.reference import ProvenanceItem
from docling_core.types.doc.labels import DocItemLabel

from app.services.chunking import DocumentChunker, SimpleTokenCounter


def test_token_counter_counts_words():
    counter = SimpleTokenCounter(max_tokens=32)

    assert counter.count_tokens("one two three") == 3
    assert counter.get_max_tokens() == 32
    assert counter.get_tokenizer()("one two three four") == 4


def test_hybrid_chunker_preserves_text_headings_and_page():
    document = DoclingDocument(name="sample")
    document.add_heading(text="Introduction", level=1)
    document.add_text(
        label=DocItemLabel.TEXT,
        text="Alpha beta gamma delta epsilon zeta eta theta.",
        prov=ProvenanceItem(
            page_no=3,
            bbox=BoundingBox(l=0, t=0, r=100, b=20),
            charspan=(0, 20),
        ),
    )

    chunker = DocumentChunker(max_tokens=64)
    chunks = chunker.chunk(document)

    assert len(chunks) == 1
    assert "Alpha beta gamma" in chunks[0].text
    assert chunks[0].headings == ("Introduction",)
    assert chunks[0].page == 3


def test_chunker_handles_document_without_text():
    chunker = DocumentChunker(max_tokens=32)

    assert chunker.chunk(DoclingDocument(name="empty")) == []
