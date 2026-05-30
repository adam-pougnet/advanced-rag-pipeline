"use client";

import { useCallback, useEffect, useState } from "react";
import { AlertTriangle, Bot, Loader2, Send, Sparkles } from "lucide-react";

import { CitationPanel } from "@/components/CitationPanel";
import { DocumentInventory } from "@/components/DocumentInventory";
import { DocumentUploader } from "@/components/DocumentUploader";
import { RetrievalDebugPanel } from "@/components/RetrievalDebugPanel";
import { useToast } from "@/components/ToastProvider";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { Textarea } from "@/components/ui/textarea";
import { askQuestion, listDocuments, type DocumentRecord, type QueryResponse } from "@/lib/api";

export function ChatInterface() {
  const [documents, setDocuments] = useState<DocumentRecord[]>([]);
  const [documentsLoading, setDocumentsLoading] = useState(true);
  const [question, setQuestion] = useState("");
  const [response, setResponse] = useState<QueryResponse | null>(null);
  const [answering, setAnswering] = useState(false);
  const { toast } = useToast();

  const refreshDocuments = useCallback(async () => {
    setDocumentsLoading(true);
    try {
      setDocuments(await listDocuments());
    } catch (error) {
      toast({ title: "Could not load documents", description: error instanceof Error ? error.message : "Unexpected error", tone: "error" });
    } finally {
      setDocumentsLoading(false);
    }
  }, [toast]);

  useEffect(() => {
    void refreshDocuments();
  }, [refreshDocuments]);

  async function submitQuestion() {
    const trimmed = question.trim();
    if (!trimmed) {
      return;
    }
    setAnswering(true);
    setResponse(null);
    try {
      setResponse(await askQuestion(trimmed));
    } catch (error) {
      toast({ title: "Query failed", description: error instanceof Error ? error.message : "Unexpected error", tone: "error" });
    } finally {
      setAnswering(false);
    }
  }

  const readyDocuments = documents.filter((document) => document.status === "ready").length;

  return (
    <div className="grid gap-6 lg:grid-cols-[360px_minmax(0,1fr)]">
      <aside className="space-y-6">
        <DocumentUploader
          onUploaded={(document) => {
            setDocuments((current) => [document, ...current]);
            window.setTimeout(() => void refreshDocuments(), 1800);
          }}
        />
        <DocumentInventory documents={documents} loading={documentsLoading} onRefresh={() => void refreshDocuments()} />
      </aside>

      <section className="space-y-6">
        <Card>
          <CardHeader className="flex flex-row items-start justify-between gap-3 pb-3">
            <div>
              <CardTitle>Ask Documents</CardTitle>
              <p className="mt-1 text-sm text-muted-foreground">{readyDocuments} ready documents · {documents.length} total uploaded</p>
            </div>
            <Badge variant={readyDocuments ? "success" : "outline"}>{readyDocuments ? "Ready" : "No corpus"}</Badge>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              <Textarea
                value={question}
                onChange={(event) => setQuestion(event.target.value)}
                placeholder="Ask about policies, onboarding, support procedures, product specs..."
                onKeyDown={(event) => {
                  if (event.key === "Enter" && (event.metaKey || event.ctrlKey)) {
                    void submitQuestion();
                  }
                }}
              />
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-2 text-xs text-muted-foreground">
                  <Sparkles className="h-3.5 w-3.5" />
                  Hybrid search · reranking · cited generation
                </div>
                <Button disabled={answering || !question.trim()} onClick={() => void submitQuestion()}>
                  {answering ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
                  Ask
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>

        {answering ? (
          <Card>
            <CardContent className="space-y-4 p-5">
              <Skeleton className="h-4 w-32" />
              <Skeleton className="h-4 w-full" />
              <Skeleton className="h-4 w-5/6" />
              <Skeleton className="h-24 w-full" />
            </CardContent>
          </Card>
        ) : null}

        {response ? (
          <>
            <Card>
              <CardHeader className="flex flex-row items-start justify-between gap-3 pb-3">
                <div className="flex items-center gap-2">
                  <Bot className="h-5 w-5 text-primary" />
                  <CardTitle>Answer</CardTitle>
                </div>
                <div className="flex flex-wrap items-center justify-end gap-2">
                  {response.low_confidence ? (
                    <Badge variant="warning">
                      <AlertTriangle className="mr-1 h-3 w-3" />
                      Low confidence
                    </Badge>
                  ) : null}
                  <Badge variant="outline">{(response.confidence_score * 100).toFixed(0)}% confidence</Badge>
                </div>
              </CardHeader>
              <CardContent>
                <p className="whitespace-pre-wrap text-sm leading-7 sm:text-base">{response.answer}</p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-3">
                <CardTitle>Citations</CardTitle>
              </CardHeader>
              <CardContent>
                <CitationPanel citations={response.citations} />
              </CardContent>
            </Card>

            <RetrievalDebugPanel debug={response.retrieval_debug} />
          </>
        ) : null}
      </section>
    </div>
  );
}
