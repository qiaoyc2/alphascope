# M8A local research API validation

## Startup

From the AlphaScope checkout on Windows PowerShell, use the existing Python environment and its existing provider configuration.

~~~powershell
.\.venv\Scripts\python.exe -m pip install -e ".[api,api-test,dev]"
.\.venv\Scripts\python.exe -m uvicorn financial_research_agent.api.app:create_app --factory --host 127.0.0.1 --port 8000 --workers 1 --no-proxy-headers --no-access-log --timeout-graceful-shutdown 3
Invoke-RestMethod http://127.0.0.1:8000/api/health
~~~

Install only the api extra for runtime use. The CLI's existing dependencies still suffice for standalone CLI use. The validation used Python 3.14.2, FastAPI 0.165.2, Starlette 1.10.0, Uvicorn 0.56.0, and HTTPX2 2.18.1 for tests. The API requires Python 3.11 or later with stdlib SQLite supporting RETURNING. Dependencies are bounded in pyproject.toml. See [FastAPI](https://pypi.org/project/fastapi/0.165.2/), [Starlette](https://pypi.org/project/starlette/1.10.0/), [Uvicorn](https://pypi.org/project/uvicorn/0.56.0/), and [HTTPX2](https://pypi.org/project/httpx2/2.18.1/).

## Architecture

| Layer | Files | Responsibility |
| --- | --- | --- |
| Presentation and composition | api/app.py and api/security.py | Typed REST routes, OpenAPI, validation, local HTTP boundary, and SSE framing. The application factory wires the adapters and owns their lifespan. |
| Application | local_service.py and local_models.py | Session and run lifecycle, review and clarification actions, event publication, cancellation, report access, and typed data projections. |
| Domain | Existing agent, tool, and model modules | Research planning, approved tool selection, state, calculations, evidence quality, hypotheses, and M6 reports. The runner can publish typed lifecycle activity and accept cooperative cancellation. |
| Infrastructure | storage/sqlite.py, storage/artifacts.py, and local_runtime.py | Transactional metadata and event storage, private artifact files, existing provider assembly, configuration, and read-only credit-ledger inspection. |

The application depends on protocols for the repository, artifacts, and synchronous engine. Infrastructure implements those contracts and accepts the existing domain types. The domain has no HTTP or SQLite dependency from M8A. A single bounded executor runs the synchronous engine outside the server event loop. Reports use the deterministic M6 path, which requires no extra model or provider request.

## REST contract

