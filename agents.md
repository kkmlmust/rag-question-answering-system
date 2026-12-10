# AGENT INSTRUCTIONS

## Project Overview
This repository contains an end-to-end Retrieval-Augmented Generation (RAG) application with document ingestion, vector search, LLM-based generation, and a web interface.

## General Rules

- Always inspect the existing codebase before making changes.
- Read README.md, pyproject.toml and relevant source files.
- Preserve existing working functionality.
- Do not rewrite existing modules without a clear technical reason.
- Follow the existing project conventions.
- Prefer simple, maintainable solutions over unnecessary abstractions.
- Do not overengineer the MVP.

## Architecture

Expected technology stack:

- Python 3.11+
- FastAPI
- Docling and HybridChunker
- Ollama for embeddings and generation
- Qdrant for vector storage
- React, TypeScript, Vite and Tailwind CSS
- Docker Compose
- pytest and Ruff

Keep components modular and responsibilities clearly separated.

## Code Quality

- Use type hints.
- Validate inputs with Pydantic.
- Handle errors explicitly.
- Avoid duplicated business logic.
- Keep API handlers thin.
- Use environment variables for configuration.
- Never hardcode secrets or machine-specific paths.
- Do not introduce LangChain, LlamaIndex or unnecessary infrastructure without justification.

## Development Workflow

1. Inspect the relevant code before modifying it.
2. Prepare a concise implementation plan for significant changes.
3. Implement incrementally.
4. Add or update tests.
5. Run relevant tests and Ruff.
6. Review the final diff for regressions and unrelated changes.
7. Update documentation when behavior changes.

## Testing

- Write meaningful unit tests.
- Mock external services where appropriate.
- Keep integration tests separate.
- Do not claim tests passed unless they were actually executed.

## Documentation

- Keep README.md accurate and up to date.
- Document actual functionality only.
- Record important configuration requirements and known limitations.

## Important Constraints

- Do not modify unrelated functionality.
- Do not introduce fake implementations or placeholder success responses.
- Do not silently ignore errors.
- Do not claim incomplete features are implemented.
- Ask for clarification when an important architectural decision cannot be safely inferred.

Always prioritize correctness, simplicity, maintainability and a working application.