"""FastAPI routes."""

from __future__ import annotations

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Request,
    Response,
    UploadFile,
)

from ..container import Services
from ..errors import DocumentNotFoundError
from ..schemas import (
    ChatRequest,
    ChatResponse,
    DocumentResponse,
    HealthResponse,
    SourceResponse,
)

router = APIRouter(prefix="/api")


def get_services(request: Request) -> Services:
    return request.app.state.services


@router.post("/documents/upload", response_model=DocumentResponse, status_code=201)
def upload_document(
    file: UploadFile = File(...),
    services: Services = Depends(get_services),
) -> DocumentResponse:
    limit = services.settings.max_upload_mb * 1024 * 1024
    content = file.file.read()
    if len(content) > limit:
        raise HTTPException(
            status_code=413,
            detail=(
                "File exceeds the "
                f"{services.settings.max_upload_mb} MB upload limit"
            ),
        )
    record = services.ingestion.ingest(file.filename or "upload", content)
    return DocumentResponse.from_record(record)


@router.get("/documents", response_model=list[DocumentResponse])
def list_documents(
    services: Services = Depends(get_services),
) -> list[DocumentResponse]:
    return [
        DocumentResponse.from_record(record) for record in services.registry.list()
    ]


@router.get("/documents/{document_id}", response_model=DocumentResponse)
def get_document(
    document_id: str,
    services: Services = Depends(get_services),
) -> DocumentResponse:
    record = services.registry.get(document_id)
    if record is None:
        raise DocumentNotFoundError(f"Document {document_id} was not found")
    return DocumentResponse.from_record(record)


@router.delete("/documents/{document_id}", status_code=204)
def delete_document(
    document_id: str,
    services: Services = Depends(get_services),
) -> Response:
    services.ingestion.delete(document_id)
    return Response(status_code=204)


@router.post("/chat", response_model=ChatResponse)
def chat(
    payload: ChatRequest,
    services: Services = Depends(get_services),
) -> ChatResponse:
    if payload.document_id and services.registry.get(payload.document_id) is None:
        raise DocumentNotFoundError(f"Document {payload.document_id} was not found")
    top_k = payload.top_k or services.settings.top_k
    if top_k > services.settings.max_top_k:
        raise HTTPException(
            status_code=422,
            detail=f"top_k must be at most {services.settings.max_top_k}",
        )
    sources = services.retriever.retrieve(
        query=payload.question,
        top_k=top_k,
        document_id=payload.document_id,
    )
    answer = services.generator.generate(payload.question, sources)
    return ChatResponse(
        answer=answer,
        sources=[SourceResponse.from_chunk(source) for source in sources],
        model=services.generator.model,
    )


@router.get("/health", response_model=HealthResponse)
def health(services: Services = Depends(get_services)) -> HealthResponse:
    qdrant_ok = services.vector_store.health()
    ollama_ok = services.ollama.is_available()
    return HealthResponse(
        status="ok" if qdrant_ok and ollama_ok else "degraded",
        qdrant=qdrant_ok,
        ollama=ollama_ok,
        embedding_model=services.embedder.model,
        generation_model=services.generator.model,
    )
