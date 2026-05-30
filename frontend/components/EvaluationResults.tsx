"use client";

import { useCallback, useEffect, useState } from "react";
import { FlaskConical, Loader2, Play } from "lucide-react";

import { useToast } from "@/components/ToastProvider";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import { getEvaluationResults, runEvaluation, type EvaluationCase, type EvaluationRun } from "@/lib/api";

const sampleCases: EvaluationCase[] = [
  {
    question: "What is the refund policy?",
    expected_source: "refund_policy.pdf",
    expected_keywords: ["refund", "30 days", "receipt"],
    expected_answer: "Customers can request a refund within 30 days with a receipt."
  }
];

export function EvaluationResults() {
  const [casesText, setCasesText] = useState(JSON.stringify(sampleCases, null, 2));
  const [runs, setRuns] = useState<EvaluationRun[]>([]);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const { toast } = useToast();

  const refreshResults = useCallback(async () => {
    setLoading(true);
    try {
      setRuns(await getEvaluationResults());
    } catch (error) {
      toast({ title: "Could not load evaluations", description: error instanceof Error ? error.message : "Unexpected error", tone: "error" });
    } finally {
      setLoading(false);
    }
  }, [toast]);

  async function handleRun() {
    setRunning(true);
    try {
      const parsed = JSON.parse(casesText) as EvaluationCase[];
      const run = await runEvaluation(parsed);
      setRuns((current) => [run, ...current]);
      toast({ title: "Evaluation complete", description: `${run.total_cases} cases processed.`, tone: "success" });
    } catch (error) {
      toast({ title: "Evaluation failed", description: error instanceof Error ? error.message : "Unexpected error", tone: "error" });
    } finally {
      setRunning(false);
    }
  }

  useEffect(() => {
    void refreshResults();
  }, [refreshResults]);

  const latest = runs[0];

  return (
    <div className="grid gap-6 xl:grid-cols-[420px_minmax(0,1fr)]">
      <Card>
        <CardHeader className="pb-3">
          <div className="flex items-center gap-2">
            <FlaskConical className="h-5 w-5 text-primary" />
            <CardTitle>Evaluation Runner</CardTitle>
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          <Textarea className="min-h-[260px] font-mono text-xs" value={casesText} onChange={(event) => setCasesText(event.target.value)} />
          <Button disabled={running} onClick={() => void handleRun()}>
            {running ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
            Run evaluation
          </Button>
        </CardContent>
      </Card>

      <Card>
        <CardHeader className="pb-3">
          <CardTitle>Evaluation Results</CardTitle>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="h-32 animate-pulse rounded-lg bg-muted" />
          ) : !latest ? (
            <div className="rounded-lg border bg-muted/35 p-4 text-sm text-muted-foreground">No evaluation runs yet.</div>
          ) : (
            <div className="space-y-4">
              <div className="grid gap-3 sm:grid-cols-4">
                <Badge variant="outline">precision {(latest.avg_precision * 100).toFixed(0)}%</Badge>
                <Badge variant="outline">source hit {(latest.source_hit_rate * 100).toFixed(0)}%</Badge>
                <Badge variant="outline">similarity {(latest.avg_answer_similarity * 100).toFixed(0)}%</Badge>
                <Badge variant="outline">risk {(latest.avg_hallucination_risk * 100).toFixed(0)}%</Badge>
              </div>
              <div className="space-y-3">
                {latest.results.map((result) => (
                  <div key={result.id} className="rounded-lg border bg-background p-4">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <p className="text-sm font-medium">{result.question}</p>
                      <Badge variant={result.expected_source_found ? "success" : "warning"}>
                        {result.expected_source_found ? "source found" : "source missing"}
                      </Badge>
                    </div>
                    <p className="mt-3 text-sm text-muted-foreground">{result.answer}</p>
                    <div className="mt-3 grid gap-2 text-xs text-muted-foreground sm:grid-cols-5">
                      <span>precision {(result.precision * 100).toFixed(0)}%</span>
                      <span>citation {(result.citation_accuracy * 100).toFixed(0)}%</span>
                      <span>keywords {(result.keyword_coverage * 100).toFixed(0)}%</span>
                      <span>similarity {(result.answer_similarity * 100).toFixed(0)}%</span>
                      <span>risk {(result.hallucination_risk * 100).toFixed(0)}%</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
