"use client";

import type { ReactNode } from "react";
import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useInfiniteQuery, useQuery } from "@tanstack/react-query";
import { Activity, ChartNoAxesCombined, LayoutGrid, MessageSquare, PanelLeft, Plus, Settings2 } from "lucide-react";
import { Dialog, DialogContent, DialogDescription, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { ApiFailure, Loading } from "./states";
import { api } from "@/lib/api/client";
import { useWorkspace } from "@/features/workspace/provider";
import { executionLabel, isActive } from "@/lib/formatting";
import { cn } from "@/lib/utils";
import type { SessionFilter } from "@/lib/api/types";

const filterLabels: Record<SessionFilter, string> = { all: "All conversations", sufficient: "Sufficient", needs_review: "Needs review" };

function Sidebar({ close }: { close?: () => void }) {
  const pathname = usePathname();
  const { filter, setFilter } = useWorkspace();
  const page = useInfiniteQuery({
    queryKey: ["sessions", filter], initialPageParam: 0,
    queryFn: ({ pageParam, signal }) => api.sessions(filter, 25, pageParam, signal),
    getNextPageParam: (response) => response.sessions.length && response.offset + response.sessions.length < response.total
      ? response.offset + response.sessions.length : undefined,
  });
  const health = useQuery({
    queryKey: ["health"], queryFn: ({ signal }) => api.health(signal), refetchInterval: 20_000,
  });
  const entries = [...new Map(page.data?.pages.flatMap((group) => group.sessions).map((row) => [row.id, row])).values()];
  const overview = pathname === "/";
  const settings = pathname === "/settings";
  const navClass = "flex min-h-9 items-center gap-2.5 rounded-lg px-2.5 text-[13px] font-medium transition-colors hover:bg-surface-raised";
  return <nav aria-label="Workspace" className="flex h-full min-h-0 flex-col overflow-hidden bg-sidebar">
    <Link href="/" onClick={close} className="m-4 mb-6 flex min-w-0 items-center gap-2.5 rounded-lg px-0.5">
      <span className="grid size-8 shrink-0 place-items-center rounded-[9px] border border-primary/25 bg-primary/13 text-primary">
        <ChartNoAxesCombined className="size-[17px]" strokeWidth={2.25} aria-hidden="true" />
      </span>
      <span className="text-[16px] font-semibold tracking-[-0.045em]">AlphaScope</span>
    </Link>
    <div className="space-y-1 px-3">
      <Link href="/" onClick={close} aria-current={overview ? "page" : undefined}
        className={cn(navClass, overview ? "bg-surface-raised text-foreground" : "text-muted-foreground")}>
        <LayoutGrid className="size-4" aria-hidden="true" />Overview
      </Link>
      <Link href="/#question" onClick={() => {
        close?.();
        if (overview) window.requestAnimationFrame(() => document.getElementById("question")?.focus());
      }} className={cn(navClass, "text-accent-text")}>
        <Plus className="size-4" aria-hidden="true" />New research
      </Link>
    </div>
    <div className="mt-7 flex min-h-0 flex-1 flex-col">
      <div className="mb-2 flex items-center justify-between gap-1 px-4">
        <h2 className="text-[10px] font-semibold uppercase tracking-[0.13em] text-muted-foreground">Conversations</h2>
        {filter !== "all" && <button type="button" onClick={() => setFilter("all")} title="Clear conversation filter"
          className="shrink-0 cursor-pointer rounded-md border border-primary/25 bg-primary/10 px-1.5 py-0.5 text-[10px] font-medium text-accent-text">
          {filterLabels[filter]} <span aria-hidden="true">×</span>
        </button>}
      </div>
      <div className="min-h-0 flex-1 overflow-y-auto px-3 pb-3">
        {page.isPending && <div className="px-1 py-2"><Loading>Loading conversations…</Loading></div>}
        {page.isError && <ApiFailure error={page.error} retry={page.refetch} />}
        {!page.isPending && !page.isError && !entries.length &&
          <p className="px-1.5 py-2 text-xs leading-relaxed text-muted-foreground">
            {filter === "all" ? "Your conversations will appear here." : "No conversations match this filter."}
          </p>}
        <ul className="space-y-0.5">
          {entries.map((entry) => {
            const href = "/research/" + entry.id;
            const selected = pathname === href;
            return <li key={entry.id} className="min-w-0">
              <Link href={href} onClick={close} aria-current={selected ? "page" : undefined}
                className={cn("flex min-h-12 min-w-0 items-center gap-2 rounded-lg px-2 py-1.5 transition-colors hover:bg-surface-raised", selected && "bg-surface-raised")}>
                <MessageSquare className={cn("size-3.5 shrink-0 text-muted-foreground", selected && "text-accent-text")} aria-hidden="true" />
                <span className="min-w-0 flex-1">
                  <span className="block truncate text-[12px] font-medium" title={entry.title}>{entry.title}</span>
                  <span className="block truncate text-[10px] text-muted-foreground">
                    {entry.awaiting_input ? "Clarification needed" : executionLabel(entry.latest_run_status)}
                    {entry.unread_results && " · Unread"}
                  </span>
                </span>
                {(entry.unread_results || entry.awaiting_input || isActive(entry.latest_run_status)) &&
                  <span className={cn("size-1.5 shrink-0 rounded-full", entry.awaiting_input ? "bg-warning" : "bg-primary")} aria-hidden="true" />}
              </Link>
            </li>;
          })}
        </ul>
        {page.hasNextPage && <Button variant="ghost" size="sm" type="button" className="mt-2 w-full"
          disabled={page.isFetchingNextPage} onClick={() => void page.fetchNextPage()}>Load more conversations</Button>}
      </div>
    </div>
    <div className="border-t border-border px-3 py-3">
      <Link href="/settings" aria-current={settings ? "page" : undefined} onClick={close}
        className={cn(navClass, settings ? "bg-surface-raised text-foreground" : "text-muted-foreground")}>
        <Settings2 className="size-4" aria-hidden="true" />Settings
      </Link>
      <div className="mt-2 flex items-center gap-2 px-2.5 text-[10px] text-muted-foreground" role="status">
        <Activity className={cn("size-3", health.isError ? "text-warning" : health.data ? "text-success" : "")} aria-hidden="true" />
        {health.isError ? "Local API unavailable" : health.data ? "Local API connected" : "Checking local API"}
      </div>
    </div>
  </nav>;
}

export function Shell({ children }: { children: ReactNode }) {
  const [menu, setMenu] = useState(false);
  return <div className="flex h-dvh min-h-0 overflow-hidden">
    <a href="#main-content" className="sr-only z-50 focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:rounded-lg focus:bg-surface focus:p-3">Skip to main content</a>
    <aside className="hidden w-[228px] shrink-0 border-r border-border md:block"><Sidebar /></aside>
    <div className="flex min-w-0 flex-1 flex-col">
      <div className="flex h-12 shrink-0 items-center gap-2 border-b border-border px-3 md:hidden">
        <Dialog open={menu} onOpenChange={setMenu}>
          <DialogTrigger asChild><Button size="icon" variant="ghost" aria-label="Open workspace navigation"><PanelLeft /></Button></DialogTrigger>
          <DialogContent className="top-0 left-0 h-dvh max-h-dvh w-[min(82vw,280px)] translate-x-0 translate-y-0 rounded-none border-y-0 border-l-0 p-0">
            <DialogTitle className="sr-only">Workspace navigation</DialogTitle>
            <DialogDescription className="sr-only">Open the overview, conversation history, or Settings.</DialogDescription>
            <Sidebar close={() => setMenu(false)} />
          </DialogContent>
        </Dialog>
        <span className="text-sm font-semibold">AlphaScope</span>
      </div>
      <main id="main-content" className="min-h-0 min-w-0 flex-1 overflow-auto">{children}</main>
    </div>
  </div>;
}
