export type DocumentStatus = "processing" | "ready" | "failed";

export interface DocumentRecord {
  document_id: string;
  filename: string;
  status: DocumentStatus;
  chunk_count: number;
  page_count: number;
  size_bytes: number;
  uploaded_at: string;
  error: string | null;
}

export interface Source {
  document_id: string;
  chunk_id: string;
  filename: string;
  text: string;
  page: number | null;
  score: number;
  headings: string[];
}

export interface ChatResponse {
  answer: string;
  sources: Source[];
  model: string;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources?: Source[];
  error?: boolean;
}

export interface ChatOptions {
  question: string;
  documentId: string | null;
  topK?: number;
}

export interface HealthStatus {
  status: "ok" | "degraded";
  qdrant: boolean;
  ollama: boolean;
  embedding_model: string;
  generation_model: string;
}
