import { expect, test, type BrowserContext, type Page } from "@playwright/test";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { resolve } from "node:path";

const financial = "What was the historical adjusted closing price return for GOOGL from 2026-08-28 to 2026-10-12?";
const blocking = "What was the simulated historical adjusted closing price return for GOOGL from 2026-08-28 to 2026-10-12?";
const unclear = "Why did GOOGL decline from 2026-08-28 to 2026-10-12?";
const restated = "Why did GOOGL (Google) decline from 2026-08-28 to 2026-10-12?";
const announcement = "What DOJ press-release titles mention Google from 2024-01-01 to 2026-10-12?";
const screenshots = process.env.ALPHASCOPE_SCREENSHOTS || "test-results/screenshots";
const controls = process.env.ALPHASCOPE_FIXTURE_CONTROLS!;
const fixtureApi = "http://127.0.0.1:8000";
const frontend = "http://127.0.0.1:3000";

async function restrictNetwork(context: BrowserContext) {
  await context.route((url) => url.origin !== frontend && url.origin !== fixtureApi, (route) => route.abort());
}

test.beforeEach(async ({ context }) => {
  await restrictNetwork(context);
});

async function capture(page: Page, name: string) {
  await mkdir(screenshots, { recursive: true });
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: resolve(screenshots, "m8b-" + name + ".png"), animations: "disabled" });
}

async function release(index: number) {
  await writeFile(resolve(controls, "release-" + index), "");
}

async function submit(page: Page, question: string) {
  await page.getByRole("textbox", { name: "Research question" }).fill(question);
  await page.getByRole("button", { name: "Submit question" }).click();
  await expect(page.getByRole("group", { name: "Selected research question" }).getByText(question, { exact: true })).toBeVisible();
}

function result(page: Page) {
  return page.getByRole("article", { name: "Research result" });
}

