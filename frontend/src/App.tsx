import { useCallback, useEffect, useState } from "react";

import {
  askQuestion,
  deleteDocument,
  getHealth,
  listDocuments,
  uploadDocument,
} from "./api";
import { ChatPanel } from "./components/ChatPanel";
import { Sidebar } from "./components/Sidebar";
import type {
  ChatMessage,
  DocumentRecord,
  HealthStatus,
} from "./types";

function messageFrom(error: unknown): string {
  return error instanceof Error ? error.message : "Something went wrong.";
}

function newId(): string {
  return (
    globalThis.crypto?.randomUUID?.() ??
    `${Date.now()}-${Math.random().toString(36).slice(2)}`
  );
}

export default function App() {
  const [documents, setDocuments] = useState<DocumentRecord[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [loadingDocuments, setLoadingDocuments] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [chatLoading, setChatLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const loadDocuments = useCallback(async () => {
    const next = await listDocuments();
    setDocuments(next);
    setSelectedId((current) =>
      current && next.some((item) => item.document_id === current)
        ? current
        : null,
    );
    return next;
  }, []);

  useEffect(() => {
    let cancelled = false;
    loadDocuments()
      .catch((reason: unknown) => {
        if (!cancelled) setError(messageFrom(reason));
      })
      .finally(() => {
        if (!cancelled) setLoadingDocuments(false);
      });
    return () => {
      cancelled = true;
    };
  }, [loadDocuments]);

  useEffect(() => {
    let cancelled = false;
    const check = () => {
      getHealth()
        .then((status) => {
          if (!cancelled) setHealth(status);
        })
        .catch(() => {
          if (!cancelled)
            setHealth({
              status: "degraded",
              qdrant: false,
              ollama: false,
              embedding_model: "",
              generation_model: "",
            });
        });
    };
    check();
    const timer = window.setInterval(check, 30_000);
    return () => {
      cancelled = true;
      window.clearInterval(timer);
    };
  }, []);

  const shouldPoll =
    uploading || documents.some((item) => item.status === "processing");

  useEffect(() => {
    if (!shouldPoll) return;
    const timer = window.setInterval(() => {
      loadDocuments().catch(() => undefined);
    }, 2500);
    return () => window.clearInterval(timer);
  }, [shouldPoll, loadDocuments]);

  const selectedDocument =
    documents.find((item) => item.document_id === selectedId) ?? null;

  const handleUpload = async (file: File) => {
    setUploading(true);
    setError(null);
    try {
      const document = await uploadDocument(file);
      await loadDocuments();
      setSelectedId(document.document_id);
    } catch (reason) {
      setError(messageFrom(reason));
      await loadDocuments().catch(() => undefined);
    } finally {
      setUploading(false);
      setSidebarOpen(false);
    }
  };

  const handleDelete = async (document: DocumentRecord) => {
    const confirmed = window.confirm(
      `Delete "${document.filename}" and all of its indexed chunks?`,
    );
    if (!confirmed) return;
    setError(null);
    try {
      await deleteDocument(document.document_id);
      if (selectedId === document.document_id) {
        setSelectedId(null);
        setMessages([]);
      }
      await loadDocuments();
    } catch (reason) {
      setError(messageFrom(reason));
    }
  };

  const handleSelect = (documentId: string | null) => {
    setSelectedId(documentId);
    setSidebarOpen(false);
  };

  const handleSend = async (question: string) => {
    if (chatLoading) return;
    setError(null);
    const userMessage: ChatMessage = {
      id: newId(),
      role: "user",
      content: question,
    };
    setMessages((current) => [...current, userMessage]);
    setChatLoading(true);
    try {
      const response = await askQuestion({
        question,
        documentId: selectedId,
      });
      setMessages((current) => [
        ...current,
        {
          id: newId(),
          role: "assistant",
          content: response.answer,
          sources: response.sources,
        },
      ]);
    } catch (reason) {
      setMessages((current) => [
        ...current,
        {
          id: newId(),
          role: "assistant",
          content: messageFrom(reason),
          error: true,
        },
      ]);
    } finally {
      setChatLoading(false);
    }
  };

  return (
    <div className="flex h-full overflow-hidden">
      <Sidebar
        documents={documents}
        selectedId={selectedId}
        loading={loadingDocuments}
        uploading={uploading}
        open={sidebarOpen}
        health={health}
        onSelect={handleSelect}
        onUpload={handleUpload}
        onDelete={handleDelete}
        onClose={() => setSidebarOpen(false)}
      />
      <ChatPanel
        messages={messages}
        documents={documents}
        selectedDocument={selectedDocument}
        loading={chatLoading}
        error={error}
        onSend={handleSend}
        onDismissError={() => setError(null)}
        onOpenSidebar={() => setSidebarOpen(true)}
      />
    </div>
  );
}
