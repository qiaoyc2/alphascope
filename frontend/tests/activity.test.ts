import { describe, expect, it, vi } from "vitest";
import { addActivity, decodeEvent, readFrames, watchActivity, type ActivityTransport } from "@/lib/api/activity";
import { ApiError } from "@/lib/api/client";
import type { ActivityEvent, RunDetail } from "@/lib/api/types";

const run = "a".repeat(32);
const encoder = new TextEncoder();
const makeEvent = (id: number, type: ActivityEvent["type"]): ActivityEvent => ({
  id, run_id: run, type, timestamp: "2026-12-09T00:00:00Z", description: "Tool dispatched.",
  metadata: { tool: "market_data", step: 1 },
});
const framed = (event: ActivityEvent) => "id: " + event.id + "\r\nevent: " + event.type + "\r\ndata: " + JSON.stringify(event) + "\r\n\r\n";
const chunks = (...messages: string[]) => new ReadableStream<Uint8Array>({
  start(controller) {
    messages.forEach((message) => controller.enqueue(encoder.encode(message)));
    controller.close();
  },
});
const detail = (status: RunDetail["status"]) => ({ id: run, status }) as RunDetail;
const setup = () => ({ events: vi.fn(), state: vi.fn(), result: vi.fn() });

describe("SSE replay", () => {
  it("parses fragmented CRLF frames, heartbeats, and bounded typed metadata", async () => {
    const raw = framed(makeEvent(4, "tool_started"));
    const stream = chunks(": heartbeat\r\n\r\n", raw.slice(0, 6), raw.slice(6, 32), raw.slice(32));
    const frames = [];
    for await (const frame of readFrames(stream)) frames.push(frame);
    expect(frames).toHaveLength(1);
    expect(decodeEvent(frames[0], run)).toMatchObject({ id: 4, metadata: { tool: "market_data", step: 1 } });
    expect(decodeEvent(frames[0], "b".repeat(32))).toBeUndefined();
  });

  it("deduplicates events and reconnects from the last processed ID until terminal", async () => {
    const opened = vi.fn()
      .mockResolvedValueOnce(chunks(framed(makeEvent(4, "tool_started"))))
      .mockResolvedValueOnce(chunks(framed(makeEvent(4, "tool_started")), framed(makeEvent(5, "run_completed"))));
    const read = vi.fn().mockResolvedValueOnce(detail("running")).mockResolvedValueOnce(detail("completed"));
    const transport: ActivityTransport = { open: opened, run: read, wait: async () => {} };
    const handlers = setup();
    await watchActivity(run, new AbortController().signal, [], handlers, transport);
    expect(opened.mock.calls.map(([, cursor]) => cursor)).toEqual([0, 4]);
    expect(handlers.events.mock.calls.map(([events]) => events.map((event: ActivityEvent) => event.id))).toEqual([[4], [4, 5]]);
    expect(handlers.state).toHaveBeenLastCalledWith("complete");
    expect(addActivity([makeEvent(5, "run_completed")], makeEvent(4, "tool_started"))).toHaveLength(1);
  });

  it.each(["409", "replay_reset"])("recovers from %s with a zero cursor", async (cause) => {
    const opened = vi.fn();
    if (cause === "409") opened.mockRejectedValueOnce(new ApiError(409, "invalid_cursor", "Expired"));
    else opened.mockResolvedValueOnce(chunks('event: replay_reset\ndata: {"code":"invalid_cursor"}\n\n'));
    opened.mockResolvedValueOnce(chunks(framed(makeEvent(22, "run_interrupted"))));
    const handlers = setup();
    await watchActivity(run, new AbortController().signal, [makeEvent(1, "run_created")], handlers, {
      open: opened, run: async () => detail("interrupted"), wait: async () => {},
    });
    expect(opened.mock.calls.map(([, cursor]) => cursor)).toEqual([1, 0]);
    expect(handlers.events).toHaveBeenLastCalledWith([expect.objectContaining({ id: 22 })]);
  });

  it("consults run detail after an empty terminal replay and stops reconnecting", async () => {
    const open = vi.fn(async () => chunks());
    const read = vi.fn(async () => detail("cancelled"));
    const handlers = setup();
    await watchActivity(run, new AbortController().signal, [makeEvent(8, "run_cancelled")], handlers, {
      open, run: read, wait: async () => {},
    });
    expect(open).toHaveBeenCalledTimes(1);
    expect(read).toHaveBeenCalledTimes(1);
    expect(handlers.state).toHaveBeenLastCalledWith("complete");
  });

  it("bounds failed reconnects and leaves the browser free to refresh", async () => {
    const open = vi.fn().mockRejectedValue(new TypeError("offline"));
    const wait = vi.fn(async () => {});
    const handlers = setup();
    await watchActivity(run, new AbortController().signal, [], handlers, {
      open, wait, run: async () => { throw new TypeError("offline"); },
    });
    expect(open).toHaveBeenCalledTimes(6);
    expect(wait).toHaveBeenCalledTimes(5);
    expect(handlers.state).toHaveBeenLastCalledWith("unavailable");
  });
});