The OpenAPI schema is served at [localhost:8000/openapi.json](http://127.0.0.1:8000/openapi.json). The server accepts lowercase 32-character hexadecimal IDs. Session titles are 1–160 characters and questions are 1–2,000 characters after trimming. JSON body schemas reject unknown fields. Both session-list and session-detail pagination default to 25, allow 1–100 items per page, and accept offsets from 0 to 1,000,000. Sidebar order is newest session update first with the session ID as a stable tie-breaker. Conversation runs are ordered by submission from oldest to newest.

| Method | Path | HTTP success | Contract |
| --- | --- | --- | --- |
| GET | /api/health | 200 | Health with available=true. |
| GET | /api/system/status | 200 | SystemStatus with configured model and providers, credential-presence flags, free-only eligibility, and UTC-month local credit reservations. |
| GET | /api/overview | 200 | Overview with three card counts and the review breakdown. |
| GET | /api/sessions | 200 | SessionPage with filter=all, sufficient, or needs_review, plus limit and offset. |
| POST | /api/sessions | 201 | CreateSession with optional title defaulting to New research. Returns SessionSummary. |
| GET | /api/sessions/{session_id} | 200 | SessionDetail with ordered RunSummary entries and total_runs. Accepts limit and offset. |
| PATCH | /api/sessions/{session_id} | 200 | RenameSession with title. Returns SessionSummary. |
| POST | /api/sessions/{session_id}/runs | 202 | SubmitRun with question and optional resolves_run_id. Returns a queued RunSummary and its ID. |
| GET | /api/runs/{run_id} | 200 | RunDetail with lifecycle fields, structured result, and optional visualization data. |
| GET | /api/runs/{run_id}/events | 200 | SSE with ordered ActivityEvent JSON. Accepts after or Last-Event-ID. |
| POST | /api/runs/{run_id}/cancel | 202 | Requests cancellation and returns RunSummary. A duplicate request while cancellation is pending returns the same status. |
| POST | /api/runs/{run_id}/read | 200 | Marks an available result as read and returns RunSummary. Idempotent. |
| POST | /api/runs/{run_id}/clarification/dismiss | 200 | Explicitly dismisses an unresolved clarification and returns RunSummary. Repeating the same dismissal is idempotent. |
| GET | /api/runs/{run_id}/report | 200 | format=md by default yields a Markdown attachment. format=json yields the typed M6 ResearchReport. |

Errors return a stable shape such as {"error":{"code":"active_run","message":"Another research run is still active."}}. Missing IDs and unavailable reports return 404. Active-run conflicts, unreadable review transitions, invalid replay positions, and reports still being prepared return 409. Invalid request shapes and IDs return 422. Host, Origin, body-length, and body-media-type errors return 400, 403, 413, and 415 as applicable.

## Sessions, execution, evidence, and review

A session is a named conversation with stable timestamps and ordered runs. Each submitted question starts a fresh research request. Any research context the user wants included belongs in the submitted question. A run stores its lifecycle timestamps, status, engine stop reason, evidence quality, review state, clarification, safe error code, and usage totals when available.

The normal path is queued → running → completed, awaiting_input, failed, or interrupted. A queued or running job can enter cancellation_requested and finish as cancelled after in-flight work returns. A startup recovery may move any unfinished status to interrupted. Awaiting input is terminal for that execution. Dismissing or restating a clarification records a separate resolution.

Evidence quality is independent and uses the engine's sufficient, partial, insufficient, conflicted, and unsupported categories. Quality is null until assessed. A completed partial result can be reviewed normally. Failed, cancelled, and interrupted runs can still expose supported findings. Completed runs and other terminal runs with an available report are initially unread. Reading a result only changes its review state.

To handle a clarification, submit a new full question to the same session with resolves_run_id set to the pending run. The new reservation and clarification resolution commit together. Invalid clarification IDs and conflicting submissions leave history unchanged. A user can also explicitly dismiss a clarification. Opening a run or marking its result read leaves an unresolved clarification actionable.

## Overview and sidebar rules

- Total sessions counts persisted conversations, including empty ones.
- Sufficient sessions uses the newest run in each conversation whose execution status is completed. A newer queued, running, cancellation-requested, failed, cancelled, interrupted, or awaiting-input run leaves that completed classification in effect. A more recent completed partial or insufficient result supersedes it.
- Needs review counts the union of sessions with at least one unread completed result and sessions with an unresolved clarification. Each session counts once regardless of number of runs. The overlap is reported explicitly. A read partial result remains available in its conversation.

The overview and sidebar filters share the same SQLite view. Overview and history retrieval leave review state unchanged.

~~~json
{
  "total_sessions": 12,
  "sufficient_sessions": 8,
  "needs_review": {"total": 3, "unread_results": 2, "awaiting_input": 2, "overlap": 1}
}
~~~

## Persistence and recovery

The API uses outputs/local-api/sessions.sqlite3 and outputs/local-api/artifacts from the launch directory. Schema version 1 is initialized transactionally using PRAGMA user_version. Unsupported versions require an explicit migration. Foreign keys preserve session, run, event, and clarification links. An indexed, transactional constraint enforces one active run, and a separate SQLite owner lock rejects a second process targeting the same database before recovery runs. Launch a single server process.

Checkpoints use one atomic state.json replacement per run. The final snapshot is the validated existing ResearchRun with its ResearchState. The SQLite side stores metadata, event history, and the stable report ID. Markdown and JSON files use M6's export mechanism. Report publication and the terminal transition share a SQLite transaction after export. A run ID, exact report ID, and fixed format select the artifact under its run directory. Resolved paths that escape the configured artifact location are rejected.

On an unexpected stop, startup marks queued, running, or cancellation-requested runs interrupted and republishes meaningful saved findings from the latest readable checkpoint using the deterministic reporter. Recovery uses zero provider calls and does not resume the run. A checkpoint without final usage can recover findings while usage remains null. A crash before the first checkpoint or between checkpoints limits what can be recovered.

To back up the history, stop the API, then copy outputs/local-api as a directory. Include outputs/web-research/usage.sqlite3 separately if you also need the existing Tavily reservation ledger. To reset the application manually, stop it and move outputs/local-api to a backup location. The next launch creates an empty application database. Preserve the existing credit ledger so the same month's reservations continue to apply. The API does not reset or delete research history.

## Activity, cancellation, and deadlines

Subscribe with EventSource or another SSE client. IDs are monotonically increasing within each run. The server replays events strictly after the cursor. Last-Event-ID takes precedence over the after query parameter. Live updates use the same persisted log as replay, and each read sees a consistent event and run-status snapshot. Terminal streams send any remaining events and close. A subscription already at the terminal cursor closes without replaying that event. The terminal types are run_completed, clarification_required, run_failed, run_cancelled, and run_interrupted.

Retention is 1,024 events per run. Stale or future initial cursors return 409. If a stream falls behind retention after connecting, it receives replay_reset and closes. Idle streams send SSE comment heartbeats about every 15 seconds. A disconnected client leaves research running.

~~~text
id: 4
event: tool_started
data: {"id":4,"run_id":"66ba5531040648f8a79191a06712bc88","timestamp":"2026-12-09T00:00:00Z","type":"tool_started","description":"The research engine dispatched a tool.","metadata":{"tool":"market_data","step":1,"hypothesis_count":null}}
~~~

Event text comes from fixed messages. Metadata is restricted to allowed tool names, step numbers, and hypothesis update counts. The stream carries no planner prompts, raw proposals, model reasoning, provider bodies, credentials, or estimated progress percentages.

Cancellation checks guard research steps, model attempts, tools, and provider request boundaries. The backend preserves observations that complete within the deadline, then produces a deterministic partial report when observations are available. An already-started synchronous call, including a library call with internal I/O, may continue until it returns. The status stays cancellation_requested during that time. RunDetail reports operation_in_flight while a runner helper is still active. The active-run slot stays reserved even if the runner deadline expires while a helper call is draining. The underlying deadline still rejects late results. Normal shutdown requests cancellation and waits for active synchronous operations to drain. A forced shutdown is recovered as interrupted on restart.

## Visualization and settings

RunDetail exposes the original question, interpreted research scope, status, stop reason, safe error code, and persisted usage. The M6 report carries supported and disputed findings, research leads, unverified hypotheses, unresolved questions, citations, provenance, coverage, and limitations. Evidence IDs and their hypothesis associations come from the validated research state. The hypotheses' proposed associations are distinct from supported findings.

MarketMetric carries requested and effective dates, stock and benchmark endpoints and returns, relative performance in percentage points, aligned session count, provider, feed, adjustment, and coverage warnings. Price series are emitted only when supported market evidence includes actual saved bars. A benchmark capture containing endpoints alone yields endpoint metrics. Evidence-only requests return an evidence-focused result and can omit metrics and series. No chart requests additional market data.

Usage includes elapsed engine time through its stop decision, tool and model-call counts, reported tokens and provider calls, search and extraction attempts, and reserved and reported search credits when available. The status endpoint reads the local credit ledger in read-only mode. Configured and credential-present fields describe configuration. Reachability and verification remain null when unprobed. The Tavily free-only field describes the existing local free-only setting. Health, settings, overview, history, and report downloads make zero external provider calls.

## Local security and frontend handoff

Run on loopback with proxy headers and access logs disabled. Accepted Host names are localhost, 127.0.0.1, and [::1]. Browser origins are explicitly allowlisted for the future local frontend on port 3000, along with same-origin local requests. Mutations validate Origin and reject cross-site fetch context without an Origin. Credentialed CORS is disabled. JSON request bodies are limited to 16 KiB and errors suppress submitted values. Reports are tied to validated run IDs and resolved artifact paths. The existing Ollama, Alpaca, SEC, DOJ, Tavily, source, and budget safeguards remain in the engine. Exposing the service beyond loopback requires a separate security review.

For M8B, generate types from OpenAPI, keep overview cards and filtered session lists in sync, and refresh RunDetail after a terminal SSE event. Close EventSource at a terminal event, retain the last event ID across reloads, and handle an empty terminal replay by consulting RunDetail. Track the three state dimensions independently. Show the clarification action even for a read result and keep cancellation pending until the server reports cancelled. Render validated structured data and sanitize Markdown when rendering it as HTML. Use the run-bound report endpoint for downloads. See the [approved M8 design](m8_design.md).

## Validation

### Offline test suite

465 passed, including 449 existing tests and 16 M8A checks. New checks cover service isolation, concurrent transaction reservation, restart and interrupted-state recovery, cancellation and deadline draining, overview overlap, clarification, artifacts, exports, API validation, security, and provider-free status retrieval.

### Dependency check

pip check reported no broken requirements.

### M5.1 frozen evaluations

11/11 passed.

### M6 report evaluations

13/13 passed.

### M7B frozen evaluations

10/10 passed.

### Real HTTP smoke test

The smoke harness launched Uvicorn in a child process on a temporary loopback port with an actual temporary SQLite database. It ran the existing engine against scripted model and provider fixtures. It verified session creation, run acceptance, live and replayed SSE, typed findings, Needs review and read transitions, both report formats, awaiting input, heartbeat and disconnect behavior, in-flight cancellation, and conflict rejection. It stopped the API process, started a fresh one, and retrieved the persisted conversation, result, review state, and original report.

Run the checks from the AlphaScope repository.

~~~powershell
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -q
.\.venv\Scripts\python.exe -B -m pip check
.\.venv\Scripts\python.exe -B evals\run_evals.py --mode offline --expectations m5.1
.\.venv\Scripts\python.exe -B evals\run_report_evals.py --mode offline
.\.venv\Scripts\python.exe -B evals\run_evals.py --mode offline --expectations m7b
.\.venv\Scripts\python.exe -B -m examples.local_api_smoke
~~~

M8A used offline fixtures for research. Live provider validation remains the accepted M7B baseline and the planned M8C end-to-end work.
