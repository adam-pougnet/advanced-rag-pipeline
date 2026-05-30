const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const API_KEY = process.env.NEXT_PUBLIC_API_KEY;

function authHeaders(): HeadersInit {
  return API_KEY ? { "x-api-key": API_KEY } : {};
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let message = `Request failed with status ${response.status}`;
    try {
      const payload = await response.json();
      message = payload.detail || message;
    } catch {
      // Keep default message when the API does not return JSON.
    }
    throw new Error(message);
  }
  return response.json();
}

export type DocumentRecord = {
  id: string;
  name: string;
  file_type: string;
  status: "processing" | "ready" | "failed";
  chunk_count: number;
  error_message?: string | null;
  uploaded_at: string;
  processed_at?: string | null;
};

export type Citation = {
  id: number;
  chunk_id: string;
  document_id: string;
  document_name: string;
  page_number?: number | null;
  section_title?: string | null;
  chunk_text: string;
  score: number;
};

export type RetrievalResult = {
  chunk_id: string;
  document_id: string;
  document_name: string;
  page_number?: number | null;
  section_title?: string | null;
  chunk_text: string;
  vector_score: number;
  keyword_score: number;
  final_score: number;
  rerank_score?: number | null;
};

export type RetrievalDebug = {
  query: string;
  rewritten_query: string;
  vector_results: RetrievalResult[];
  bm25_results: RetrievalResult[];
  merged_results: RetrievalResult[];
  reranked_results: RetrievalResult[];
  latency_ms: number;
};

export type QueryResponse = {
  answer: string;
  citations: Citation[];
  confidence_score: number;
  low_confidence: boolean;
  retrieval_debug?: RetrievalDebug | null;
};

export type MetricPoint = {
  label: string;
  value: number;
};

export type DashboardMetrics = {
  uploaded_documents: number;
  processing_documents: number;
  failed_documents: number;
  chunks_created: number;
  average_chunk_length: number;
  average_retrieval_latency_ms: number;
  average_generation_latency_ms: number;
  total_query_count: number;
  retrieval_confidence_score: number;
  citation_coverage_percentage: number;
  low_confidence_answers: number;
  top_questions: MetricPoint[];
  query_volume_over_time: MetricPoint[];
  latency_over_time: MetricPoint[];
  retrieval_score_distribution: MetricPoint[];
  documents_by_chunk_count: MetricPoint[];
  answer_confidence_trends: MetricPoint[];
};

export type EvaluationCase = {
  question: string;
  expected_source: string;
  expected_keywords: string[];
  expected_answer?: string;
};

export type EvaluationResult = {
  id: number;
  question: string;
  expected_source: string;
  expected_answer?: string | null;
  precision: number;
  expected_source_found: boolean;
  citation_accuracy: number;
  keyword_coverage: number;
  answer_similarity: number;
  hallucination_risk: number;
  latency_ms: number;
  answer: string;
  created_at: string;
};

export type EvaluationRun = {
  id: number;
  total_cases: number;
  avg_precision: number;
  avg_keyword_coverage: number;
  avg_answer_similarity: number;
  avg_hallucination_risk: number;
  source_hit_rate: number;
  created_at: string;
  results: EvaluationResult[];
};

export async function listDocuments(): Promise<DocumentRecord[]> {
  const response = await fetch(`${API_BASE_URL}/documents`, { headers: authHeaders(), cache: "no-store" });
  return handleResponse(response);
}

export async function uploadDocument(file: File): Promise<DocumentRecord> {
  const formData = new FormData();
  formData.append("file", file);
  const response = await fetch(`${API_BASE_URL}/documents/upload`, {
    method: "POST",
    headers: authHeaders(),
    body: formData
  });
  return handleResponse(response);
}

export async function deleteDocument(documentId: string): Promise<{ status: string; document_id: string }> {
  const response = await fetch(`${API_BASE_URL}/documents/${documentId}`, {
    method: "DELETE",
    headers: authHeaders()
  });
  return handleResponse(response);
}

export async function askQuestion(question: string): Promise<QueryResponse> {
  const response = await fetch(`${API_BASE_URL}/query`, {
    method: "POST",
    headers: {
      "content-type": "application/json",
      ...authHeaders()
    },
    body: JSON.stringify({ question, include_debug: true })
  });
  return handleResponse(response);
}

export async function getDashboardMetrics(): Promise<DashboardMetrics> {
  const response = await fetch(`${API_BASE_URL}/dashboard/metrics`, { headers: authHeaders(), cache: "no-store" });
  return handleResponse(response);
}

export async function runEvaluation(cases: EvaluationCase[]): Promise<EvaluationRun> {
  const response = await fetch(`${API_BASE_URL}/evaluation/run`, {
    method: "POST",
    headers: {
      "content-type": "application/json",
      ...authHeaders()
    },
    body: JSON.stringify({ cases, top_k: 5 })
  });
  return handleResponse(response);
}

export async function getEvaluationResults(): Promise<EvaluationRun[]> {
  const response = await fetch(`${API_BASE_URL}/evaluation/results`, { headers: authHeaders(), cache: "no-store" });
  return handleResponse(response);
}
