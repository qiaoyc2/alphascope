import { ApiError, api, apiOrigin, errorFromResponse } from "./client";
import type { ActivityEvent, ActivityType, RunDetail } from "./types";
import { isActive } from "@/lib/formatting";

const eventTypes: Record<ActivityType, true> = {
  run_created: true, run_started: true, goal_interpreted: true, tool_started: true,
  tool_completed: true, tool_failed: true, observation_recorded: true, hypothesis_updated: true,
  clarification_required: true, report_generated: true, run_completed: true, run_failed: true,
  cancellation_requested: true, run_cancelled: true, run_interrupted: true,
};
const terminalTypes = new Set<ActivityType>([
  "run_completed", "run_failed", "run_interrupted", "run_cancelled", "clarification_required",
]);
const tools = new Set(["market_data", "calculator", "sec_filings", "news", "web_search", "web_extract"]);
const journalKey = "alphascope.activity.v1";
const delays = [250, 750, 1500, 3000, 5000];

export type ConnectionState = "connecting" | "live" | "reconnecting" | "complete" | "unavailable";
type Frame = { id: string; event: string; data: string };

export async function* readFrames(stream: ReadableStream<Uint8Array>, onChunk = () => {}) {
  const reader = stream.getReader();
  const decoder = new TextDecoder();
  let pending = "";
  let id = "";
  let event = "";
  let text = "";
  try {
    while (true) {
      const chunk = await reader.read();
      if (chunk.done) return;
      onChunk();
      pending += decoder.decode(chunk.value, { stream: true });
      let next = pending.indexOf("\n");
      while (next !== -1) {
        const line = pending.slice(0, next).replace(/\r$/, "");
        pending = pending.slice(next + 1);
        if (!line) {
          if (text) yield { id, event, data: text.slice(0, -1) };
          id = event = text = "";
        } else {
          const colon = line.indexOf(":");
          const key = colon === -1 ? line : line.slice(0, colon);
          const value = colon === -1 ? "" : line.slice(colon + 1).replace(/^ /, "");
          if (key === "id") id = value;
          if (key === "event") event = value;
          if (key === "data") text += value + "\n";
        }
        if (text.length + id.length + event.length > 16_384) throw new Error("Activity frame exceeds its limit.");
        next = pending.indexOf("\n");
      }
      if (pending.length > 16_384) throw new Error("Activity frame exceeds its limit.");
    }
  } finally {
    void reader.cancel().catch(() => {});
    reader.releaseLock();
  }
}

function validateEvent(value: unknown, runId: string): ActivityEvent | undefined {
  if (!value || typeof value !== "object") return;
  const item = value as Partial<ActivityEvent>;
  if (item.run_id !== runId || typeof item.id !== "number" || !Number.isSafeInteger(item.id) || item.id < 1 ||
      item.id > 2_147_483_647 || typeof item.type !== "string" || !Object.hasOwn(eventTypes, item.type) ||
      typeof item.description !== "string" || item.description.length > 200 ||
      typeof item.timestamp !== "string" || Number.isNaN(Date.parse(item.timestamp))) return;
  const raw = item.metadata;
  const tool = raw?.tool && tools.has(raw.tool) ? raw.tool : undefined;
  const step = typeof raw?.step === "number" && Number.isInteger(raw.step) && raw.step >= 1 && raw.step <= 100
    ? raw.step : undefined;
  const hypothesis_count = typeof raw?.hypothesis_count === "number" && Number.isInteger(raw.hypothesis_count) &&
    raw.hypothesis_count >= 1 && raw.hypothesis_count <= 1000 ? raw.hypothesis_count : undefined;
  return { id: item.id, run_id: runId, type: item.type, timestamp: item.timestamp,
    description: item.description, metadata: { tool, step, hypothesis_count } };
}

export function decodeEvent(frame: Frame, runId: string) {
  try {
    const value = validateEvent(JSON.parse(frame.data), runId);
    if (value && frame.id === String(value.id) && frame.event === value.type) return value;
  } catch {
    // Ignore malformed frames and resume from the most recent processed event.
  }
}

export function addActivity(events: ActivityEvent[], activity: ActivityEvent) {
  return activity.id > (events.at(-1)?.id ?? 0) ? [...events, activity].slice(-192) : events;
}

function readJournal(): Record<string, unknown> {
  try {
    const value = JSON.parse(sessionStorage.getItem(journalKey) ?? "{}");
    if (value && typeof value === "object" && !Array.isArray(value)) return value;
  } catch {
    // Storage may be unavailable in private browsing.
  }
  return {};
}