test("fixture-backed local workspace lifecycle and visual review", async ({ page, browser }) => {
  const otherContext = await browser.newContext();
  await restrictNetwork(otherContext);
  const other = await otherContext.newPage();
  let unblock: () => void = () => {};
  try {
    const fixture = await (await page.request.get(fixtureApi + "/api/system/status")).json();
    expect(fixture.model).toBe("scripted");
    await page.goto("/");
    const stats = page.getByRole("region", { name: "Session statistics" });
    await expect(stats.getByRole("button")).toHaveCount(3);
    await expect(stats.getByRole("button", { name: /0 Total sessions/ })).toBeVisible();
    await expect(page.getByText("Your conversations will appear here.")).toBeVisible();
    await capture(page, "01-empty-overview");

    // Let a second browser start a submission, holding only its outgoing run POST.
    // The two clients then race for the real backend reservation.
    await other.goto("/");
    await expect(other.getByRole("button", { name: /Total sessions/ })).toBeVisible();
    let signal: () => void = () => {};
    const observed = new Promise<void>((resolve) => { signal = resolve; });
    const gate = new Promise<void>((resolve) => { unblock = resolve; });
    await other.route(fixtureApi + "/api/sessions/*/runs", async (route) => {
      if (route.request().method() !== "POST") return route.continue();
      signal();
      await gate;
      await route.continue();
    });

    await other.getByRole("textbox", { name: "Research question" }).fill(announcement);
    await other.getByRole("button", { name: "Start research" }).click();
    await observed;
    await page.getByRole("textbox", { name: "Research question" }).fill(financial);
    await page.getByRole("button", { name: "Start research" }).dblclick({ delay: 10 });
    await expect(page).toHaveURL(/\/research\/[a-f0-9]{32}$/);
    await expect(page.getByText("The research engine dispatched a tool.", { exact: false }).first()).toBeVisible();
    await expect(result(page).getByRole("button", { name: "Stop research" })).toBeEnabled();
    await capture(page, "03-research-in-progress");
    unblock();
    await expect(other.getByRole("alert").filter({ hasText: "Another research run is active" })).toBeVisible();
    await expect(other.getByRole("textbox", { name: "Research question" })).toHaveValue(announcement);
    await expect(other.getByRole("link", { name: "Open created conversation" })).toBeVisible();
    await release(1);

    const url = page.url();
    const identifier = url.split("/").at(-1);
    const persisted = await (await page.request.get(fixtureApi + "/api/sessions/" + identifier)).json();
    expect(persisted.total_runs).toBe(1);
    await expect(result(page).getByText("Sufficient evidence")).toBeVisible();
    await expect(page.getByText("+6.00%", { exact: true })).toBeVisible();
    await expect(page.getByRole("figure", { name: "Endpoint return comparison" })).toBeVisible();
    await expect(page.getByRole("figure", { name: "Historical closing prices" })).toHaveCount(0);
    await capture(page, "04-financial-research");

    await page.getByRole("tab", { name: "Evidence" }).click();
    await expect(page.getByRole("heading", { name: "Evidence records" })).toBeVisible();
    await expect(page.getByRole("tabpanel").getByText("Simulated fixture").first()).toBeVisible();
    await page.getByRole("tab", { name: "Activity" }).click();
    await expect(page.getByRole("list", { name: "Research activity", exact: true }).getByText("Research finished.")).toBeVisible();
    for (const format of ["Markdown", "JSON"] as const) {
      const event = page.waitForEvent("download");
      await page.getByRole("button", { name: format, exact: true }).click();
      const download = await event;
      expect(download.suggestedFilename()).toMatch(/^alphascope-[a-f0-9]{32}\.(md|json)$/);
      const bytes = await readFile((await download.path())!, "utf8");
      if (format === "JSON") expect(JSON.parse(bytes).quality_status).toBe("sufficient");
      else expect(bytes).toContain("GOOGL");
    }

    await page.getByRole("button", { name: "Rename conversation" }).click();
    await page.getByRole("textbox", { name: "Conversation title" }).fill("Alphabet returns");
    await page.getByRole("button", { name: "Save title" }).click();
    await expect(page.getByRole("heading", { name: "Alphabet returns" })).toBeVisible();
    await page.getByRole("navigation", { name: "Workspace" }).getByRole("link", { name: "Overview" }).click();
    await expect(stats.getByRole("button", { name: /1 Needs review/ })).toBeVisible();
    await capture(page, "02-populated-overview");
    await stats.getByRole("button", { name: /Needs review/ }).click();
    await expect(stats.getByRole("button", { name: /Needs review/ })).toHaveAttribute("aria-pressed", "true");
    await expect(page.getByRole("navigation").getByRole("link", { name: /Alphabet returns.*Unread/ })).toBeVisible();
    await page.getByRole("navigation").getByRole("link", { name: /Alphabet returns/ }).click();
    await result(page).getByRole("button", { name: "Mark as read" }).click();
    await expect(result(page).getByText("Reviewed")).toBeVisible();
    await page.getByRole("navigation").getByRole("link", { name: "Overview" }).click();
    await expect(stats.getByRole("button", { name: /0 Needs review/ })).toBeVisible();
    await expect(page.getByText("No conversations match this filter.")).toBeVisible();
    await page.goto(url);
    await page.reload();
    await expect(result(page).getByText("Reviewed")).toBeVisible();
    await page.getByRole("tab", { name: "Activity" }).click();
    await expect(page.getByRole("list", { name: "Research activity", exact: true }).getByText("Research finished.")).toHaveCount(1);

    await submit(page, unclear);
    await expect(page.getByRole("region", { name: "Clarification request" })).toBeVisible();
    await result(page).getByRole("button", { name: "Mark as read" }).click();
    await expect(page.getByRole("region", { name: "Clarification request" })).toBeVisible();
    await page.getByRole("button", { name: "Restate research question" }).click();
    await expect(page.getByText("Resolving clarification. Include the complete question.")).toBeVisible();
    await submit(page, restated);
    await expect(result(page).getByText("Partial evidence")).toBeVisible();
    await page.getByRole("tab", { name: "Hypotheses" }).click();
    await expect(page.getByRole("tabpanel").getByText(/Unverified ·/).first()).toBeVisible();
    await page.getByRole("button", { name: new RegExp(unclear.replace("?", "\\?")) }).click();
    await expect(result(page).getByText("Clarification resolved with a new question.")).toBeVisible();
    await submit(page, unclear);
    await page.getByRole("button", { name: "Dismiss clarification" }).click();
    await expect(result(page).getByText("Clarification dismissed.")).toBeVisible();

    await submit(page, blocking);
    await expect(page.getByText("The research engine dispatched a tool.", { exact: false }).first()).toBeVisible();
    await result(page).getByRole("button", { name: "Stop research" }).click();
    await expect(result(page).getByText("Cancellation requested. Waiting for in-flight work to finish.")).toBeVisible();
    await expect(page.getByRole("button", { name: "Submit question" })).toBeDisabled();
    await release(2);
    await expect(result(page).getByText("Cancelled", { exact: true })).toBeVisible();
    await expect(result(page).getByRole("heading", { name: "Supported findings" })).toBeVisible();
    await expect(page.getByRole("button", { name: "Markdown" })).toBeEnabled();

    await submit(page, announcement);
    await expect(result(page).getByText("Sufficient evidence")).toBeVisible();
    await expect(page.getByRole("figure", { name: "Endpoint return comparison" })).toHaveCount(0);
    await page.setViewportSize({ width: 1280, height: 900 });
    await page.getByRole("tab", { name: "Evidence" }).click();
    await expect(page.getByRole("heading", { name: "Source citations" })).toBeVisible();
    await capture(page, "05-evidence-research");

    await page.setViewportSize({ width: 900, height: 940 });
    await page.getByRole("button", { name: "Research board" }).click();
    await expect(page.getByRole("tab", { name: "Evidence" })).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(900);
    await capture(page, "07-narrow-evidence");

    await page.setViewportSize({ width: 1280, height: 900 });
    await page.getByRole("navigation").getByRole("link", { name: "Settings" }).click();
    await expect(page.getByText("scripted", { exact: true })).toBeVisible();
    await expect(page.getByText("Not checked", { exact: true }).first()).toBeVisible();
    await expect(page.getByRole("heading", { name: "Search credit reservations" })).toBeVisible();
    await capture(page, "06-settings");
  } finally {
    unblock();
    await release(1);
    await release(2);
    await otherContext.close();
  }
});

