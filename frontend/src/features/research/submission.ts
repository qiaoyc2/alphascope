"use client";

import { useRef, useState } from "react";
import { api, ApiError, messageFor } from "@/lib/api/client";
import type { RunSummary } from "@/lib/api/types";
import { useWorkspace } from "@/features/workspace/provider";

type Attempt = { sessionId: string; question: string; previousRun: string | null; title: string };

export async function findAcceptedRun(attempt: Attempt) {
  const latest = await api.session(attempt.sessionId, 1, 0);
  if (!latest.latest_run_id || latest.latest_run_id === attempt.previousRun) return;
  const result = await api.run(latest.latest_run_id);
  if (result.question === attempt.question && result.session_id === attempt.sessionId) return result;
}

export function useSubmission(session: { id: string; title: string } | undefined,
                              onSuccess: (run: RunSummary) => void) {
  const { trackRun, startCommand, endCommand, refresh } = useWorkspace();
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const [uncertain, setUncertain] = useState<Attempt | null>(null);
  const [created, setCreated] = useState<string | null>(null);
  const conversation = useRef(session);
  const uncertainRef = useRef<Attempt | null>(null);

  function accept(run: RunSummary, title: string) {
    uncertainRef.current = null;
    setUncertain(null);
    setError("");
    trackRun(run, title);
    onSuccess(run);
  }

  async function submit(text: string, resolves?: string) {
    const question = text.trim();
    if (!question || question.length > 2000 || uncertainRef.current || !startCommand()) return;
    setPending(true);
    setError("");
    let attempt: Attempt | null = null;
    try {
      const target = session ?? conversation.current ?? await api.create(question.length > 76 ? question.slice(0, 75) + "…" : question);
      conversation.current = target;
      if (!session) {
        setCreated(target.id);
        refresh(target.id);
      }
      const history = await api.session(target.id, 1, 0);
      attempt = { sessionId: target.id, question, title: history.title, previousRun: history.latest_run_id };
      const run = await api.submit(target.id, { question, ...(resolves ? { resolves_run_id: resolves } : {}) });
      accept(run, target.title);
    } catch (cause) {
      const ambiguous = cause instanceof ApiError && (cause.status === 0 || cause.status >= 500);
      refresh(attempt?.sessionId);
      if (attempt && ambiguous) {
        const accepted = await findAcceptedRun(attempt).catch(() => undefined);
        if (accepted) {
          accept(accepted, attempt.title);
          return;
        }
        uncertainRef.current = attempt;
        setUncertain(attempt);
        setError("The submission could not be confirmed. Check the conversation before submitting again.");
      } else {
        setError(cause instanceof ApiError && cause.code === "active_run"
          ? "Another research run is active. Your question is still here." : messageFor(cause));
      }
    } finally {
      setPending(false);
      endCommand();
    }
  }

  async function reconcile() {
    if (!uncertainRef.current || !startCommand()) return;
    const attempt = uncertainRef.current;
    setPending(true);
    try {
      const accepted = await findAcceptedRun(attempt);
      refresh(attempt.sessionId);
      if (accepted) accept(accepted, attempt.title);
      else {
        uncertainRef.current = null;
        setUncertain(null);
        setError("The latest conversation history has no matching new run. Your draft is ready if you choose to submit.");
      }
    } catch {
      setError("The conversation could not be checked. Refresh its history once the API is available.");
    } finally {
      setPending(false);
      endCommand();
    }
  }

  return { submit, reconcile, pending, error, uncertain, created };
}
