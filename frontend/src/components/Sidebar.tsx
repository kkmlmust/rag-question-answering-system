import { useRef, useState, type DragEvent } from "react";

import { formatBytes } from "../api";
import {
  AlertIcon,
  CloseIcon,
  FileIcon,
  LogoIcon,
  TrashIcon,
  UploadIcon,
} from "../icons";
import type { DocumentRecord, HealthStatus } from "../types";

const ACCEPTED_TYPES =
  ".pdf,.docx,.doc,.pptx,.ppt,.xlsx,.xls,.odt,.ods,.odp,.html,.htm,.mhtml,.md,.markdown,.adoc,.asciidoc,.csv,.epub,.rtf";

interface SidebarProps {
  documents: DocumentRecord[];
  selectedId: string | null;
  loading: boolean;
  uploading: boolean;
  open: boolean;
  health: HealthStatus | null;
  onSelect: (documentId: string | null) => void;
  onUpload: (file: File) => void;
  onDelete: (document: DocumentRecord) => void;
  onClose: () => void;
}

function statusBadge(document: DocumentRecord) {
  if (document.status === "processing") {
    return (
      <span className="inline-flex items-center gap-1.5 text-amber-300">
        <span className="size-1.5 animate-pulse rounded-full bg-amber-300" />
        Processing
      </span>
    );
  }
  if (document.status === "failed") {
    return (
      <span className="inline-flex items-center gap-1.5 text-rose-300">
        <span className="size-1.5 rounded-full bg-rose-300" />
        Failed
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1.5 text-emerald-300">
      <span className="size-1.5 rounded-full bg-emerald-300" />
      Ready
    </span>
  );
}

export function Sidebar({
  documents,
  selectedId,
  loading,
  uploading,
  open,
  health,
  onSelect,
  onUpload,
  onDelete,
  onClose,
}: SidebarProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);

  const handleFile = (file: File | undefined) => {
    if (file && !uploading) onUpload(file);
    if (inputRef.current) inputRef.current.value = "";
  };

  const handleDrop = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setDragging(false);
    handleFile(event.dataTransfer.files[0]);
  };

  const healthLabel =
    health === null
      ? "Checking services…"
      : health.status === "ok"
        ? "Services online"
        : "Degraded — check Ollama/Qdrant";

  return (
    <>
      {open && (
        <button
          type="button"
          aria-label="Close sidebar"
          onClick={onClose}
          className="fixed inset-0 z-30 cursor-default bg-stone-950/50 backdrop-blur-sm lg:hidden"
        />
      )}

      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-[19.5rem] shrink-0 flex-col border-r border-stone-800/60 bg-stone-950 text-stone-300 transition-transform duration-200 lg:static lg:translate-x-0 ${
          open ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex items-center gap-3 px-5 pt-5 pb-4">
          <LogoIcon className="size-9 text-emerald-400" />
          <div className="min-w-0">
            <p className="text-[15px] font-semibold tracking-tight text-stone-50">
              DocuChat
            </p>
            <p className="text-[11px] text-stone-500">
              Local RAG workspace
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close sidebar"
            className="ml-auto rounded-lg p-1.5 text-stone-500 hover:bg-stone-800 hover:text-stone-200 lg:hidden"
          >
            <CloseIcon className="size-4" />
          </button>
        </div>

        <div className="px-4">
          <div
            onDragOver={(event) => {
              event.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={handleDrop}
            className={`rounded-xl border border-dashed p-3 transition ${
              dragging
                ? "border-emerald-400 bg-emerald-400/10"
                : "border-stone-700/80 bg-stone-900/40"
            }`}
          >
            <input
              ref={inputRef}
              type="file"
              accept={ACCEPTED_TYPES}
              className="hidden"
              onChange={(event) => handleFile(event.target.files?.[0])}
            />
            <button
              type="button"
              disabled={uploading}
              onClick={() => inputRef.current?.click()}
              className="flex w-full items-center gap-3 rounded-lg text-left disabled:cursor-wait"
            >
              <span className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-emerald-400/10 text-emerald-300">
                {uploading ? (
                  <span className="size-4 animate-spin rounded-full border-2 border-emerald-300/30 border-t-emerald-300" />
                ) : (
                  <UploadIcon className="size-4" />
                )}
              </span>
              <span className="min-w-0">
                <span className="block text-[13px] font-medium text-stone-100">
                  {uploading ? "Processing document…" : "Upload document"}
                </span>
                <span className="block truncate text-[11px] text-stone-500">
                  Drag &amp; drop or click to browse
                </span>
              </span>
            </button>
          </div>
        </div>

        <div className="flex items-center justify-between px-5 pt-6 pb-2">
          <h2 className="text-[10px] font-semibold tracking-[0.14em] text-stone-500 uppercase">
            Documents
          </h2>
          <span className="rounded-full bg-stone-800 px-2 py-0.5 text-[10px] font-medium text-stone-400">
            {documents.length}
          </span>
        </div>

        <nav className="min-h-0 flex-1 overflow-y-auto px-3 pb-4">
          <button
            type="button"
            onClick={() => onSelect(null)}
            aria-pressed={selectedId === null}
            className={`mb-1 flex w-full items-center gap-2.5 rounded-lg px-2.5 py-2 text-left text-[13px] transition ${
              selectedId === null
                ? "bg-stone-800 text-stone-100"
                : "text-stone-400 hover:bg-stone-900 hover:text-stone-200"
            }`}
          >
            <span className="flex size-6 items-center justify-center rounded-md bg-emerald-400/10 text-emerald-300">
              <svg viewBox="0 0 24 24" fill="none" className="size-3.5">
                <path
                  d="M4 6h16M4 12h16M4 18h10"
                  stroke="currentColor"
                  strokeWidth="1.8"
                  strokeLinecap="round"
                />
              </svg>
            </span>
            All documents
          </button>

          {loading && documents.length === 0 && (
            <div className="space-y-2 px-1 py-2">
              {[0, 1, 2].map((item) => (
                <div
                  key={item}
                  className="h-14 animate-pulse rounded-lg bg-stone-900"
                />
              ))}
            </div>
          )}

          {!loading && documents.length === 0 && (
            <p className="px-2.5 py-3 text-[12px] leading-relaxed text-stone-600">
              No documents yet. Upload a PDF, DOCX or other Docling-supported
              file to start.
            </p>
          )}

          <ul className="space-y-1">
            {documents.map((document) => {
              const active = selectedId === document.document_id;
              return (
                <li
                  key={document.document_id}
                  className={`group relative rounded-lg transition ${
                    active
                      ? "bg-stone-800"
                      : "hover:bg-stone-900/80"
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => onSelect(document.document_id)}
                    aria-pressed={active}
                    className="w-full rounded-lg px-2.5 py-2.5 pr-9 text-left"
                  >
                    <span className="flex items-start gap-2.5">
                      <FileIcon
                        className={`mt-0.5 size-4 shrink-0 ${
                          active ? "text-emerald-300" : "text-stone-500"
                        }`}
                      />
                      <span className="min-w-0 flex-1">
                        <span
                          className={`block truncate text-[12.5px] ${
                            active ? "text-stone-100" : "text-stone-300"
                          }`}
                          title={document.filename}
                        >
                          {document.filename}
                        </span>
                        <span className="mt-1 flex flex-wrap items-center gap-x-2 gap-y-1 text-[10.5px] text-stone-500">
                          {statusBadge(document)}
                          {document.chunk_count > 0 && (
                            <span>
                              {document.chunk_count} chunk
                              {document.chunk_count === 1 ? "" : "s"}
                            </span>
                          )}
                          {document.page_count > 0 && (
                            <span>{document.page_count} pages</span>
                          )}
                          <span>{formatBytes(document.size_bytes)}</span>
                        </span>
                        {document.status === "failed" && document.error && (
                          <span className="mt-1 line-clamp-2 block text-[10.5px] leading-snug text-rose-300/90">
                            {document.error}
                          </span>
                        )}
                      </span>
                    </span>
                  </button>
                  <button
                    type="button"
                    onClick={() => onDelete(document)}
                    title={`Delete ${document.filename}`}
                    aria-label={`Delete ${document.filename}`}
                    className="absolute top-2 right-2 rounded-md p-1 text-stone-600 opacity-100 transition hover:bg-stone-700 hover:text-rose-300 focus-visible:opacity-100 lg:opacity-0 lg:group-hover:opacity-100"
                  >
                    <TrashIcon className="size-3.5" />
                  </button>
                </li>
              );
            })}
          </ul>
        </nav>

        <div className="border-t border-stone-800/80 px-5 py-3">
          <div className="flex items-center gap-2 text-[10.5px] text-stone-500">
            {health?.status === "degraded" ? (
              <AlertIcon className="size-3.5 text-amber-400" />
            ) : (
              <span
                className={`size-1.5 rounded-full ${
                  health === null
                    ? "animate-pulse bg-stone-500"
                    : health.status === "ok"
                      ? "bg-emerald-400"
                      : "bg-amber-400"
                }`}
              />
            )}
            <span>{healthLabel}</span>
          </div>
          {health && health.status === "ok" && (
            <p className="mt-1 truncate text-[10px] text-stone-600">
              {health.generation_model}
            </p>
          )}
        </div>
      </aside>
    </>
  );
}
