"use client";

import { useEffect, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { cachedActivity, saveActivity, watchActivity, type ConnectionState } from "@/lib/api/activity";
import type { ActivityEvent } from "@/lib/api/types";
import { isActive } from "@/lib/formatting";

export function useActivity(runId: string, sessionId: string) {
  const query = useQueryClient();
  const [activity, setActivity] = useState<{ runId: string; events: ActivityEvent[] }>();
  const [connection, setConnection] = useState<{ runId: string; status: ConnectionState }>();
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    if (!runId) return;
    const controller = new AbortController();
    void Promise.resolve().then(async () => {
      if (controller.signal.aborted) return;
      const saved = cachedActivity(runId);
      setActivity({ runId, events: saved });
      setConnection({ runId, status: "connecting" });
      await watchActivity(runId, controller.signal, saved, {
        state: (status) => setConnection({ runId, status }),
        events: (updates) => {
          setActivity({ runId, events: updates });
          saveActivity(runId, updates);
        },
        result: (detail) => {
          query.setQueryData(["run", runId], detail);
          if (!isActive(detail.status)) {
            void query.invalidateQueries({ queryKey: ["session", sessionId] });
            void query.invalidateQueries({ queryKey: ["sessions"] });
            void query.invalidateQueries({ queryKey: ["overview"] });
            void query.invalidateQueries({ queryKey: ["active"] });
          }
        },
      });
    });
    return () => controller.abort();
  }, [attempt, query, runId, sessionId]);

  return {
    events: activity?.runId === runId ? activity.events : [],
    connection: connection?.runId === runId ? connection.status : "connecting" as const,
    reconnect: () => setAttempt((value) => value + 1),
  };
}
