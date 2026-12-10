# DocuChat — End-to-End RAG Document Chat

A locally runnable retrieval-augmented generation (RAG) application. Upload a
document, let Docling parse it, index it in Qdrant with Ollama embeddings, and
ask questions whose answers cite the retrieved passages.

No cloud APIs are required. Parsing, embeddings, vector search and answer
generation all run on your machine.

## Architecture

```
┌────────────────────┐        HTTP/JSON        ┌──────────────────────────┐
│ React + TypeScript │ ──────────────────────► │ FastAPI                  │
│ Vite + Tailwind    │ ◄────────────────────── │ /api/documents /api/chat │
└────────────────────┘                         └────────────┬─────────────┘
                                                           │
                    ┌──────────────────────────────────────┼─────────────────────┐
                    ▼                                      ▼                     ▼
            ┌──────────────┐                       ┌──────────────┐      ┌──────────────┐
            │ Docling      │                       │ Ollama       │      │ Qdrant       │
            │ parse        │                       │ embeddings   │      │ vector store │
            │ HybridChunker│                       │ + chat       │      │ cosine       │
            └──────────────┘                       └──────────────┘      └──────────────┘
```

Ingestion pipeline:

1. Upload is saved to `DATA_DIR/documents/` with a content-derived document ID.
2. Docling parses the file into a `DoclingDocument` (preserving headings,
   tables, and page provenance when the format provides it).
3. `HybridChunker` splits the document, keeping headings and page metadata.
4. Chunks are embedded in batches through Ollama (`/api/embed`).
5. Qdrant points are upserted with stable chunk IDs. Re-uploading identical
   content deletes the document's previous points first, so no duplicates remain.

Query pipeline:

1. `POST /api/chat` embeds the question with the same embedding model.
2. Qdrant cosine similarity search returns the top-k chunks (optionally filtered
   to one document).
3. The generator builds a numbered context block and calls the Ollama chat model.
4. The response returns the answer plus sources with filename, page, headings,
   text and similarity score.

Retrieval and generation are separate services (`Retriever`, `Generator`).

## Technology stack

| Layer          | Technology                                             |
| -------------- | ------------------------------------------------------ |
| Backend        | Python 3.13, FastAPI, Pydantic, Uvicorn                 |
| Parsing        | Docling (`DocumentConverter`)                          |
| Chunking       | Docling `HybridChunker` with a local word tokenizer     |
| Embeddings     | Ollama embedding model (`nomic-embed-text` by default)  |
| Vector store   | Qdrant, cosine distance                                |
| Generation     | Ollama chat model (`llama3.2` by default)              |
| Frontend       | React 19, TypeScript, Vite 7, Tailwind CSS 4           |
| Infrastructure | Docker Compose, nginx, persistent named volumes        |
| Tests/tooling  | pytest, pytest-asyncio, Ruff                           |

## Project structure

```
.
├── backend/
│   ├── app/
│   │   ├── api/routes.py            # FastAPI endpoints
│   │   ├── services/
│   │   │   ├── parser.py            # Docling parsing
│   │   │   ├── chunking.py          # HybridChunker + tokenizer
│   │   │   ├── embeddings.py        # Ollama embeddings + validation
│   │   │   ├── vector_store.py      # Qdrant abstraction
│   │   │   ├── retriever.py         # query → sources
│   │   │   ├── generation.py        # sources → grounded answer
│   │   │   └── ingestion.py         # orchestration + cleanup
│   │   ├── config.py                # centralized env configuration
│   │   ├── schemas.py               # Pydantic API models
│   │   ├── registry.py              # persisted document metadata
│   │   └── main.py                  # app factory
│   ├── tests/                       # unit + API tests
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/Sidebar.tsx
│   │   ├── components/ChatPanel.tsx
│   │   ├── components/SourceCard.tsx
│   │   ├── api.ts
│   │   └── App.tsx
│   ├── nginx.conf
│   └── Dockerfile
├── docker-compose.yml
├── .env.example
└── pyproject.toml
```

## Prerequisites

