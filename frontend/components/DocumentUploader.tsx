"use client";

import { useRef, useState } from "react";
import { FileUp, Loader2 } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { uploadDocument, type DocumentRecord } from "@/lib/api";
import { useToast } from "@/components/ToastProvider";

export function DocumentUploader({ onUploaded }: { onUploaded?: (document: DocumentRecord) => void }) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [uploading, setUploading] = useState(false);
  const { toast } = useToast();

  async function handleFile(file?: File) {
    if (!file) {
      return;
    }
    setUploading(true);
    try {
      const document = await uploadDocument(file);
      toast({ title: "Upload started", description: `${document.name} is being processed.`, tone: "success" });
      onUploaded?.(document);
    } catch (error) {
      toast({ title: "Upload failed", description: error instanceof Error ? error.message : "Unexpected error", tone: "error" });
    } finally {
      setUploading(false);
      if (inputRef.current) {
        inputRef.current.value = "";
      }
    }
  }

  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle>Document Upload</CardTitle>
      </CardHeader>
      <CardContent>
        <button
          type="button"
          className="flex min-h-36 w-full flex-col items-center justify-center gap-3 rounded-lg border border-dashed bg-muted/35 px-4 py-6 text-center transition-colors hover:border-primary hover:bg-muted/70"
          onClick={() => inputRef.current?.click()}
          onDragOver={(event) => event.preventDefault()}
          onDrop={(event) => {
            event.preventDefault();
            void handleFile(event.dataTransfer.files?.[0]);
          }}
        >
          {uploading ? <Loader2 className="h-8 w-8 animate-spin text-primary" /> : <FileUp className="h-8 w-8 text-primary" />}
          <span className="text-sm font-medium">{uploading ? "Processing upload" : "PDF, TXT, Markdown, or DOCX"}</span>
          <span className="text-xs text-muted-foreground">Drop a file or choose one from your computer</span>
        </button>
        <input
          ref={inputRef}
          className="hidden"
          type="file"
          accept=".pdf,.txt,.md,.markdown,.docx"
          onChange={(event) => void handleFile(event.target.files?.[0])}
        />
        <div className="mt-4 flex justify-end">
          <Button disabled={uploading} variant="outline" onClick={() => inputRef.current?.click()}>
            <FileUp className="h-4 w-4" />
            Select file
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}
