"use client";

import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from "react";
import { QueryClient, QueryClientProvider, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api/client";
import type { ExecutionStatus, RunSummary, SessionFilter } from "@/lib/api/types";
import { isActive } from "@/lib/formatting";

type ActiveRun = { id: string; sessionId: string; title: string; status: ExecutionStatus };

export async function findActiveSession(signal?: AbortSignal) {
  let offset = 0;
  while (offset <= 1_000_000) {
    const page = await api.sessions("all", 100, offset, signal);
    const active = page.sessions.find((entry) => entry.latest_run_id && isActive(entry.latest_run_status));
    if (active?.latest_run_id && active.latest_run_status) {
      return { id: active.latest_run_id, sessionId: active.id, title: active.title,
        status: active.latest_run_status };
    }
    offset += page.sessions.length;
    if (!page.sessions.length || offset >= page.total) return null;
  }
  return null;
}

type Workspace = {
  filter: SessionFilter;
  setFilter: (filter: SessionFilter) => void;
  active: ActiveRun | null;
  startCommand: () => boolean;
  endCommand: () => void;
  trackRun: (run: RunSummary, title: string) => void;
  refresh: (sessionId?: string, runId?: string) => void;
};

const Context = createContext<Workspace | null>(null);

export function WorkspaceProvider({ children }: { children: ReactNode }) {
  const [query] = useState(() => new QueryClient({
    defaultOptions: { queries: { retry: false, staleTime: 3000 }, mutations: { retry: false } },
  }));
  return <QueryClientProvider client={query}><WorkspaceState>{children}</WorkspaceState></QueryClientProvider>;
}

function WorkspaceState({ children }: { children: ReactNode }) {
  const query = useQueryClient();
  const [filter, setFilter] = useState<SessionFilter>("all");
  const command = useRef(false);
  const current = useQuery({ queryKey: ["active"], queryFn: ({ signal }) => findActiveSession(signal) });
  const runId = current.data?.id ?? "";
  const terminalNotified = useRef("");
  const tracking = useQuery({
    queryKey: ["run", runId], queryFn: ({ signal }) => api.run(runId, signal), enabled: Boolean(runId),
    refetchInterval: (entry) => !entry.state.data || isActive(entry.state.data.status) ? 1200 : false,
  });
  const refresh = useCallback((sessionId?: string, id?: string) => {
    for (const key of [["overview"], ["sessions"], ["active"], sessionId ? ["session", sessionId] : ["session"]]) {
      void query.invalidateQueries({ queryKey: key });
    }
    if (id) void query.invalidateQueries({ queryKey: ["run", id] });
  }, [query]);

  useEffect(() => {
    const result = tracking.data;
    if (!result || isActive(result.status) || terminalNotified.current === result.id) return;
    terminalNotified.current = result.id;
    refresh(result.session_id);
  }, [tracking.data, refresh]);

  const active = current.data && (!tracking.data || isActive(tracking.data.status))
    ? { ...current.data, status: tracking.data?.status ?? current.data.status } : null;
  return <Context.Provider value={{
    filter, setFilter, active, refresh,
    startCommand: () => {
      if (command.current) return false;
      command.current = true;
      return true;
    },
    endCommand: () => { command.current = false; },
    trackRun: (run, title) => {
      void query.cancelQueries({ queryKey: ["active"] });
      query.setQueryData(["active"], { id: run.id, sessionId: run.session_id, title, status: run.status });
      refresh(run.session_id, run.id);
    },
  }}>{children}</Context.Provider>;
}

export function useWorkspace() {
  const workspace = useContext(Context);
  if (!workspace) throw new Error("Workspace provider required.");
  return workspace;
}
