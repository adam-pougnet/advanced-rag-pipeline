"use client";

import { createContext, useCallback, useContext, useMemo, useState } from "react";
import { CheckCircle2, Info, X } from "lucide-react";

import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

type Toast = {
  id: string;
  title: string;
  description?: string;
  tone?: "default" | "success" | "error";
};

type ToastContextValue = {
  toast: (toast: Omit<Toast, "id">) => void;
};

const ToastContext = createContext<ToastContextValue | null>(null);

export function ToastProvider({ children }: { children: React.ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([]);

  const toast = useCallback((toastInput: Omit<Toast, "id">) => {
    const id = crypto.randomUUID();
    setToasts((current) => [...current, { ...toastInput, id }]);
    window.setTimeout(() => {
      setToasts((current) => current.filter((item) => item.id !== id));
    }, 4200);
  }, []);

  const value = useMemo(() => ({ toast }), [toast]);

  return (
    <ToastContext.Provider value={value}>
      {children}
      <div className="fixed bottom-4 right-4 z-50 flex w-[min(380px,calc(100vw-2rem))] flex-col gap-2">
        {toasts.map((item) => (
          <div
            key={item.id}
            className={cn(
              "rounded-lg border bg-card p-4 text-sm shadow-panel",
              item.tone === "success" && "border-accent/50",
              item.tone === "error" && "border-destructive/50"
            )}
          >
            <div className="flex items-start gap-3">
              {item.tone === "success" ? (
                <CheckCircle2 className="mt-0.5 h-4 w-4 text-accent" />
              ) : (
                <Info className="mt-0.5 h-4 w-4 text-primary" />
              )}
              <div className="min-w-0 flex-1">
                <p className="font-medium">{item.title}</p>
                {item.description ? <p className="mt-1 text-muted-foreground">{item.description}</p> : null}
              </div>
              <Button
                aria-label="Dismiss"
                size="icon"
                variant="ghost"
                className="h-7 w-7"
                onClick={() => setToasts((current) => current.filter((toastItem) => toastItem.id !== item.id))}
              >
                <X className="h-4 w-4" />
              </Button>
            </div>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast() {
  const context = useContext(ToastContext);
  if (!context) {
    throw new Error("useToast must be used within ToastProvider");
  }
  return context;
}
