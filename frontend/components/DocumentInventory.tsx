"use client";

import { RefreshCcw, Trash2 } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { type DocumentRecord } from "@/lib/api";

function statusVariant(status: DocumentRecord["status"]) {
  if (status === "ready") {
    return "success" as const;
  }
  if (status === "failed") {
    return "destructive" as const;
  }
  return "warning" as const;
}

export function DocumentInventory({
  documents,
  loading,
  onRefresh,
  onDelete
}: {
  documents: DocumentRecord[];
  loading?: boolean;
  onRefresh?: () => void;
  onDelete?: (documentId: string) => void;
}) {
  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between gap-3 pb-3">
        <CardTitle>Knowledge Base</CardTitle>
        {onRefresh ? (
          <Button aria-label="Refresh documents" size="icon" variant="outline" onClick={onRefresh}>
            <RefreshCcw className="h-4 w-4" />
          </Button>
        ) : null}
      </CardHeader>
      <CardContent>
        {loading ? (
          <div className="space-y-3">
            {[0, 1, 2].map((item) => (
              <div key={item} className="h-16 animate-pulse rounded-lg bg-muted" />
            ))}
          </div>
        ) : documents.length === 0 ? (
          <div className="rounded-lg border bg-muted/35 p-4 text-sm text-muted-foreground">No documents uploaded yet.</div>
        ) : (
          <div className="space-y-3">
            {documents.map((document) => (
              <div key={document.id} className="rounded-lg border bg-background p-3">
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium">{document.name}</p>
                    <p className="mt-1 text-xs text-muted-foreground">
                      {document.chunk_count} chunks · {new Date(document.uploaded_at).toLocaleDateString()}
                    </p>
                    {document.error_message ? <p className="mt-2 text-xs text-destructive">{document.error_message}</p> : null}
                  </div>
                  <div className="flex shrink-0 items-center gap-2">
                    <Badge variant={statusVariant(document.status)}>{document.status}</Badge>
                    {onDelete ? (
                      <Button aria-label={`Delete ${document.name}`} size="icon" variant="ghost" onClick={() => onDelete(document.id)}>
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    ) : null}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