export function cachedActivity(runId: string) {
  const saved = readJournal()[runId];
  if (!Array.isArray(saved)) return [];
  return saved.slice(-192).flatMap((entry) => {
    const event = validateEvent(entry, runId);
    return event ? [event] : [];
  }).reduce(addActivity, []);
}

export function saveActivity(runId: string, events: ActivityEvent[]) {
  try {
    const all = Object.entries(readJournal()).filter(([id]) => /^[a-f0-9]{32}$/.test(id) && id !== runId).slice(-11);
    sessionStorage.setItem(journalKey, JSON.stringify(Object.fromEntries([...all, [runId, events]])));
  } catch {
    // An in-memory cursor still protects reconnections in this tab.
  }
}

async function openActivity(runId: string, after: number, signal: AbortSignal): Promise<ReadableStream<Uint8Array>> {
  const url = new URL("/api/runs/" + encodeURIComponent(runId) + "/events", apiOrigin());
  url.searchParams.set("after", String(after));
  const response = await fetch(url, {
    signal, cache: "no-store", credentials: "omit", redirect: "error", headers: { Accept: "text/event-stream" },
  });
  if (!response.ok) throw await errorFromResponse(response);
  if (!response.body || !response.headers.get("content-type")?.startsWith("text/event-stream")) {
    throw new Error("The API returned an invalid activity stream.");
  }
  return response.body;
}

function pause(ms: number, signal: AbortSignal) {
  return new Promise<void>((resolve) => {
    if (signal.aborted) return resolve();
    const timer = window.setTimeout(finish, ms);
    function finish() {
      window.clearTimeout(timer);
      signal.removeEventListener("abort", finish);
      resolve();
    }
    signal.addEventListener("abort", finish, { once: true });
  });
}

export type ActivityTransport = {
  open: typeof openActivity;
  run: typeof api.run;
  wait: typeof pause;
};

export async function watchActivity(
  runId: string, signal: AbortSignal, initial: ActivityEvent[],
  handlers: { events: (events: ActivityEvent[]) => void; state: (status: ConnectionState) => void;
    result: (detail: RunDetail) => void },
  transport: ActivityTransport = { open: openActivity, run: api.run, wait: pause },
) {
  let events = initial;
  let resetUsed = false;
  let failures = 0;
  let terminal = false;
  while (!signal.aborted && failures <= delays.length) {
    const idle = new AbortController();
    const requestSignal = AbortSignal.any([signal, idle.signal]);
    let timer: ReturnType<typeof setTimeout>;
    const pulse = () => {
      clearTimeout(timer);
      timer = setTimeout(() => idle.abort(), 35_000);
    };
    pulse();
    try {
      let reset = false;
      if (!terminal) {
        const stream = await transport.open(runId, events.at(-1)?.id ?? 0, requestSignal);
        if (signal.aborted) return;
        handlers.state("live");
        for await (const frame of readFrames(stream, pulse)) {
          if (signal.aborted) return;
          if (frame.event === "replay_reset") {
            reset = true;
            break;
          }
          const event = decodeEvent(frame, runId);
          if (!event) continue;
          const updated = addActivity(events, event);
          if (updated !== events) {
            events = updated;
            failures = 0;
            handlers.events(events);
          }
          if (terminalTypes.has(event.type)) {
            terminal = true;
            break;
          }
        }
      }
      if (reset) throw new ApiError(409, "invalid_cursor", "The activity cursor expired.");
      const detail = await transport.run(runId, signal);
      if (signal.aborted) return;
      handlers.result(detail);
      if (!isActive(detail.status)) {
        handlers.state("complete");
        return;
      }
      terminal = false;
    } catch (error) {
      if (signal.aborted) return;
      if (error instanceof ApiError && error.code === "invalid_cursor" && !resetUsed) {
        resetUsed = true;
        events = [];
        handlers.events(events);
        continue;
      }
      // A dropped connection may have coincided with a terminal event.
      if (!terminal) {
        const detail = await transport.run(runId, signal).catch(() => undefined);
        if (signal.aborted) return;
        if (detail) {
          handlers.result(detail);
          if (!isActive(detail.status)) {
            // Reopen once when possible to collect its terminal event.
            if (failures > 0 || (events.at(-1) && terminalTypes.has(events.at(-1)!.type))) {
              handlers.state("complete");
              return;
            }
          }
        }
      }
    } finally {
      clearTimeout(timer!);
    }
    if (failures === delays.length) break;
    handlers.state("reconnecting");
    await transport.wait(delays[failures++], signal);
  }
  if (!signal.aborted) handlers.state("unavailable");
}
