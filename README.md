# Advanced RAG Pipeline

A production-style internal AI knowledge assistant that ingests unstructured documents, retrieves source-grounded context with hybrid search, reranks the best chunks, and returns cited answers with an evaluation dashboard.

The default local mode works without API keys by using deterministic hash embeddings and extractive answer generation. For stronger semantic retrieval and natural-language synthesis, switch the environment variables to OpenAI, Ollama, SentenceTransformers, and a cross-encoder reranker.

## Features

- Upload and ingest PDF, TXT, Markdown, and DOCX files.
- Clean extracted text, split documents by headings and paragraph boundaries, and preserve page, section, chunk, upload, and source metadata.
- Store metadata in SQLite and vectors in ChromaDB.
- Retrieve with hybrid search: Chroma vector similarity plus BM25 keyword search.
- Merge candidates with configurable vector and keyword weights.
- Rerank top candidates with a heuristic reranker by default or a SentenceTransformers cross-encoder when enabled.
- Generate grounded answers with inline citations and expandable source chunks.
- Track retrieval latency, generation latency, confidence, citation coverage, low-confidence answers, top questions, and document/chunk metrics.
- Run evaluation test cases for expected source hits, keyword coverage, citation accuracy, answer similarity, and hallucination risk.
- Simple optional API-key authentication with the `x-api-key` header.
- Full-stack UI built with Next.js, TypeScript, Tailwind CSS, shadcn-style components, lucide icons, and Recharts.

## Tech Stack

**Backend:** Python, FastAPI, SQLAlchemy, SQLite, ChromaDB, LlamaIndex core node abstractions, BM25, OpenAI-compatible generation, optional SentenceTransformers and cross-encoder reranking.

**Frontend:** Next.js, TypeScript, Tailwind CSS, shadcn-style local components, Recharts.

**Infrastructure:** Docker, Docker Compose, background ingestion tasks, pytest unit tests.

## Architecture

```text
User
  |
  v
Next.js UI
  |-- document upload / delete
  |-- Q&A with citations
  |-- dashboard and evaluation runner
  |
  v
FastAPI
  |
  |-- Ingestion Service
  |     parse file -> clean text -> smart chunking -> embeddings
  |     -> ChromaDB vectors + SQLite metadata
  |
  |-- Query Pipeline
  |     query normalization
  |     -> vector retrieval
  |     -> BM25 retrieval
  |     -> weighted merge
  |     -> reranking
  |     -> context selection
  |     -> grounded generation
  |     -> citation formatting
  |
  |-- Evaluation Service
        test questions -> retrieval/source metrics -> answer metrics -> dashboard
```

## Project Structure

```text
advanced-rag-pipeline/
  backend/
    app/
      api/
      core/
      db/
      schemas/
      services/
      utils/
    tests/
    requirements.txt
    requirements-ml.txt
  frontend/
    app/
    components/
    lib/
  sample_docs/
  docker-compose.yml
```

## Setup

### Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

Optional local ML reranking and embeddings:

```bash
pip install -r requirements-ml.txt
```

### Frontend

```bash
cd frontend
npm install
cp .env.local.example .env.local
npm run dev
```

Open `http://localhost:3000`.

### Docker

```bash
docker compose up --build
```

Backend: `http://localhost:8000`  
Frontend: `http://localhost:3000`

## Environment Variables

| Variable | Default | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite:///./rag_app.db` | Metadata database. |
| `CHROMA_PATH` | `./chroma` | Persistent vector database path. |
| `UPLOAD_DIR` | `./uploads` | Uploaded source file storage. |
| `API_KEY` | empty | Optional backend API key. |
| `EMBEDDING_PROVIDER` | `hash` | `hash`, `openai`, or `sentence-transformers`. |
| `OPENAI_API_KEY` | empty | Enables OpenAI embeddings or answer generation. |
| `GENERATION_PROVIDER` | `extractive` | `extractive`, `openai`, or `ollama`. |
| `RERANKER_PROVIDER` | `heuristic` | `heuristic` or `cross-encoder`. |
| `VECTOR_WEIGHT` | `0.65` | Hybrid search vector score weight. |
| `KEYWORD_WEIGHT` | `0.35` | Hybrid search BM25 score weight. |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | Frontend API base URL. |

## API Documentation

FastAPI interactive docs are available at `http://localhost:8000/docs`.

### Documents

- `POST /documents/upload` uploads and starts ingestion.
- `GET /documents` returns uploaded documents and processing status.
- `DELETE /documents/{document_id}` removes metadata, chunks, and vectors.

### Query

- `POST /query` asks a question against the corpus.
- `GET /query/history` returns recent query logs.

Example response shape:

```json
{
  "answer": "Customers can request a refund within 30 days when they provide a valid receipt. [1]",
  "citations": [
    {
      "id": 1,
      "document_name": "refund_policy.md",
      "page_number": null,
      "section_title": "Refund Policy",
      "chunk_text": "Customers can request a refund within 30 days...",
      "score": 0.92
    }
  ],
  "confidence_score": 0.88,
  "low_confidence": false,
  "retrieval_debug": {
    "query": "What is the refund policy?",
    "rewritten_query": "What is the refund policy",
    "vector_results": [],
    "bm25_results": [],
    "merged_results": [],
    "reranked_results": [],
    "latency_ms": 1200
  }
}
```

### Evaluation and Dashboard

- `POST /evaluation/run` runs expected-source and answer-quality tests.
- `GET /evaluation/results` returns recent evaluation runs.
- `GET /dashboard/metrics` returns operational and quality metrics for charts.

## Example Evaluation Case

```json
{
  "question": "What is the refund policy?",
  "expected_source": "refund_policy.md",
  "expected_keywords": ["refund", "30 days", "receipt"],
  "expected_answer": "Customers can request a refund within 30 days with a receipt."
}
```

## Evaluation Methodology

- **Retrieval precision:** fraction of top-k retrieved chunks that match the expected source.
- **Expected source hit:** whether the expected source appears in top-k retrieval.
- **Citation accuracy:** fraction of returned citations that point to the expected source.
- **Keyword coverage:** expected keywords found in the answer or cited chunks.
- **Answer similarity:** token-normalized similarity to the expected answer.
- **Hallucination risk:** weighted inverse of citation coverage, confidence, and keyword coverage.

## Screenshots

Local QA screenshots from the current build:

- `screenshots/qa-answer.png`
- `screenshots/qa-dashboard.png`

## Example Queries

Upload `sample_docs/refund_policy.md`, then try:

- What is the refund policy?
- Are fully delivered digital services refundable?
- Who reviews refund requests?

## Resume Bullet Examples

- Built a production-style RAG pipeline using Python, FastAPI, ChromaDB, and Next.js to ingest and query unstructured documents with source-grounded citations.
- Implemented hybrid retrieval combining vector search and BM25 keyword search, followed by reranking to improve top-k document relevance.
- Designed an evaluation dashboard tracking retrieval precision, citation coverage, latency, confidence scores, and hallucination risk across test queries.

## Future Improvements

- Add user accounts and role-based access control.
- Move ingestion to Celery, RQ, or Dramatiq for durable async jobs.
- Add PostgreSQL with pgvector for unified metadata and vector storage.
- Store page-level PDF previews and citation deep links.
- Add dataset versioning and regression thresholds for CI-based RAG evaluation.
- Add streaming answer generation and conversation memory.
