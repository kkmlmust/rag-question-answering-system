"""Centralized environment-based configuration."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def _env(name: str, default: str) -> str:
    return os.getenv(name, default)


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer, got {raw!r}") from exc


def _env_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        return float(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be a number, got {raw!r}") from exc


@dataclass(frozen=True)
class Settings:
    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "documents"
    qdrant_api_key: str | None = None
    ollama_base_url: str = "http://localhost:11434"
    ollama_embedding_model: str = "nomic-embed-text"
    ollama_generation_model: str = "llama3.2"
    top_k: int = 5
    max_top_k: int = 50
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    data_dir: Path = Path("./data")
    embedding_batch_size: int = 16
    embedding_dimension: int | None = None
    chunk_max_tokens: int = 512
    ollama_timeout_seconds: float = 120.0
    max_upload_mb: int = 50
    cors_origins: tuple[str, ...] = field(
        default_factory=lambda: ("http://localhost:5173", "http://localhost:3000")
    )

    @classmethod
    def from_env(cls) -> Settings:
        origins = tuple(
            origin.strip()
            for origin in _env(
                "CORS_ORIGINS", "http://localhost:5173,http://localhost:3000"
            ).split(",")
            if origin.strip()
        )
        dimension_raw = os.getenv("EMBEDDING_DIMENSION")
        dimension = (
            int(dimension_raw) if dimension_raw and dimension_raw.strip() else None
        )
        settings = cls(
            qdrant_url=_env("QDRANT_URL", "http://localhost:6333"),
            qdrant_collection=_env("QDRANT_COLLECTION", "documents"),
            qdrant_api_key=os.getenv("QDRANT_API_KEY") or None,
            ollama_base_url=_env("OLLAMA_BASE_URL", "http://localhost:11434"),
            ollama_embedding_model=_env("OLLAMA_EMBEDDING_MODEL", "nomic-embed-text"),
            ollama_generation_model=_env("OLLAMA_GENERATION_MODEL", "llama3.2"),
            top_k=_env_int("TOP_K", 5),
            max_top_k=_env_int("MAX_TOP_K", 50),
            api_host=_env("API_HOST", "0.0.0.0"),
            api_port=_env_int("API_PORT", 8000),
            data_dir=Path(_env("DATA_DIR", "./data")),
            embedding_batch_size=_env_int("EMBEDDING_BATCH_SIZE", 16),
            embedding_dimension=dimension,
            chunk_max_tokens=_env_int("CHUNK_MAX_TOKENS", 512),
            ollama_timeout_seconds=_env_float("OLLAMA_TIMEOUT_SECONDS", 120.0),
            max_upload_mb=_env_int("MAX_UPLOAD_MB", 50),
            cors_origins=origins,
        )
        settings.validate()
        return settings

    def validate(self) -> None:
        if self.top_k < 1:
            raise ValueError("TOP_K must be at least 1")
        if self.max_top_k < self.top_k:
            raise ValueError("MAX_TOP_K must be greater than or equal to TOP_K")
        if self.embedding_batch_size < 1:
            raise ValueError("EMBEDDING_BATCH_SIZE must be at least 1")
        if self.chunk_max_tokens < 32:
            raise ValueError("CHUNK_MAX_TOKENS must be at least 32")
        if self.max_upload_mb < 1:
            raise ValueError("MAX_UPLOAD_MB must be at least 1")
        if self.ollama_timeout_seconds <= 0:
            raise ValueError("OLLAMA_TIMEOUT_SECONDS must be positive")
        if self.embedding_dimension is not None and self.embedding_dimension < 1:
            raise ValueError("EMBEDDING_DIMENSION must be positive")

    @property
    def documents_dir(self) -> Path:
        return self.data_dir / "documents"

    @property
    def index_path(self) -> Path:
        return self.documents_dir / "index.json"
