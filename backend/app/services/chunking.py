"""Semantic chunking with Docling's HybridChunker.

A small whitespace tokenizer is used by default so ingestion does not need to
download a Hugging Face tokenizer. Token counts are therefore approximate.
"""

from __future__ import annotations

from typing import Any

from docling_core.transforms.chunker.tokenizer.base import BaseTokenizer

from ..domain import TextChunk


class SimpleTokenCounter(BaseTokenizer):
    max_tokens: int = 512

    def count_tokens(self, text: str) -> int:
        return len(text.split())

    def get_max_tokens(self) -> int:
        return self.max_tokens

    def get_tokenizer(self) -> Any:
        # semchunk accepts a callable token counter when a chunk overflows.
        return self.count_tokens


class DocumentChunker:
    def __init__(self, max_tokens: int = 512) -> None:
        from docling_core.transforms.chunker.hybrid_chunker import HybridChunker

        self._chunker = HybridChunker(
            tokenizer=SimpleTokenCounter(max_tokens=max_tokens),
            max_tokens=max_tokens,
            merge_peers=True,
        )

    def chunk(self, document: Any) -> list[TextChunk]:
        chunks: list[TextChunk] = []
        for index, chunk in enumerate(self._chunker.chunk(dl_doc=document)):
            text = self._chunker.contextualize(chunk=chunk).strip()
            if not text:
                continue
            chunks.append(
                TextChunk(
                    index=index,
                    text=text,
                    page=_first_page(chunk),
                    headings=tuple(chunk.meta.headings or ()),
                )
            )
        return chunks


def _first_page(chunk: Any) -> int | None:
    pages = [
        item.prov[0].page_no
        for item in chunk.meta.doc_items
        if getattr(item, "prov", None)
    ]
    return min(pages) if pages else None
