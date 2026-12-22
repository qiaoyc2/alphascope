import { renderToStaticMarkup } from "react-dom/server";
import { afterEach, describe, expect, it, vi } from "vitest";
import { api, apiOrigin, serverError } from "@/lib/api/client";
import { dateLabel, evidenceLabel, executionLabel, safeCitation, signed } from "@/lib/formatting";
import type { ExecutionStatus, ReportFinding } from "@/lib/api/types";
import { OverviewCards } from "@/features/overview/overview";
import { FindingList, SourceLink } from "@/features/visualization/evidence";
import { findAcceptedRun } from "@/features/research/submission";

afterEach(() => vi.unstubAllGlobals());

describe("local API contract", () => {
  it("passes the typed filter and bounds to the session endpoint", async () => {
    const fetch = vi.fn(async () => Response.json({ sessions: [], offset: 25, limit: 25, total: 26 }));
    vi.stubGlobal("fetch", fetch);
    expect(await api.sessions("needs_review", 25, 25)).toMatchObject({ total: 26, offset: 25 });
    const request = fetch.mock.calls[0] as unknown as [Request, RequestInit];
    const url = new URL(request[0].url);
    expect(url.pathname).toBe("/api/sessions");
    expect(url.searchParams.get("filter")).toBe("needs_review");
    expect(url.searchParams.get("offset")).toBe("25");
    expect(request[1].credentials).toBe("omit");
  });

  it("returns a structured active-run error without retrying the POST", async () => {
    const fetch = vi.fn(async () => Response.json({
      error: { code: "active_run", message: "Another research run is still active." },
    }, { status: 409 }));
    vi.stubGlobal("fetch", fetch);
    await expect(api.submit("a".repeat(32), { question: "Example" })).rejects.toMatchObject({ status: 409, code: "active_run" });
    expect(fetch).toHaveBeenCalledTimes(1);
    expect(serverError(422, "<b>unsafe</b>").message).toBe("The local API could not complete this request.");
  });

  it("uses read-only history to reconcile a possibly accepted POST", async () => {
    const fetch = vi.fn()
      .mockResolvedValueOnce(Response.json({ latest_run_id: "first" }))
      .mockResolvedValueOnce(Response.json({ latest_run_id: "second" }))
      .mockResolvedValueOnce(Response.json({ id: "second", session_id: "s", question: "A full question" }));
    vi.stubGlobal("fetch", fetch);
    const attempt = { sessionId: "s", previousRun: "first", question: "A full question", title: "Test" };
    expect(await findAcceptedRun(attempt)).toBeUndefined();
    expect(await findAcceptedRun(attempt)).toMatchObject({ id: "second" });
    expect(fetch.mock.calls.map(([request]) => request.method)).toEqual(["GET", "GET", "GET"]);
  });

  it("surfaces an unavailable backend and rejects remote API origins", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("network down")));
    await expect(api.overview()).rejects.toMatchObject({ status: 0, code: "network_error" });
    expect(apiOrigin("http://[::1]:8000")).toBe("http://[::1]:8000");
    expect(() => apiOrigin("https://public.invalid")).toThrow(/loopback/);
    expect(() => apiOrigin("http://secret@localhost:8000")).toThrow(/loopback/);
  });

  it("returns report bytes from the run-bound endpoint", async () => {
    const fetch = vi.fn(async () => new Response("# Research", { headers: { "content-type": "text/markdown" } }));
    vi.stubGlobal("fetch", fetch);
    const report = await api.report("a".repeat(32), "md");
    expect(await report.text()).toBe("# Research");
    const request = fetch.mock.calls[0] as unknown as [Request];
    expect(request[0].url).toMatch(/\/api\/runs\/a{32}\/report\?format=md$/);
  });
});

describe("presentation contracts", () => {
  it("renders exactly the three server counts and keeps review overlap distinct", () => {
    const html = renderToStaticMarkup(<OverviewCards filter="needs_review" select={() => {}}
      stats={{ total_sessions: 12, sufficient_sessions: 8,
        needs_review: { total: 3, unread_results: 2, awaiting_input: 2, overlap: 1 } }} />);
    expect(html.match(/<button/g)).toHaveLength(3);
    expect(html).toContain("2 unread · 2 awaiting input");
    expect(html).toContain("1 in both groups.");
    expect(html).toMatch(/>3<\/span>/);
    expect(html.match(/aria-pressed="true"/g)).toHaveLength(1);
  });

  it("keeps unsupported evidence separate from completed execution and handles future stages", () => {
    expect(executionLabel("completed")).toBe("Completed");
    expect(evidenceLabel("partial")).toBe("Partial evidence");
    expect(executionLabel("future_value" as ExecutionStatus)).toBe("Unknown execution status");
    expect(signed(2.5, " pp")).toBe("+2.50 pp");
    expect(signed(-0.9, "%")).toBe("−0.90%");
    expect(dateLabel("2026-08-28")).toBe("Aug 28, 2026");
  });

  it("escapes retrieved HTML and Markdown syntax and renders safe links only", () => {
    expect(safeCitation("javascript:alert(1)")).toBeUndefined();
    expect(safeCitation("https://secret@publisher.invalid")).toBeUndefined();
    expect(safeCitation("https://publisher.example/article")).toBe("https://publisher.example/article");
    const finding = {
      finding_id: "f", statement: '<iframe src="https://remote.invalid"></iframe> ![x](https://remote.invalid/image.png)',
      support_status: "not_evaluated", kind: "web_discovery", citation_numbers: [1],
      provenance: ["simulated_fixture"], independently_verified: false,
    } as ReportFinding;
    const document = renderToStaticMarkup(<><FindingList items={[finding]} />
      <SourceLink url="javascript:alert(1)">bad title</SourceLink>
      <SourceLink url="https://publisher.example/article">publisher</SourceLink></>);
    expect(document).not.toMatch(/<iframe|<img|javascript:/);
    expect(document).toContain("&lt;iframe");
    expect(document).toContain("Simulated fixture");
    expect(document).toContain('rel="noopener noreferrer"');
  });
});
