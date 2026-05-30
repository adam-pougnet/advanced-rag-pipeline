"use client";

import { useState } from "react";
import { SlidersHorizontal } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { type RetrievalDebug, type RetrievalResult } from "@/lib/api";

function ResultRow({ result }: { result: RetrievalResult }) {
  return (
    <div className="rounded-lg border bg-background p-3">
      <div className="flex flex-wrap items-center gap-2">
        <Badge variant="outline">{(result.final_score * 100).toFixed(0)}%</Badge>
        <span className="min-w-0 truncate text-sm font-medium">{result.document_name}</span>
        <span className="text-xs text-muted-foreground">page {result.page_number ?? "n/a"}</span>
      </div>
      <p className="mt-2 line-clamp-3 text-sm text-muted-foreground">{result.chunk_text}</p>
      <div className="mt-2 flex flex-wrap gap-2 text-xs text-muted-foreground">
        <span>vector {(result.vector_score * 100).toFixed(0)}%</span>
        <span>keyword {(result.keyword_score * 100).toFixed(0)}%</span>
        {result.rerank_score ? <span>rerank {(result.rerank_score * 100).toFixed(0)}%</span> : null}
      </div>
    </div>
  );
}

export function RetrievalDebugPanel({ debug }: { debug?: RetrievalDebug | null }) {
  const [open, setOpen] = useState(false);

  if (!debug) {
    return null;
  }

  return (
    <div className="rounded-lg border bg-card">
      <div className="flex items-center justify-between gap-3 px-4 py-3">
        <div>
          <div className="flex items-center gap-2 text-sm font-medium">
            <SlidersHorizontal className="h-4 w-4" />
            Retrieval Details
          </div>
          <p className="text-xs text-muted-foreground">{debug.latency_ms} ms · rewritten query: {debug.rewritten_query}</p>
        </div>
        <Button size="sm" variant="outline" onClick={() => setOpen((value) => !value)}>
          {open ? "Hide" : "Show"}
        </Button>
      </div>
      {open ? (
        <div className="grid gap-3 border-t p-4 lg:grid-cols-3">
          <section className="space-y-2">
            <h4 className="text-sm font-semibold">Vector</h4>
            {debug.vector_results.slice(0, 4).map((result) => <ResultRow key={result.chunk_id} result={result} />)}
          </section>
          <section className="space-y-2">
            <h4 className="text-sm font-semibold">BM25</h4>
            {debug.bm25_results.slice(0, 4).map((result) => <ResultRow key={result.chunk_id} result={result} />)}
          </section>
          <section className="space-y-2">
            <h4 className="text-sm font-semibold">Reranked</h4>
            {debug.reranked_results.slice(0, 4).map((result) => <ResultRow key={result.chunk_id} result={result} />)}
          </section>
        </div>
      ) : null}
    </div>
  );
}
