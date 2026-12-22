"use client";

import { useState } from "react";
import Link from "next/link";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ChartNoAxesCombined, Check, ChevronLeft, ChevronRight, CircleAlert, MessageSquare,
  PanelRight, Pencil, Square, Workflow,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import { ApiFailure, Loading } from "@/components/layout/states";
import { api, messageFor } from "@/lib/api/client";
import type { RunDetail, RunSummary } from "@/lib/api/types";
import { count, isActive, label, localDateLabel } from "@/lib/formatting";
import { cn } from "@/lib/utils";
import { useWorkspace } from "@/features/workspace/provider";
import { Board } from "@/features/visualization/board";
import { FindingList } from "@/features/visualization/evidence";
import { ActivityView } from "./activity-view";
import { Composer } from "./composer";
import { RunBadges } from "./run-state";
import { useActivity } from "./use-activity";
import { useSubmission } from "./submission";

const HISTORY_SIZE = 15;

export function ResearchPage({ sessionId }: { sessionId: string }) {
  const query = useQueryClient();
  const { refresh } = useWorkspace();
  const [question, setQuestion] = useState("");
  const [chosen, choose] = useState<string>();
  const [page, setPage] = useState<number | null>(null);
  const [resolves, setResolves] = useState<string>();
  const [tab, setTab] = useState("overview");
  const [narrowPanel, setNarrowPanel] = useState<"conversation" | "board">("conversation");
  const meta = useQuery({ queryKey: ["session", sessionId, "meta"], queryFn: ({ signal }) => api.session(sessionId, 1, 0, signal) });
  const total = meta.data?.total_runs ?? 0;
  const last = Math.max(0, Math.ceil(total / HISTORY_SIZE) - 1);
  const pageIndex = Math.min(page ?? last, last);
  const history = useQuery({
    queryKey: ["session", sessionId, "page", pageIndex],
    enabled: !!meta.data && total > 0,
    queryFn: ({ signal }) => api.session(sessionId, HISTORY_SIZE, pageIndex * HISTORY_SIZE, signal),
  });
  const runs = history.data?.runs ?? [];
  const selected = runs.find((run) => run.id === chosen) ?? runs.at(-1);
  const detailQuery = useQuery({
    queryKey: ["run", selected?.id ?? ""], enabled: !!selected,
    queryFn: ({ signal }) => api.run(selected!.id, signal),
    refetchInterval: (entry) => isActive(entry.state.data?.status ?? selected?.status) ? 1250 : false,
  });
  const detail = detailQuery.data;
  const activity = useActivity(selected?.id ?? "", sessionId);
  const submission = useSubmission(meta.data ? { id: sessionId, title: meta.data.title } : undefined, (run) => {
    setPage(null);
    choose(run.id);
    setTab("overview");
    setQuestion("");
    setResolves(undefined);
  });

  function showCitation(index: number) {
    setNarrowPanel("board");
    setTab("evidence");
    requestAnimationFrame(() => requestAnimationFrame(() => {
      const citation = document.getElementById("citation-" + index);
      citation?.scrollIntoView({ block: "nearest" });
      citation?.focus({ preventScroll: true });
    }));
  }

  function restate(runId: string) {
    setResolves(runId);
    setNarrowPanel("conversation");
    document.getElementById("question")?.focus();
  }

  function updateRun(summary: RunSummary) {
    query.setQueryData<RunDetail>(["run", summary.id], (existing) => existing ? { ...existing, ...summary } : undefined);
    if (summary.clarification?.resolved_at && resolves === summary.id) setResolves(undefined);
    refresh(sessionId, summary.id);
  }

  const title = meta.data?.title ?? "Conversation";
  return <section className="flex h-full min-h-0 min-w-0 flex-col">
    <header className="flex h-[59px] shrink-0 items-center justify-between gap-3 border-b border-border bg-background px-4 sm:px-6">
      <div className="flex min-w-0 items-center gap-2">
        <Link href="/" className="hidden shrink-0 text-xs text-muted-foreground hover:text-foreground sm:inline">Overview</Link>
        <ChevronRight className="hidden size-3 shrink-0 text-muted-foreground sm:inline" aria-hidden="true" />
        <h1 className="truncate text-sm font-semibold" title={title}>{title}</h1>
      </div>
      {meta.data && <RenameDialog sessionId={sessionId} title={title} />}
    </header>
    <div className="flex shrink-0 gap-2 border-b border-border px-3 py-2 min-[1120px]:hidden" aria-label="Workspace panels">
      <Button type="button" size="sm" variant={narrowPanel === "conversation" ? "secondary" : "ghost"}
        aria-pressed={narrowPanel === "conversation"} onClick={() => setNarrowPanel("conversation")}><MessageSquare />Conversation</Button>
      <Button type="button" size="sm" variant={narrowPanel === "board" ? "secondary" : "ghost"}
        aria-pressed={narrowPanel === "board"} onClick={() => setNarrowPanel("board")}><PanelRight />Research board</Button>
    </div>
    <div className="grid min-h-0 min-w-0 flex-1 min-[1120px]:grid-cols-[minmax(0,1fr)_minmax(345px,400px)] min-[1460px]:grid-cols-[minmax(0,1fr)_426px]">
      <section className={cn("min-h-0 min-w-0 flex-col min-[1120px]:flex", narrowPanel === "conversation" ? "flex" : "hidden")}
        aria-label="Research conversation">
        <div className="min-h-0 flex-1 overflow-auto">
          <div className="mx-auto max-w-[805px] space-y-5 px-4 py-5 sm:px-6 sm:py-7">
            {meta.isPending && <Loading>Loading conversation…</Loading>}
            {meta.isError && <ApiFailure error={meta.error} retry={meta.refetch} />}
            {meta.data && total === 0 && <div className="py-10">
              <MessageSquare className="mb-3 size-6 text-accent-text" />
              <h2 className="text-lg font-semibold tracking-tight">Start the conversation</h2>
              <p className="mt-1 text-sm text-muted-foreground">Submit a question to create the first research run.</p>
            </div>}
            {total > 1 && <section className="space-y-2" aria-label="Research history">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-xs font-semibold">Research history <span className="ml-1 text-muted-foreground">{count(total)}</span></h2>
                <div className="flex items-center gap-0.5">
                  <Button variant="ghost" size="sm" type="button" disabled={pageIndex === 0} onClick={() => setPage(pageIndex - 1)}><ChevronLeft />Older</Button>
                  <span className="px-1 text-[10px] tabular-nums text-muted-foreground">{pageIndex + 1} / {last + 1}</span>
                  <Button variant="ghost" size="sm" type="button" disabled={pageIndex >= last} onClick={() => setPage(pageIndex + 1)}>Newer<ChevronRight /></Button>
                </div>
              </div>
              <ul className="grid gap-1.5">
                {runs.map((run) => <HistoryRow key={run.id} run={run} selected={selected?.id === run.id} select={() => {
                  choose(run.id);
                  setTab("overview");
                }} />)}
              </ul>
            </section>}
            {total > 0 && history.isPending && <Loading>Loading research history…</Loading>}
            {history.isError && <ApiFailure error={history.error} retry={history.refetch} />}
            {selected && <div className="space-y-4">
              <div role="group" aria-label="Selected research question" className="rounded-xl border border-primary/20 bg-primary/[0.055] p-4">
                <div className="mb-2 flex items-center justify-between gap-2">
                  <p className="text-[11px] font-medium text-accent-text">Research question</p>
                  <time dateTime={selected.created_at} className="text-[10px] text-muted-foreground">{localDateLabel(selected.created_at)}</time>
                </div>
                <p className="whitespace-pre-wrap wrap-anywhere text-sm font-medium leading-relaxed">{selected.question}</p>
              </div>
              {detailQuery.isPending && <Loading>Loading research result…</Loading>}
              {detailQuery.isError && <ApiFailure error={detailQuery.error} retry={detailQuery.refetch} />}
              {detail && <RunResult key={detail.id} detail={detail} activity={activity} restate={restate}
                showCitation={showCitation} updated={updateRun} />}
            </div>}
          </div>
        </div>
        {meta.data && <div className="shrink-0 border-t border-border bg-background px-4 py-3 sm:px-6">
          <div className="mx-auto max-w-[805px]">
            <Composer value={question} change={setQuestion} submission={submission} resolves={resolves} clearResolution={() => setResolves(undefined)} />
          </div>
        </div>}
      </section>
      <aside className={cn("min-h-0 min-w-0 overflow-auto bg-panel min-[1120px]:block min-[1120px]:border-l",
        narrowPanel === "board" ? "block" : "hidden")} aria-label="Contextual visualization">
        <Board key={selected?.id ?? "empty"} detail={detail} tab={tab} changeTab={setTab}
          events={activity.events} connection={activity.connection} reconnect={activity.reconnect} showCitation={showCitation} />
      </aside>
    </div>
  </section>;
}

