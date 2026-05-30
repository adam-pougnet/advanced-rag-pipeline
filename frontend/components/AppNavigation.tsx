"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { BarChart3, Database, MessageSquareText } from "lucide-react";

import { Button } from "@/components/ui/button";
import { ThemeToggle } from "@/components/ThemeToggle";
import { cn } from "@/lib/utils";

const links = [
  { href: "/", label: "Q&A", icon: MessageSquareText },
  { href: "/documents", label: "Documents", icon: Database },
  { href: "/dashboard", label: "Dashboard", icon: BarChart3 }
];

export function AppNavigation() {
  const pathname = usePathname();

  return (
    <header className="sticky top-0 z-40 border-b bg-background/92 backdrop-blur">
      <div className="mx-auto flex max-w-7xl items-center justify-between gap-3 px-4 py-3 sm:px-6 lg:px-8">
        <Link href="/" className="min-w-0">
          <div className="text-sm font-semibold tracking-normal sm:text-base">KnowledgeOps RAG</div>
          <div className="text-xs text-muted-foreground">Grounded answers with measurable retrieval quality</div>
        </Link>
        <nav className="flex items-center gap-2">
          <div className="hidden items-center gap-1 rounded-lg border bg-card p-1 shadow-sm sm:flex">
            {links.map((link) => {
              const Icon = link.icon;
              const active = pathname === link.href;
              return (
                <Button
                  asChild
                  key={link.href}
                  size="sm"
                  variant="ghost"
                  className={cn(active && "bg-muted text-foreground")}
                >
                  <Link href={link.href}>
                    <Icon className="h-4 w-4" />
                    {link.label}
                  </Link>
                </Button>
              );
            })}
          </div>
          <ThemeToggle />
        </nav>
      </div>
      <div className="flex border-t bg-card sm:hidden">
        {links.map((link) => {
          const Icon = link.icon;
          const active = pathname === link.href;
          return (
            <Link
              key={link.href}
              href={link.href}
              className={cn(
                "flex flex-1 items-center justify-center gap-2 px-2 py-2 text-xs text-muted-foreground",
                active && "bg-muted text-foreground"
              )}
            >
              <Icon className="h-4 w-4" />
              {link.label}
            </Link>
          );
        })}
      </div>
    </header>
  );
}
