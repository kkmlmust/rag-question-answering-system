"""Thin synchronous client for the Ollama HTTP API."""

from __future__ import annotations

from typing import Any

import httpx

from ..errors import ServiceUnavailableError


class OllamaUnavailableError(ServiceUnavailableError):
    code = "ollama_unavailable"


class OllamaClient:
    def __init__(
        self,
        base_url: str,
        timeout_seconds: float = 120.0,
        client: httpx.Client | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._client = client or httpx.Client(timeout=timeout_seconds)

    def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            response = self._client.post(f"{self._base_url}{path}", json=payload)
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise OllamaUnavailableError(
                f"Ollama request to {path} failed: {exc}"
            ) from exc

    def embed(self, model: str, texts: list[str]) -> list[list[float]]:
        data = self._post("/api/embed", {"model": model, "input": texts})
        embeddings = data.get("embeddings")
        if not isinstance(embeddings, list):
            raise OllamaUnavailableError(
                "Ollama returned an invalid embedding response"
            )
        return embeddings

    def chat(self, model: str, messages: list[dict[str, str]]) -> str:
        data = self._post(
            "/api/chat",
            {
                "model": model,
                "messages": messages,
                "stream": False,
                "options": {"temperature": 0.1},
            },
        )
        content = (data.get("message") or {}).get("content")
        if not isinstance(content, str) or not content.strip():
            raise OllamaUnavailableError("Ollama returned an empty chat response")
        return content.strip()

    def is_available(self) -> bool:
        try:
            response = self._client.get(f"{self._base_url}/api/tags", timeout=5.0)
            return response.is_success
        except httpx.HTTPError:
            return False