function HistoryRow({ run, selected, select }: { run: RunSummary; selected: boolean; select: () => void }) {
  return <li className="min-w-0">
    <button type="button" aria-pressed={selected} onClick={select}
      className={cn("flex w-full min-w-0 cursor-pointer items-center gap-2 rounded-lg border px-2.5 py-2 text-left hover:bg-surface-raised",
        selected ? "border-primary/35 bg-primary/[0.055]" : "border-border bg-surface")}>
      <Workflow className="size-3.5 shrink-0 text-muted-foreground" aria-hidden="true" />
      <span className="min-w-0 flex-1 truncate text-xs" title={run.question}>{run.question}</span>
      <RunBadges run={run} compact />
    </button>
  </li>;
}

function RunResult({ detail, activity, restate, updated, showCitation }: {
  detail: RunDetail; activity: ReturnType<typeof useActivity>; restate: (runId: string) => void;
  updated: (run: RunSummary) => void; showCitation: (number: number) => void;
}) {
  const [action, setAction] = useState("");
  const [error, setError] = useState("");
  const active = isActive(detail.status);
  const unresolved = detail.clarification && !detail.clarification.resolved_at ? detail.clarification : undefined;
  const report = detail.result;
  async function perform(name: string, send: (id: string) => Promise<RunSummary>) {
    if (action) return;
    setAction(name);
    setError("");
    try {
      updated(await send(detail.id));
    } catch (cause) {
      setError(messageFor(cause));
    } finally {
      setAction("");
    }
  }

  return <article aria-label="Research result" className="space-y-4">
    <header className="flex flex-wrap items-start justify-between gap-3">
      <div className="flex min-w-0 items-start gap-2.5">
        <span className="grid size-8 shrink-0 place-items-center rounded-lg bg-primary/13 text-accent-text"><ChartNoAxesCombined className="size-4" /></span>
        <div>
          <h2 className="mb-1 text-sm font-semibold">Research result</h2>
          <div aria-live="polite"><RunBadges run={detail} goalSatisfied={report?.goal_satisfied} /></div>
        </div>
      </div>
      <div className="flex flex-wrap gap-1.5">
        {active && detail.status !== "cancellation_requested" && <Button variant="danger" size="sm" type="button"
          disabled={Boolean(action)} onClick={() => void perform("cancel", api.cancel)}><Square />Stop research</Button>}
        {detail.review_state === "unread" && <Button variant="outline" size="sm" type="button"
          disabled={Boolean(action)} onClick={() => void perform("read", api.read)}><Check />Mark as read</Button>}
      </div>
    </header>
    {error && <p role="alert" className="text-xs text-danger">{error}</p>}
    {detail.status === "cancellation_requested" && <p className="rounded-lg border border-warning/25 bg-warning/5 p-3 text-sm text-warning" role="status">
      {detail.operation_in_flight ? "Cancellation requested. Waiting for in-flight work to finish." : "Cancellation requested. Waiting for the run to stop."}
    </p>}
    {detail.status === "failed" && <p role="status" className="text-sm text-danger">Research stopped with an error. Available findings are shown below.</p>}
    {detail.status === "interrupted" && <p className="text-sm text-warning">Research was interrupted. Saved findings are shown when available.</p>}
    {detail.status === "cancelled" && <p className="text-sm text-muted-foreground">Research was cancelled. Completed observations are retained when available.</p>}
    {unresolved && <section aria-label="Clarification request" className="rounded-xl border border-warning/30 bg-warning/[0.055] p-4">
      <h3 className="mb-2 flex items-center gap-1.5 text-xs font-semibold text-warning"><CircleAlert className="size-3.5" />Clarification requested</h3>
      <p className="wrap-anywhere text-sm leading-relaxed">{unresolved.request}</p>
      <div className="mt-3 flex flex-wrap gap-2">
        <Button variant="outline" type="button" size="sm" onClick={() => restate(detail.id)}>Restate research question</Button>
        <Button variant="ghost" type="button" size="sm" disabled={Boolean(action)} onClick={() => void perform("dismiss", api.dismiss)}>Dismiss clarification</Button>
      </div>
    </section>}
    {detail.clarification?.resolved_at && <p className="text-xs text-muted-foreground">
      Clarification {detail.clarification.resolution === "restated" ? "resolved with a new question" : "dismissed"}.
    </p>}
    {report && <section className="space-y-3">
      {report.supported_findings.length > 0
        ? <p className="wrap-anywhere text-sm leading-relaxed text-foreground">{report.executive_summary}</p>
        : <div className="rounded-lg border border-warning/25 bg-warning/5 p-3">
          <h3 className="text-xs font-semibold text-warning">No supported findings</h3>
          <p className="mt-1 wrap-anywhere text-sm leading-relaxed text-muted-foreground">{report.executive_summary}</p>
        </div>}
      {!!report.supported_findings.length && <><h3 className="text-xs font-semibold">Supported findings</h3>
        <FindingList items={report.supported_findings} showCitations={showCitation} /></>}
    </section>}
    {!active && detail.stop_reason && detail.stop_reason !== "goal_satisfied" &&
      <p className="text-xs leading-relaxed text-muted-foreground">{report?.stop_explanation || label(detail.stop_reason)}</p>}
    {!active && !detail.report_available && <p className="text-xs text-muted-foreground">No report is available for this run.</p>}
    {detail.error_code === "storage_failed" && <p className="text-xs text-warning">The local API could not publish all research artifacts.</p>}
    {active && <section aria-label="Live research activity" className="space-y-2 rounded-xl border border-border bg-panel p-3">
      <h3 className="text-xs font-semibold">Research activity</h3>
      <ActivityView compact {...activity} />
    </section>}
  </article>;
}

