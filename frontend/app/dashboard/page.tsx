"use client";

import { useCallback, useEffect, useState } from "react";
import { RefreshCcw } from "lucide-react";

import { DashboardCards } from "@/components/DashboardCards";
import { EvaluationResults } from "@/components/EvaluationResults";
import { useToast } from "@/components/ToastProvider";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { getDashboardMetrics, type DashboardMetrics } from "@/lib/api";

export default function DashboardPage() {
  const [metrics, setMetrics] = useState<DashboardMetrics | null>(null);
  const [loading, setLoading] = useState(true);
  const { toast } = useToast();

  const refreshMetrics = useCallback(async () => {
    setLoading(true);
    try {
      setMetrics(await getDashboardMetrics());
    } catch (error) {
      toast({ title: "Could not load dashboard", description: error instanceof Error ? error.message : "Unexpected error", tone: "error" });
    } finally {
      setLoading(false);
    }
  }, [toast]);

  useEffect(() => {
    void refreshMetrics();
  }, [refreshMetrics]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-normal">RAG Evaluation Dashboard</h1>
          <p className="mt-1 text-sm text-muted-foreground">Retrieval, latency, citation, and answer quality metrics</p>
        </div>
        <Button variant="outline" onClick={() => void refreshMetrics()}>
          <RefreshCcw className="h-4 w-4" />
          Refresh
        </Button>
      </div>

      {loading || !metrics ? (
        <Card>
          <CardContent className="space-y-4 p-5">
            <div className="h-8 w-48 animate-pulse rounded-md bg-muted" />
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-6">
              {[0, 1, 2, 3, 4, 5].map((item) => (
                <div key={item} className="h-28 animate-pulse rounded-lg bg-muted" />
              ))}
            </div>
            <div className="h-72 animate-pulse rounded-lg bg-muted" />
          </CardContent>
        </Card>
      ) : (
        <DashboardCards metrics={metrics} />
      )}

      <EvaluationResults />
    </div>
  );
}