test("a qualified event result keeps its citations and exports after reload", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("textbox", { name: "Research question" }).fill("When is NVIDIA's next earnings call?");
  await page.getByRole("button", { name: "Start research" }).click();
  await expect(result(page).getByText("Completed", { exact: true })).toBeVisible();
  await expect(result(page).getByText("Partial evidence", { exact: true })).toBeVisible();
  await expect(result(page).getByText("Research goal unresolved", { exact: true })).toBeVisible();
  await expect(page.getByRole("figure")).toHaveCount(0);
  await page.getByRole("tab", { name: "Evidence" }).click();
  await expect(page.getByRole("tabpanel").getByText(/Unofficial estimate.*earnings release.*late February 2027/).first()).toBeVisible();
  await expect(page.getByRole("tabpanel").getByRole("heading", { name: "Source citations" })).toBeVisible();

  for (const format of ["Markdown", "JSON"] as const) {
    const [download] = await Promise.all([
      page.waitForEvent("download", { timeout: 10_000 }),
      page.getByRole("button", { name: format, exact: true }).click({ timeout: 10_000 }),
    ]);
    const bytes = await readFile((await download.path())!, "utf8");
    expect(bytes).toContain("late February 2027");
    expect(bytes).toContain("investor.nvidia.com");
    if (format === "JSON") {
      const report = JSON.parse(bytes);
      expect(report.goal_satisfied).toBe(false);
      expect(report.supported_findings).toHaveLength(2);
      expect(report.metrics).toEqual([]);
      expect(report.research_limits.runtime_seconds).toBe(240);
    }
  }

  await page.reload();
  await expect(result(page).getByText("Research goal unresolved", { exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: "JSON", exact: true })).toBeEnabled();
});

test("API failure, server pagination, and keyboard navigation", async ({ page }) => {
  const records = Array.from({ length: 27 }, (_, index) => ({
    id: (index + 1).toString(16).padStart(32, "0"), title: "Conversation " + (index + 1),
    created_at: "2026-12-08T16:00:00Z", updated_at: "2026-12-08T16:00:00Z",
    latest_run_id: null, latest_run_status: null, sufficient: false, unread_results: false, awaiting_input: false, needs_review: false,
  }));
  const headers = { "access-control-allow-origin": "http://127.0.0.1:3000" };
  await page.route(fixtureApi + "/api/overview", (route) => route.abort());
  await page.route(fixtureApi + "/api/sessions?**", (route) => {
    const params = new URL(route.request().url()).searchParams;
    const offset = Number(params.get("offset"));
    const limit = Number(params.get("limit"));
    return route.fulfill({ json: { sessions: records.slice(offset, offset + limit), total: records.length, limit, offset }, headers });
  });
  await page.goto("/");
  await expect(page.getByRole("alert").filter({ hasText: "Could not reach the local API." })).toBeVisible();
  await expect(page.getByRole("region", { name: "Session statistics" })).toHaveCount(0);
  await expect(page.getByRole("link", { name: /Conversation 27/ })).toHaveCount(0);
  const loadMore = page.getByRole("button", { name: "Load more conversations" });
  await loadMore.focus();
  await expect(loadMore).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("link", { name: /Conversation 27/ })).toBeVisible();
  await page.setViewportSize({ width: 650, height: 900 });
  await page.getByRole("button", { name: "Open workspace navigation" }).click();
  await expect(page.getByRole("dialog", { name: "Workspace navigation" })).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("button", { name: "Open workspace navigation" })).toBeFocused();
});

