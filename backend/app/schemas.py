"""Pydantic request and response schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

from .domain import DocumentRecord, RetrievedChunk

DocumentStatus = Literal["processing", "ready", "failed"]


class DocumentResponse(BaseModel):
    document_id: str
    filename: str
    status: DocumentStatus
    chunk_count: int
    page_count: int
    size_bytes: int
    uploaded_at: str
    error: str | None = None

    @classmethod
    def from_record(cls, record: DocumentRecord) -> DocumentResponse:
        return cls(**record.as_dict())


class SourceResponse(BaseModel):
    document_id: str
    filename: str
    chunk_id: str
    text: str
    score: float
    page: int | None = None
    headings: list[str] = Field(default_factory=list)

    @classmethod
    def from_chunk(cls, chunk: RetrievedChunk) -> SourceResponse:
        return cls(
            document_id=chunk.document_id,
            filename=chunk.filename,
            chunk_id=chunk.chunk_id,
            text=chunk.text,
            score=chunk.score,
            page=chunk.page,
            headings=list(chunk.headings),
        )


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    document_id: str | None = None
    top_k: int | None = Field(default=None, ge=1, le=50)

    @field_validator("question")
    @classmethod
    def question_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("question must not be blank")
        return value

    @field_validator("document_id")
    @classmethod
    def empty_document_id_is_none(cls, value: str | None) -> str | None:
        return value or None


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceResponse]
    model: str


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    qdrant: bool
    ollama: bool
    embedding_model: str
    generation_model: str
