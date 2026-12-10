"""Application errors with HTTP status mapping."""

from __future__ import annotations


class AppError(Exception):
    status_code = 500
    code = "internal_error"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class DocumentNotFoundError(AppError):
    status_code = 404
    code = "document_not_found"


class UnsupportedDocumentTypeError(AppError):
    status_code = 415
    code = "unsupported_document_type"


class IngestionError(AppError):
    status_code = 422
    code = "ingestion_failed"


class IncompatibleCollectionError(AppError):
    status_code = 409
    code = "incompatible_collection"


class ServiceUnavailableError(AppError):
    status_code = 503
    code = "service_unavailable"
