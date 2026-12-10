import { useEffect, useRef, useState, type KeyboardEvent } from "react";

import { AlertIcon, MenuIcon, SendIcon, SparkIcon } from "../icons";
import type { ChatMessage, DocumentRecord } from "../types";
import { SourceCard } from "./SourceCard";

interface ChatPanelProps {
  messages: ChatMessage[];
  documents: DocumentRecord[];
  selectedDocument: DocumentRecord | null;
  loading: boolean;
  error: string | null;
  onSend: (question: string) => void;
  onDismissError: () => void;
  onOpenSidebar: () => void;
}

const SUGGESTIONS = [
  "Summarize the key points of this document.",
  "What are the main findings?",
  "Explain the most important details in simple terms.",
];

function Dots() {
  return (
    <span className="inline-flex items-center gap-1 py-1">
      {[0, 1, 2].map((dot) => (
        <span
          key={dot}
          className="size-1.5 animate-bounce rounded-full bg-stone-400"
          style={{ animationDelay: `${dot * 120}ms` }}
        />
      ))}
    </span>
  );
}

export function ChatPanel({
  messages,
  documents,
  selectedDocument,
  loading,
  error,
  onSend,
  onDismissError,
  onOpenSidebar,
}: ChatPanelProps) {
  const [input, setInput] = useState("");
  const scrollRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    const node = scrollRef.current;
    if (node) node.scrollTo({ top: node.scrollHeight, behavior: "smooth" });
  }, [messages, loading]);

  const submit = () => {
    const question = input.trim();
    if (!question || loading) return;
    onSend(question);
    setInput("");
    textareaRef.current?.focus();
  };

  const handleKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      submit();
    }
  };

  const readyDocuments = documents.filter(
    (document) => document.status === "ready",
  ).length;
  const isEmpty = messages.length === 0 && !loading;

  return (
    <main className="flex min-w-0 flex-1 flex-col bg-[#f4f3ef]">
      <header className="flex items-center gap-3 border-b border-stone-200/80 bg-[#f4f3ef]/90 px-4 py-3 backdrop-blur sm:px-6">
        <button
          type="button"
          onClick={onOpenSidebar}
          aria-label="Open documents sidebar"
          className="rounded-lg p-2 text-stone-500 hover:bg-stone-200/70 lg:hidden"
        >
          <MenuIcon className="size-5" />
        </button>
        <div className="min-w-0">
          <h1 className="truncate text-[14px] font-semibold tracking-tight text-stone-800">
            {selectedDocument ? selectedDocument.filename : "All documents"}
          </h1>
          <p className="mt-0.5 flex items-center gap-1.5 text-[11px] text-stone-500">
            {selectedDocument ? (
              <>
                <span className="size-1.5 rounded-full bg-emerald-500" />
                Scoped to this document
              </>
            ) : (
              <>
                <span className="size-1.5 rounded-full bg-emerald-500" />
                Searching {readyDocuments} indexed document
                {readyDocuments === 1 ? "" : "s"}
              </>
            )}
          </p>
        </div>
        <span className="ml-auto hidden rounded-full border border-stone-200 bg-white/70 px-2.5 py-1 text-[10px] font-medium text-stone-500 sm:block">
          Local · private
        </span>
      </header>

      <div ref={scrollRef} className="min-h-0 flex-1 overflow-y-auto">
        <div className="mx-auto w-full max-w-3xl px-4 py-6 sm:px-8 sm:py-10">
          {isEmpty && (
            <section className="animate-rise mx-auto flex h-full max-w-xl flex-col items-center justify-center pt-[8vh] text-center">
              <div className="mb-5 flex size-12 items-center justify-center rounded-2xl bg-stone-900 text-emerald-300 shadow-sm">
                <SparkIcon className="size-6" />
              </div>
              <h2 className="text-xl font-semibold tracking-tight text-stone-900">
                Ask your documents
              </h2>
              <p className="mt-2 max-w-sm text-[13px] leading-relaxed text-stone-500">
                {readyDocuments > 0
                  ? "Answers are grounded in your indexed files. Every response cites the passages it used."
                  : "Upload a document in the sidebar to get started. Uploaded files are parsed, chunked and indexed locally."}
              </p>

              <div className="mt-7 grid w-full gap-2 sm:grid-cols-1">
                {SUGGESTIONS.map((suggestion) => (
                  <button
                    key={suggestion}
                    type="button"
                    disabled={readyDocuments === 0}
                    onClick={() => onSend(suggestion)}
                    className="group flex items-center gap-3 rounded-xl border border-stone-200 bg-white/80 px-4 py-3 text-left text-[12.5px] text-stone-600 transition hover:border-stone-300 hover:bg-white hover:text-stone-900 disabled:cursor-not-allowed disabled:opacity-45"
                  >
                    <span className="text-stone-400 group-hover:text-emerald-600">
                      <SparkIcon className="size-4" />
                    </span>
                    {suggestion}
                  </button>
                ))}
              </div>
            </section>
          )}

          <div className="space-y-6">
            {messages.map((message) =>
              message.role === "user" ? (
                <div
                  key={message.id}
                  className="animate-rise flex justify-end"
                >
                  <div className="max-w-[85%] rounded-2xl rounded-br-md bg-stone-900 px-4 py-2.5 text-[13.5px] leading-relaxed text-stone-50 shadow-sm">
                    {message.content}
                  </div>
                </div>
              ) : (
                <article
                  key={message.id}
                  className="animate-rise flex gap-3"
                >
                  <div
                    className={`mt-0.5 flex size-7 shrink-0 items-center justify-center rounded-lg ${
                      message.error
                        ? "bg-rose-100 text-rose-600"
                        : "bg-emerald-600 text-white"
                    }`}
                  >
                    {message.error ? (
                      <AlertIcon className="size-4" />
                    ) : (
                      <SparkIcon className="size-4" />
                    )}
                  </div>
                  <div className="min-w-0 flex-1">
                    <p
                      className={`pt-0.5 text-[13.5px] leading-relaxed whitespace-pre-wrap ${
                        message.error ? "text-rose-700" : "text-stone-800"
                      }`}
                    >
                      {message.content}
                    </p>
                    {message.sources && message.sources.length > 0 && (
                      <div className="mt-3">
                        <p className="mb-1.5 text-[10px] font-semibold tracking-[0.12em] text-stone-400 uppercase">
                          Sources
                        </p>
                        <div className="space-y-1.5">
                          {message.sources.map((source, index) => (
                            <SourceCard
                              key={source.chunk_id}
                              source={source}
                              index={index + 1}
                            />
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                </article>
              ),
            )}

            {loading && (
              <div className="flex gap-3">
                <div className="mt-0.5 flex size-7 shrink-0 items-center justify-center rounded-lg bg-emerald-600 text-white">
                  <SparkIcon className="size-4" />
                </div>
                <div className="flex items-center gap-2 pt-1 text-[12px] text-stone-500">
                  <Dots />
                  Searching your documents…
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      <div className="border-t border-stone-200/80 bg-[#f4f3ef]/95 px-4 pt-3 pb-4 backdrop-blur sm:px-8">
        <div className="mx-auto w-full max-w-3xl">
          {error && (
            <div
              role="alert"
              className="mb-2 flex items-start gap-2 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-[12px] text-rose-700"
            >
              <AlertIcon className="mt-0.5 size-4 shrink-0" />
              <p className="flex-1">{error}</p>
              <button
                type="button"
                onClick={onDismissError}
                className="rounded px-1 text-[11px] font-medium text-rose-500 hover:text-rose-800"
              >
                Dismiss
              </button>
            </div>
          )}

          <div className="flex items-end gap-2 rounded-2xl border border-stone-300/80 bg-white p-2 shadow-sm transition focus-within:border-stone-400 focus-within:shadow-md">
            <textarea
              ref={textareaRef}
              value={input}
              onChange={(event) => setInput(event.target.value)}
              onKeyDown={handleKeyDown}
              rows={1}
              placeholder={
                documents.length === 0
                  ? "Upload a document first…"
                  : "Ask a question about your documents…"
              }
              aria-label="Question"
              className="max-h-40 min-h-9 flex-1 resize-none bg-transparent px-2 py-1.5 text-[13.5px] leading-relaxed text-stone-800 outline-none placeholder:text-stone-400"
            />
            <button
              type="button"
              onClick={submit}
              disabled={!input.trim() || loading}
              aria-label="Send question"
              className="flex size-9 shrink-0 items-center justify-center rounded-xl bg-stone-900 text-white transition hover:bg-stone-700 disabled:cursor-not-allowed disabled:bg-stone-300"
            >
              <SendIcon className="size-4" />
            </button>
          </div>
          <p className="mt-2 text-center text-[10px] text-stone-400">
            Answers come only from your indexed documents. Verify important
            information.
          </p>
        </div>
      </div>
    </main>
  );
}