function RenameDialog({ sessionId, title }: { sessionId: string; title: string }) {
  const { refresh } = useWorkspace();
  const [open, setOpen] = useState(false);
  const [value, setValue] = useState(title);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  return <Dialog open={open} onOpenChange={(next) => {
    if (next) {
      setValue(title);
      setError("");
    }
    setOpen(next);
  }}>
    <DialogTrigger asChild><Button variant="ghost" size="sm" type="button" aria-label="Rename conversation"><Pencil /><span className="hidden sm:inline">Rename</span></Button></DialogTrigger>
    <DialogContent>
      <DialogTitle className="pr-8 text-lg font-semibold">Rename conversation</DialogTitle>
      <DialogDescription className="mt-1 text-xs text-muted-foreground">The title appears in your conversation sidebar.</DialogDescription>
      <form className="mt-4" onSubmit={async (event) => {
        event.preventDefault();
        if (saving || !value.trim()) return;
        setSaving(true);
        setError("");
        try {
          await api.rename(sessionId, value.trim());
          refresh(sessionId);
          setOpen(false);
        } catch (cause) {
          setError(messageFor(cause));
        } finally {
          setSaving(false);
        }
      }}>
        <label htmlFor="conversation-title" className="text-xs font-medium">Conversation title</label>
        <input id="conversation-title" maxLength={160} value={value} onChange={(event) => setValue(event.currentTarget.value)}
          className="mt-2 block h-10 w-full rounded-lg border border-border bg-background px-3 text-sm" />
        {error && <p role="alert" className="mt-2 text-xs text-danger">{error}</p>}
        <Button className="mt-4" type="submit" disabled={saving || !value.trim()}>{saving ? "Saving…" : "Save title"}</Button>
      </form>
    </DialogContent>
  </Dialog>;
}