test("latest run pagination and long evidence in a chart-bearing result", async ({ page }) => {
  const sessionId = "b".repeat(32);
  const when = "2026-12-08T00:00:00Z";
  const longQuestion = "Provide the complete historical return and validate the reported source. ".repeat(6);
  const sourceTitle = "Long official source title " + "UnbrokenSourceReference".repeat(10);
  const headers = { "access-control-allow-origin": "http://127.0.0.1:3000" };
  const runs = Array.from({ length: 19 }, (_, index) => ({
    id: (index + 101).toString(16).padStart(32, "0"), session_id: sessionId,
    question: index === 18 ? longQuestion : "Research question " + (index + 1),
    created_at: when, started_at: when, completed_at: when, status: "completed",
    evidence_quality: "sufficient", stop_reason: "goal_satisfied", review_state: "read",
    clarification: null, report_available: true, error_code: null, usage: null,
  }));
  const last = runs.at(-1)!;
  await page.route(fixtureApi + "/api/sessions/" + sessionId + "?**", (route) => {
    const url = new URL(route.request().url());
    const offset = Number(url.searchParams.get("offset"));
    const limit = Number(url.searchParams.get("limit"));
    return route.fulfill({ headers, json: {
      id: sessionId, title: "Paginated conversation", created_at: when, updated_at: when,
      latest_run_id: last.id, latest_run_status: "completed", sufficient: true, unread_results: false,
      awaiting_input: false, needs_review: false, total_runs: 19, limit, offset, runs: runs.slice(offset, offset + limit),
    } });
  });
  await page.route(fixtureApi + "/api/runs/*/events?**", (route) =>
    route.fulfill({ headers, contentType: "text/event-stream", body: "" }));
  await page.route((url) => url.origin === fixtureApi && /^\/api\/runs\/[a-f0-9]{32}$/.test(url.pathname), (route) => {
    const id = new URL(route.request().url()).pathname.split("/").at(-1);
    const run = runs.find((candidate) => candidate.id === id);
    return route.fulfill({ headers, json: {
      ...run, operation_in_flight: false, scope: { ticker: "GOOGL" },
      result: {
        executive_summary: "Observed history.", supported_findings: [], research_leads: [], disputed_findings: [],
        hypotheses: [], open_questions: [], coverage: [], citations: [
          { number: 1, url: "https://publisher.example/source", title: sourceTitle, provenance: "simulated_fixture",
            retrieved_at: when, records: [] },
        ],
        metrics: [{
          kind: "market_return", finding_id: "market", result_id: "m1",
          requested_start_date: "2026-09-01", requested_end_date: "2026-09-05",
          effective_start_date: "2026-09-01", effective_end_date: "2026-09-05",
          session_count: 3, price_basis: "adjusted_close", provider: "fixture", feed: "sip", adjustment: "all",
          stock: { ticker: "GOOGL", currency: "USD", start_price: 100, end_price: 109, return_pct: 9 },
          benchmark: { ticker: "SPY", currency: "USD", start_price: 200, end_price: 204, return_pct: 2 },
          relative_performance_percentage_points: 7,
        }],
      },
      price_series: [{
        result_id: "m1", ticker: "GOOGL", price_basis: "adjusted_close", points: [
          { date: "2026-09-01", close: 100 }, { date: "2026-09-03", close: 104 }, { date: "2026-09-05", close: 109 },
        ],
      }],
    } });
  });
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.goto("/research/" + sessionId);
  const question = page.getByRole("group", { name: "Selected research question" });
  await expect(question).toContainText(longQuestion.trim());
  await expect(page.getByRole("figure", { name: "Historical closing prices" })).toBeVisible();
  await expect(page.getByText("+7.00 pp", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Older" }).click();
  await expect(question).toContainText("Research question 15");
  await page.getByRole("button", { name: "Newer" }).click();
  await expect(question).toContainText(longQuestion.trim());
  await page.getByRole("tab", { name: "Evidence" }).click();
  await expect(page.getByRole("link", { name: sourceTitle })).toBeVisible();
  const fits = await page.getByRole("complementary", { name: "Contextual visualization" })
    .evaluate((panel) => panel.scrollWidth <= panel.clientWidth + 1);
  expect(fits).toBe(true);
});
