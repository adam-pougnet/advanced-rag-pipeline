"use client";

import { useState } from "react";
import { ChevronDown, FileText } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { type Citation } from "@/lib/api";
import { cn } from "@/lib/utils";

export function CitationPanel({ citations }: { citations: Citation[] }) {
  const [open, setOpen] = useState<Record<number, boolean>>({});

  if (!citations.length) {
    return <div className="rounded-lg border bg-muted/35 p-4 text-sm text-muted-foreground">No source citations returned.</div>;
  }

  return (
    <div className="space-y-3">
      {citations.map((citation) => (
        <div key={citation.id} className="rounded-lg border bg-background">
          <button
            type="button"
            className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left"
            onClick={() => setOpen((current) => ({ ...current, [citation.id]: !current[citation.id] }))}
          >
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <Badge variant="secondary">[{citation.id}]</Badge>
                <span className="truncate text-sm font-medium">{citation.document_name}</span>
              </div>
              <p className="mt-1 text-xs text-muted-foreground">
                page {citation.page_number ?? "n/a"} · {citation.section_title || "Untitled"} · {(citation.score * 100).toFixed(0)}%
              </p>
            </div>
            <ChevronDown className={cn("h-4 w-4 shrink-0 transition-transform", open[citation.id] && "rotate-180")} />
          </button>
          {open[citation.id] ? (
            <div className="border-t px-4 py-3">
              <div className="mb-2 flex items-center gap-2 text-xs font-medium text-muted-foreground">
                <FileText className="h-3.5 w-3.5" />
                Source chunk
              </div>
              <p className="max-h-64 overflow-auto whitespace-pre-wrap text-sm leading-6">{citation.chunk_text}</p>
            </div>
          ) : null}
        </div>
      ))}
    </div>
  );
}
