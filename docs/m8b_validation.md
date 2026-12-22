# AlphaScope M8B frontend validation

M8B adds the local research workspace to the existing AlphaScope backend. The live-provider acceptance run belongs to M8C.

## Dependencies

The tested runtime is Node.js 24.16.0 and npm 11.13.0. The install supports the Node.js release ranges in frontend/package.json and uses one npm lockfile. The runtime stack is Next.js 16.5.1 with App Router, React 19.3.1, TypeScript 5.9.3 in strict mode, Tailwind CSS 4.3.5, source-owned shadcn/ui New York components on Radix UI 1.8.4, Lucide React 1.89.0, and Recharts 3.11.3. Inter is bundled locally. TanStack Query 5.108.7 manages shared server state. OpenAPI generation uses openapi-typescript 7.13.0 and the REST client uses openapi-fetch 0.17.0. ESLint 10.16.0 uses the compatible Next, TypeScript, and React Hooks rule sets. Vitest 5.1.2 and Playwright 1.65.2 run unit and browser checks. See [Next.js requirements](https://nextjs.org/docs/app/getting-started/installation), [shadcn Tailwind v4](https://ui.shadcn.com/docs/tailwind-v4), and [Recharts installation](https://recharts.github.io/en-US/guide/installation/).

## Local startup

Run FastAPI from the repository root. It uses the local backend configuration and existing .env.

~~~powershell
.\.venv\Scripts\python.exe -m pip install -e ".[api,api-test,dev]"
.\.venv\Scripts\python.exe -m uvicorn financial_research_agent.api.app:create_app --factory --host 127.0.0.1 --port 8000 --workers 1 --no-proxy-headers --no-access-log --timeout-graceful-shutdown 3
~~~

Run the frontend in a second terminal from the repository root.

~~~powershell
npm --prefix frontend ci
npm --prefix frontend run dev
~~~

Open [the local workspace](http://127.0.0.1:3000/). To start the production build, use npm --prefix frontend run build followed by npm --prefix frontend start. The frontend binds to 127.0.0.1:3000. If needed, set NEXT_PUBLIC_ALPHASCOPE_API_ORIGIN to a plain loopback HTTP origin before starting or building the frontend. The default is http://127.0.0.1:8000. The existing FastAPI browser-origin allowlist governs port 3000.

## Architecture and routes

| Responsibility | Implementation |
| --- | --- |
| Presentation | frontend/src/app owns routes and shared layout. components/layout and components/ui own the sidebar, loading/error states, dark tokens, and accessible primitives. Visualization and research features render their own views. |
| Application coordination | features/workspace manages the active-run slot view and synchronized server caches. features/overview, features/research, and features/settings coordinate their routes, actions, selections, and view state. |
| Domain-facing types and transforms | lib/api/schema.d.ts is generated from M8A. lib/api/types.ts names generated models. lib/formatting.ts formats authoritative values and safely selects citation URLs. |
| Infrastructure | lib/api/client.ts handles typed REST, loopback origin configuration, structured errors, and downloads. lib/api/activity.ts handles event framing, replay, and the bounded tab-local activity journal. |

The route inventory is / for Overview, /research/[sessionId] for a conversation, and /settings for read-only system status. The shared sidebar provides Overview, New research, Settings, and paginated conversations. On narrower widths, the workspace provides explicit Conversation and Research board controls, and phone-width navigation opens a focus-managed drawer.

## Contract generation

From frontend, regenerate using the current local Python backend schema.

~~~powershell
npm run api:generate
~~~

The generator invokes create_app().openapi() through the repository virtual environment without starting an API, contacting providers, or reading research history. Set ALPHASCOPE_PYTHON to use another interpreter. The positional path option accepts a saved OpenAPI JSON file. The script promotes the backend SSE event schema extension into generated TypeScript alongside the REST models. Source fields and path parameters come from this contract.

The transport calls M8A directly from the browser, omits credentials, refuses redirects, and displays structured local errors. A timeout or lost response to a submission triggers a read-only comparison with the previous latest run. If that cannot confirm acceptance, the draft is kept and submission waits for an explicit history check. Research POSTs have zero automatic retries. If Overview created a conversation before a rejected run, the user can open it or retry from the same draft. The server's single-active-run reservation governs simultaneous clients.

## Session, run, and activity behavior

Overview renders its research composer and the three persisted counts. The cards set the backend sidebar filter. The Needs review explanation identifies the union and its overlapping counts. The sidebar pages forward in backend order. The conversation opens the latest page of its oldest-first run history and exposes older and newer pages. Selecting a run updates its conversation detail and visualization board.

Execution, quality, and review appear independently. Users explicitly mark an available result read. Opening or listing the conversation leaves review state alone. A clarification stays actionable after that action. Restatement submits a complete new question with resolves_run_id. Dismissal uses the dedicated endpoint. Both actions refresh the conversation and sidebar. Each submitted question starts independent research.

The active run is tracked while navigating between pages. A known active run disables other composers. A server conflict preserves the draft. Stop research requests cancellation. The interface reports cancellation pending until the backend confirms a terminal state and displays operation_in_flight when provider work is still draining. Partial findings and exports stay available when present.

The fetch-based SSE client handles split frames and comments, validates event IDs and allowed event types, and deduplicates replay. The most recent processed cursor and up to 192 bounded activity entries per run persist for up to 12 runs in the current browser tab's session storage. Event payloads contain backend lifecycle activity and tool metadata. Reconnect attempts are bounded with increasing delays. The client refreshes RunDetail after terminal events, empty replay, and connection errors. Stale or future positions and replay_reset trigger one fresh replay. The one backend correction reserves cursor zero for replay from the oldest retained event after pruning. Nonzero expired positions still return 409, and terminal replay at the last cursor still closes empty. A regression test covers all three cases.

## Visualization, accessibility, and security

The board shows endpoint returns, benchmark comparisons, relative performance in percentage points, requested and effective dates, session count, provenance, feed, adjustment, coverage, and stored prices when available. A price trend uses only saved observations and is shown when more than two points are present. Endpoint return figures have textual metric values. Evidence-only research shows its summary and supported findings without a price chart.

Evidence separates supported and disputed findings, search leads, gaps, coverage, and sources. Source metadata includes publication and retrieval dates and fixture provenance when supplied. Hypotheses retain their unverified status and proposed support or counterevidence references. The display renders typed strings as text. Markdown is downloaded as the server export. It does not enter an HTML renderer. Citation links require HTTP or HTTPS and open with noreferrer and noopener. Report downloads use validated run IDs, safe filenames, and the original report bytes.

The frontend uses the existing localhost CORS and Host boundary. The default commands bind both servers to loopback. The frontend CSP permits local assets and the configured API origin. Next telemetry is disabled. Configuration contains the public API origin only. Settings distinguishes configured, checked, reachable, verified, and unknown values and reads the existing local credit reservations. Ordinary navigation, status, and report downloads initiate zero research calls.

Keyboard navigation uses native links, buttons, fields, focus indicators, and Radix tabs and dialogs. Key status changes use live text. All state colors have matching labels. Motion is reduced when the browser requests it.

## Fixtures and reproduction

Use the existing backend virtual environment with the API and API-test extras. A manual fixture session can be started from the repository root on port 8000. It uses a fresh temporary database and artifact directory and the M8A scripted provider runtime.

~~~powershell
.\.venv\Scripts\python.exe -B -m examples.local_frontend_fixture
~~~

For the automated browser tests, leave ports 3000 and 8000 free and build against the default API origin. The harness launches a fresh fixture API and the built Next.js application. Browser requests are confined to those two local origins. The default Windows browser is Microsoft Edge. Use ALPHASCOPE_BROWSER_CHANNEL to select another installed Playwright browser.

~~~powershell
Set-Location frontend
npm ci
npm run api:generate
npm run check:types
npm run lint
npm test
npm run build
npm run test:browser
npm ls --all
npm audit
~~~

The browser output defaults to the Git-ignored frontend/test-results/screenshots directory. Set ALPHASCOPE_SCREENSHOTS to an absolute directory to save screenshots elsewhere. The fixture API blocks designated requests on temporary gates so Playwright can verify live activity and cancellation while they are in flight. Browser behavior is tested over real HTTP with the actual API, repository, and research engine.

## Validation results

| Check | Result |
| --- | --- |
| TypeScript | Passed |
| Lint | Passed |
| Frontend unit tests | 14 passed |
| Next.js production build | Passed |
| Frontend dependency tree and audit | Passed, zero known npm vulnerabilities at validation |
| Playwright | Three checks covering the fixture-backed lifecycle, server pagination and API failure, and long evidence and price charts |
| Python offline suite | 466 passed, including all 465 M8A baseline tests and the retained-event replay regression |
| Python dependencies | pip check passed |
| M5.1 frozen evaluations | 11/11 |
| M6 report evaluations | 13/13 |
| M7B frozen evaluations | 10/10 |
| M8A real HTTP smoke test | Passed |

The fixture-backed browser lifecycle covers the persisted empty and populated overview, a double-click submission, actual tool SSE, completed market metrics, source citations, hypotheses, separate review and clarification actions, active-run conflict from a second client, rename, both report downloads, browser reload with replay, cooperative cancellation with retained findings, and a chart-free announcement result. Separate browser-route fixtures exercise keyboard navigation, sidebar and run pagination, API unavailability, long source titles, benchmark metrics, and a historical line chart.

Reproduce the backend checks from the repository root.

~~~powershell
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -q
.\.venv\Scripts\python.exe -B -m pip check
.\.venv\Scripts\python.exe -B evals\run_evals.py --mode offline --expectations m5.1
.\.venv\Scripts\python.exe -B evals\run_report_evals.py --mode offline
.\.venv\Scripts\python.exe -B evals\run_evals.py --mode offline --expectations m7b
.\.venv\Scripts\python.exe -B -m examples.local_api_smoke
~~~

## Screenshots and M8C handoff

| Screenshot | Viewport |
| --- | --- |
| m8b-01-empty-overview.png | 1440 × 960 |
| m8b-02-populated-overview.png | 1440 × 960 |
| m8b-03-research-in-progress.png | 1440 × 960 |
| m8b-04-financial-research.png | 1440 × 960 |
| m8b-05-evidence-research.png | 1280 × 900 |
| m8b-06-settings.png | 1280 × 900 |
| m8b-07-narrow-evidence.png | 900 × 940 |

The smoke fixture's financial response contains two recorded endpoints, so the screenshot shows the endpoint return chart and the exact stored endpoint values. Benchmark and historical charts depend on the saved data returned by the backend. Browser preferences and replay journals are tab-local. Advanced mobile layout and contextual continuation remain outside this milestone.

For M8C, use the existing configured backend, obtain approval for any live provider operations, and exercise the same user workflow against representative market and evidence questions. Check real observation coverage where historical charts are expected, verify report provenance, and reconcile the local credit ledger after any authorized live search.
