"use client";

import { useCallback, useEffect, useState } from "react";

import { DocumentInventory } from "@/components/DocumentInventory";
import { DocumentUploader } from "@/components/DocumentUploader";
import { useToast } from "@/components/ToastProvider";
import { deleteDocument, listDocuments, type DocumentRecord } from "@/lib/api";

export default function DocumentsPage() {
  const [documents, setDocuments] = useState<DocumentRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const { toast } = useToast();

  const refreshDocuments = useCallback(async () => {
    setLoading(true);
    try {
      setDocuments(await listDocuments());
    } catch (error) {
      toast({ title: "Could not load documents", description: error instanceof Error ? error.message : "Unexpected error", tone: "error" });
    } finally {
      setLoading(false);
    }
  }, [toast]);

  async function handleDelete(documentId: string) {
    try {
      await deleteDocument(documentId);
      setDocuments((current) => current.filter((document) => document.id !== documentId));
      toast({ title: "Document deleted", tone: "success" });
    } catch (error) {
      toast({ title: "Delete failed", description: error instanceof Error ? error.message : "Unexpected error", tone: "error" });
    }
  }

  useEffect(() => {
    void refreshDocuments();
  }, [refreshDocuments]);

  return (
    <div className="grid gap-6 lg:grid-cols-[380px_minmax(0,1fr)]">
      <DocumentUploader
        onUploaded={(document) => {
          setDocuments((current) => [document, ...current]);
          window.setTimeout(() => void refreshDocuments(), 1800);
        }}
      />
      <DocumentInventory
        documents={documents}
        loading={loading}
        onRefresh={() => void refreshDocuments()}
        onDelete={(documentId) => void handleDelete(documentId)}
      />
    </div>
  );
}