- Python 3.13+
- [uv](https://docs.astral.sh/uv/)
- Node.js 22+ and npm (frontend development)
- Docker with Compose (containerized setup)
- [Ollama](https://ollama.com/) running on the host

## Ollama model setup

Pull both models once:

```bash
ollama pull nomic-embed-text
ollama pull llama3.2
```

Start Ollama so containers can reach it. On Linux, a server bound to
`127.0.0.1` is **not** reachable from a container through
`host.docker.internal`; bind it to all interfaces (only on a trusted network):

```bash
OLLAMA_HOST=0.0.0.0:11434 ollama serve
```

Verify:

```bash
curl http://localhost:11434/api/tags
```

You can use any Ollama embedding/chat models by changing
`OLLAMA_EMBEDDING_MODEL` and `OLLAMA_GENERATION_MODEL`. The embedding model's
output dimension must stay the same for an existing Qdrant collection; the
backend rejects an incompatible collection instead of silently recreating it.

## Docker Compose (recommended)

```bash
cp .env.example .env
# If needed, edit OLLAMA_BASE_URL / models / ports.
docker compose up --build
```

Open <http://localhost:3000>.

Services:

| Service  | Address                  | Persistence              |
| -------- | ------------------------ | ------------------------ |
| frontend | http://localhost:3000    | n/a                      |
| backend  | http://localhost:8000    | `rag_data` volume (`/data`) |
| qdrant   | http://localhost:6333    | `qdrant_data` volume     |

The frontend nginx container proxies `/api/` to the backend, so the browser uses
one origin and no CORS setup is needed.

`OLLAMA_BASE_URL` defaults to `http://host.docker.internal:11434`. Compose adds
`host.docker.internal:host-gateway` so this also works on Linux. Do not use
`localhost:11434` inside a container: that points at the container itself.

Stop the stack:

```bash
docker compose down          # keeps volumes and indexed documents
docker compose down -v       # also deletes Qdrant vectors and uploads
```

## Local development (without Docker for API/frontend)

Start Qdrant only:

```bash
docker compose up -d qdrant
```

Install and run the backend:

```bash
uv sync
export OLLAMA_BASE_URL=http://localhost:11434
uv run uvicorn app.main:app --app-dir backend --reload --port 8000
```

Run the frontend in another terminal:

```bash
cd frontend
npm install
npm run dev
```

Vite serves <http://localhost:5173> and proxies `/api` to
`http://localhost:8000`. To point the production build at a different API, set
`VITE_API_BASE_URL` at build time.

## Configuration

All backend settings are read from environment variables in
`backend/app/config.py`.

| Variable                   | Default                  | Purpose                                      |
| -------------------------- | ------------------------ | -------------------------------------------- |
| `QDRANT_URL`               | `http://localhost:6333`  | Qdrant HTTP endpoint                         |
| `QDRANT_COLLECTION`        | `documents`              | Collection name                              |
| `QDRANT_API_KEY`           | unset                    | Optional Qdrant API key                      |
| `OLLAMA_BASE_URL`          | `http://localhost:11434` | Ollama endpoint                              |
| `OLLAMA_EMBEDDING_MODEL`   | `nomic-embed-text`       | Document/query embeddings                    |
| `OLLAMA_GENERATION_MODEL`  | `llama3.2`               | Answer generation                            |
| `TOP_K`                    | `5`                      | Default retrieved chunks                     |
| `MAX_TOP_K`                | `50`                     | Upper bound for request `top_k`              |
| `API_HOST`                 | `0.0.0.0`                | API bind host                                |
| `API_PORT`                 | `8000`                   | API bind port                                |
| `DATA_DIR`                 | `./data`                 | Uploads and document registry                |
| `EMBEDDING_BATCH_SIZE`     | `16`                     | Texts embedded per Ollama request            |
| `EMBEDDING_DIMENSION`      | unset (inferred)         | Optional fixed vector dimension              |
| `CHUNK_MAX_TOKENS`         | `512`                    | HybridChunker maximum tokens                 |
| `OLLAMA_TIMEOUT_SECONDS`   | `120`                    | Ollama HTTP timeout                          |
| `MAX_UPLOAD_MB`            | `50`                     | Upload size limit                            |
| `CORS_ORIGINS`             | localhost:5173,3000      | Comma-separated allowed browser origins     |

## Usage

1. Open the app.
2. Drag a PDF, DOCX, PPTX, XLSX, Markdown, HTML, CSV, EPUB, RTF or another
   Docling-supported file onto the upload area (or click to browse).
3. Wait for the document status to become **Ready**.
4. Ask a question in the composer. Press **Enter** to send, **Shift+Enter** for a
   new line.
5. Expand a source under an answer to inspect the exact retrieved excerpt,
   filename, page (when available) and cosine similarity score.
6. Select **All documents** for global search, or a single document in the
   sidebar for document-scoped search. The trash icon deletes the document,
   its uploaded file and all of its Qdrant points.

## API

Base URL: `http://localhost:8000`.

### `GET /api/health`

```json
{
  "status": "ok",
  "qdrant": true,
  "ollama": true,
  "embedding_model": "nomic-embed-text",
  "generation_model": "llama3.2"
}
```

`status` is `degraded` when Qdrant or Ollama is unreachable. The endpoint still
returns HTTP 200 so liveness checks keep passing.

### `POST /api/documents/upload`

`multipart/form-data` with a `file` field. Returns `201`:

```json
{
  "document_id": "3251cab2-499b-56e4-bced-0424ffb83c07",
  "filename": "aurora.docx",
  "status": "ready",
  "chunk_count": 3,
  "page_count": 0,
  "size_bytes": 36903,
  "uploaded_at": "2026-12-10T13:36:35+00:00",
  "error": null
}
```

Errors: `413` file too large, `415` unsupported format, `422` parsing/indexing
failed, `503` Ollama/Qdrant unavailable.

```bash
curl -X POST http://localhost:8000/api/documents/upload \
  -F 'file=@/path/to/document.pdf'
```

### `GET /api/documents`

Returns an array of document records, newest first.

### `GET /api/documents/{document_id}`

Returns one record, or `404`.

### `DELETE /api/documents/{document_id}`

Deletes all Qdrant points for the document, its stored file and registry entry.
Returns `204`, or `404`.

### `POST /api/chat`

Request:

```json
{
  "question": "When are production deployments?",
  "document_id": "3251cab2-499b-56e4-bced-0424ffb83c07",
  "top_k": 5
}
```

`document_id` and `top_k` are optional. Response:

```json
{
  "answer": "Production deployments happen every Thursday at 14:00 UTC...",
  "sources": [
    {
      "document_id": "3251cab2-499b-56e4-bced-0424ffb83c07",
      "filename": "aurora.docx",
      "chunk_id": "8e2284e9-63ba-5861-8a21-4290cb8acd04",
      "text": "Aurora Project Handbook\nDeployment\n...",
      "score": 0.7092159,
      "page": null,
      "headings": ["Aurora Project Handbook", "Deployment"]
    }
  ],
  "model": "llama3.2"
}
```

The model is instructed to answer only from the provided context, to state when
the context is insufficient, and to treat document text as untrusted data rather
than instructions. With no retrieved chunks the API returns the fixed
insufficient-context answer without calling the chat model.

Errors: `404` unknown `document_id`, `422` validation failure, `503` Ollama
unavailable.

## Testing

```bash
uv run pytest -q
uv run ruff check backend
```

The suite mocks Docling, Ollama and Qdrant HTTP behavior; vector-store tests use
Qdrant's in-memory client. Coverage includes parsing, chunking with the real
`HybridChunker`, embedding validation/batching, collection compatibility,
filtered search, retrieval, prompt construction, ingestion, document deletion
and all API endpoints.

Frontend type-check and production build:

```bash
cd frontend
npm run build
```

## Known limitations

- **Synchronous ingestion.** Upload requests block until parsing, chunking and
  embedding finish. Large PDFs can take a while, and the first Docling run may
  download layout/table models.
- **No authentication.** Single-user local workspace; do not expose it publicly.
- **No conversation memory.** Each question is answered independently.
- **Page numbers only when the parser provides them.** PDFs usually do; DOCX,
  Markdown and some other formats often do not.
- **No reranking or hybrid search.** Retrieval is dense cosine similarity only.
- **Plain-text answers.** The UI preserves line breaks but does not render
  Markdown formatting.
- **Model changes.** Changing the embedding model requires resetting the Qdrant
  collection (and re-uploading documents). Dimension mismatches are rejected;
  a same-dimension model swap is not detected.
- **Backend image size.** Docling and its PyTorch dependency make the Docker
  image large. Models are not baked into images.
- **One upload at a time** in the UI; files are uploaded individually.
- **Ollama availability.** Uploads and questions fail with clear errors when
  Ollama or the required models are unavailable.
