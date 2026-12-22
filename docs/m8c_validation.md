# AlphaScope M8C research reliability validation

## December 16, 2026 final live acceptance

**M8C remains partially accepted (5/6). Scenario E failed.** AlphaScope correctly withheld an upcoming date. It reached no NVIDIA source and produced no supported finding, so it could not give a useful qualified answer. The outcome says nothing about whether NVIDIA has announced a date.

After explicit user confirmation that Tavily PAYGO was disabled, the existing acceptance runner passed its Researcher plan, usage and headroom checks. A fresh FastAPI process loaded the corrected engine with an isolated session store and the existing ledger. Edge submitted “When is NVIDIA's next earnings call?” once from Overview in the production frontend. The browser sent one run POST. There was no retry or switch to experimental Configuration E.

| Acceptance check | Observed result |
| --- | --- |
| Company and intent | Passed. The goal identified NVIDIA and its next earnings call with event reference date December 16, 2026. No historical cutoff or price request was used. |
| Primary sources and useful findings | Failed. The search requested one result. The only lead was [AInvest’s Q1 FY27 article](https://www.ainvest.com/news/nvidia-announces-q1-fy27-earnings-call-20-2604). Extraction returned no text. No issuer calendar or notice was investigated. |
| Capacity and replanning | One of five URL slots was used. Two equivalent search proposals were blocked before dispatch. The agent stopped with two searches and three reservations still available under the run caps. It never used that capacity for a distinct issuer lookup. |
| Event year, call versus release, and confirmation | The snippet explicitly places the prior call on May 20, 2026 despite the FY27 label. It remained a lead. No usable extract reached event-year validation. No release estimate, call estimate or official schedule was established. These distinctions remain untested on live extracted evidence. |
| Citation and provenance | Citation 1 matches the single live search record and supports discovery only. The coverage panel labels April 29, 2026 “Published” although Tavily’s date can reflect an update. The citation itself has no verified publication date. |
| SSE and frontend | Passed for activity and outcome. The browser received 11 ordered events over HTTP 200 `text/event-stream`. SQLite matched all 11. The UI showed Completed, Insufficient evidence, Research goal unresolved and No supported findings, with no chart. Tool completion indicated a returned response even when the page was unavailable. |
| Exports and persistence | Passed. The downloaded Markdown matched the endpoint and saved file byte for byte. Parsed JSON matched RunDetail, the report endpoint and the saved report. Both formats agreed on scope, limits, evidence, summary, lead, gap, URL and stop explanation. Reload restored the same unread run and identical downloads. |

Configuration D used 4/8 steps, 2/8 tools, 5/12 Qwen3 8B requests and 28.61/240 seconds at 4,096 context tokens. Ollama reported 7,627 input and 604 output tokens. The stop reason was `repeated_action`, evidence was `insufficient` and `goal_satisfied=false`. Tavily reported one search credit and zero extraction credits. Two local reservations increased the December UTC ledger from 20 to 22 of 1,000. The per-run ceiling remained five.

All 521 backend tests, 15 frontend unit tests, four fixture Playwright tests and 34 frozen evaluations passed. See the [M8C.1 live trace and follow-up](m8c1_validation.md#december-16-live-trace) for the remaining discovery breadth and productive replanning work. Future evaluations should put a valid issuer notice below an inaccessible first result and measure whether the agent finds it or makes a distinct issuer search after the failed extraction. No additional live run is authorized.

### December 16 browser captures

![Edge receiving search and extraction activity before completion](m8c_validation/m8c-final-activity.png)

![Reloaded result showing insufficient evidence, an unresolved goal and the single discovery lead](m8c_validation/m8c-final-reload.png)

## Original NVIDIA run

The original browser question was “How’s NVIDIA’s stock goes?” The persisted run and its artifacts were inspected before implementation. The SQLite and live GET response agreed on completed execution, partial evidence, reviewed, and repeated_action. The M6 report had zero supported findings, zero market metrics, and goal_satisfied=false.

Qwen3 8B recognized NVIDIA as the company but classified the question as other. The goal contained neither a ticker nor a requested price period. The first two tool steps were a successful Tavily search and extraction of three discovered sources. They yielded discovery leads and bounded excerpts. Those observations did not establish a stock return. There were no market-data requests, prices, market-provider errors, or hypotheses. The next two proposed searches had the same canonical fingerprint as the first and were blocked without provider calls. The original trace retains proposal metadata and the canonical fingerprint for those blocked attempts. It does not retain the raw blocked query text.

The immediate cause was the incorrect goal type combined with missing identity and date normalization. The planner then selected web discovery and repeated an equivalent search. Duplicate protection behaved as intended. The run finished in 48.86 seconds with five model requests, 10,584 input tokens, 679 output tokens, two executed tools and two provider calls. All structured generations validated with normal termination. The trace does not establish a context overflow or generation truncation as the cause. It also does not establish what Alpaca would have returned, because the run never called it.

The API and report carried the engine outcome accurately. The old green completion treatment could imply a successful answer because the detail pane displayed completion and evidence without a separate goal label. The updated pane gives goal satisfaction its own status and presents a clear no-supported-findings state. The original database, state, and reports remain available.

## Changes and interpretation rules

The model still extracts the research goal and proposes the next step. A narrowly scoped domain policy recognizes common daily-performance phrasing, including colloquial stock questions, gain or loss phrasing, and simple two-security comparisons. It drops unsupported causal directions on plain performance requests. The policy verifies known public company names against a small US listing alias set. The set covers NVIDIA, Apple, Tesla, Microsoft, and AMD. Google and Alphabet require a share-class choice when the question does not specify GOOGL or GOOG. Unsupported or ambiguous identities require clarification. The listing symbols were checked against [public exchange filings](https://www.sec.gov/file/34-107027#page=7) and [Alphabet’s annual report](https://www.sec.gov/Archives/edgar/data/1652044/000130817926000344/goog014907-ars.pdf#page=5).

Clear daily-performance requests with no period use the 30 inclusive calendar days ending on the previous eligible date. An explicit as-of cutoff can end that default earlier. The factual “past month,” “recently,” and “lately” paths use the 30 calendar days ending yesterday. “Last month” uses the previous calendar month. The existing explicit week, month-to-date, N-day, and causal recently policies remain available. Two explicit ISO dates take precedence over model-suggested dates. Conflicting or ambiguous periods ask for clarification. Reports distinguish requested from observed trading dates and describe the selected default. The board shows the provider retrieval date. The data describe historical daily closes, and explicit requests for a live quote ask for a historical scope.

On a recognized performance question with complete scope, the planner can repair a valid but off-scope proposal to an unattempted market-data action. It uses the existing argument validation, dispatch, budget, and evidence checks. Equivalent requests, including failed attempts, remain blocked. The existing closing-price and aligned-benchmark calculations provide the metrics. Two named securities use the existing stock-versus-benchmark contract. Arbitrary multi-security baskets remain outside that contract.

A supported observation is required to establish a price move. In the new loosely scoped causal path, a contradictory move can trigger clarification before hypothesis generation. An evidence-free execution can finish with a partial or unresolved result. The comparison board displays a return figure for endpoints and a historical chart when saved bars support it. The agreed Enter and Shift+Enter composer behavior was recorded in m8_design.md for later work.

## Offline verification

- Pre-change Python baseline measured 466 passing tests.
- With M8C, the Python suite passed 486 tests, including 20 natural-language, scope, false-premise, error, and duplicate-recovery cases.
- M5.1 frozen evaluations passed 11/11. M6 reports passed 13/13. M7B frozen evaluations passed 10/10. pip check passed.
- Frontend strict type checking, lint, and the production build passed. All 15 unit tests passed, including the original 14 and the new test for unresolved research on a completed execution. The three existing fixture-backed Playwright tests passed. Their listeners used IPv6 loopback for the frontend and port 8010 for the fixture API so the user's servers stayed available.
- The M8A HTTP smoke test passed. The existing CLI replayed a validated saved run and exported its deterministic JSON report.

## Live preflight and budget

Settings showed Qwen3 8B through Ollama with a 4,096-token context, 512-token generation limit, temperature zero, and a 60-second attempt timeout. The existing run budgets allow five steps, five tool calls, eight LLM requests and 180 seconds. Tavily is configured for up to five reserved credits per run and 1,000 per UTC month. The starting local December reservation ledger showed 16. The documented read-only usage endpoint returned Researcher, 12 of 1,000 used, zero PAYGO usage and no numeric PAYGO limit. The endpoint does not verify the dashboard switch. Prior milestone history documents a previous manual confirmation. Tavily search and extraction were gated on current confirmation for the initial acceptance cohort. See [Tavily Usage](https://docs.tavily.com/documentation/api-reference/endpoint/usage) and [Tavily free-plan rules](https://help.tavily.com/articles/8298987937-billing-credits-usage-limits).

The initial acceptance ceiling was six research runs and ten newly reserved Tavily credits. Only scenario E can use Tavily in the acceptance harness, with up to five credits and the existing monthly ledger. A, B and D use the configured read-only Alpaca SIP historical data path, which enforces the free historical cutoff. C and F are expected to stop before external retrieval. No brokerage or latest-price endpoint is used. See [Alpaca historical SIP eligibility](https://docs.alpaca.markets/us/v1.1/docs/market-data-faq).

## Live application results

The initial cohort reached its six-run cap. The original NVIDIA question passed on its one post-diagnosis retry. Scenario E was initially skipped and was later tested under the separate authorization recorded below.

| Scenario | Actual browser result | Ollama requests | Alpaca calls | Tavily reserved |
| --- | --- | ---: | ---: | ---: |
| A, first M8C attempt | Failed acceptance. NVDA resolved and one price result was saved. Qwen incorrectly assigned causal_price_move and a rise premise even though the user gave no direction. The observed decline led to awaiting clarification with supported prices. | 2 | 1 | 0 |
| A, bounded retry | Passed. NVDA resolved to a factual price question and obtained 21 adjusted closing observations from November 9 to December 8, 2026. Endpoints of 178.38 and 129.86 yielded −27.20%. The engine reached goal_satisfied. | 2 | 1 | 0 |
| B, AAPL over the past month | Passed. The explicit phrase resolved to the 30 completed calendar days. The engine returned +1.04% from 350.42 to 354.05 across 21 saved observations. | 2 | 1 | 0 |
| C, Google dropping | Passed. The workspace asked the user to choose GOOGL or GOOG. No direction was treated as an observed fact and no external provider was contacted. | 1 | 0 | 0 |
| D, NVIDIA and AMD comparison | Passed. The existing aligned comparison used 21 sessions. NVDA returned −27.20% and AMD returned −17.62%, yielding −9.58 percentage points relative. | 2 | 2 | 0 |
| E, NVIDIA’s next earnings call | Initially skipped live. The read-only usage endpoint confirmed plan and headroom but could not verify the dashboard PAYGO setting. The offline scope case kept the question in company-event research, and M7B's frozen announcement case still passed. | — | — | — |
| F, unspecified stock | Passed. The frontend displayed “Which ticker or share class should be analyzed?” and Needs review increased. No external provider was contacted. | 1 | 0 | 0 |

The first M8C acceptance failure was different from the original persisted failure. It showed that correct ticker and date resolution alone still allowed Qwen to invent a direction. The saved goal's rise premise was replayed with deterministic fixtures before changing the normalization and running the single live retry. The retry returned the same observed price endpoints with a sufficient factual result.

The browser received real SSE activity, loaded financial results and sources, downloaded both server reports, marked A as read, and restored the result after reload. The daily bars displayed for A and B matched the saved observation series point for point. Endpoint values and percentage returns agreed across SQLite-backed RunDetail, saved tool results, UI, and exports. For D, the first test assertion compared the detailed adjustment methodology label to the short account mode. The saved result was reopened in a browser with research disabled, and the corrected check verified the actual comparison without repeating the provider request.

Observed prices come from historical Alpaca SIP data with full available adjustment. The reports disclose that calendar completeness is unverified. The figures record the requested and effective interval, and the application handles uncertainty independently from completion. The hypothesis workflow was covered by the existing fixture browser cohort and the offline causal regression.

The six runs used ten local model requests and five historical Alpaca calls. They made zero Tavily search or extraction calls and reserved zero new search credits. There was no per-run Tavily usage receipt. The read-only account preflight is separate from research usage. The original NVIDIA session's two earlier reservations and one reported credit predate M8C acceptance and are excluded from these totals.

Unknown issuer aliases, ambiguous share classes, arbitrary baskets, and real-time quotes remain outside the verified stock lookup scope. The detailed trading-day cutoff and later live event result are recorded below.

### Browser captures

The screenshots were taken from the actual browser application and delivered as separate artifacts. m8c-original-nvidia.png shows the preserved original result in the corrected UI. m8c-a-failed.png captures the first M8C run's unnecessary clarification, and m8c-a.png captures the successful retry. m8c-b.png shows AAPL and its saved historical chart. m8c-c.png shows the share-class clarification. m8c-d.png shows the persisted benchmark comparison. m8c-f.png shows the missing-identifier clarification.

## December 9, 2026 final acceptance

**December 9 decision — partial acceptance.** Five of the six scenarios passed. Scenario E exercised the live application but failed source selection and event-date validation. The run did not assert a next-call date. One live run was authorized and used after the user explicitly confirmed that Tavily PAYGO was off. The existing per-run and monthly safeguards remained active.

[M8C.1 validation](m8c1_validation.md) records the follow-up investigation, offline corrections, and A–E budget comparison for Scenario E, including the local-only inference experiment. The December 16 result is recorded at the top of this document.

### Scenario E live browser result

The question “When is NVIDIA's next earnings call?” was submitted once from the new-research composer in the actual AlphaScope frontend against the local API. The isolated session used the configured Ollama model and the existing Tavily reservation ledger. AlphaScope identified NVIDIA and used the non-price research path. It autonomously executed a web search, extracted five discovered URLs, and executed two more searches. The fifth planning step proposed another extraction, which validation blocked for an invalid evidence reference. The run stopped at the five-step planning limit after 52.87 seconds with six Ollama requests. The completed execution had partial evidence and an unresolved goal.

| Check | Result |
| --- | --- |
| Company, intent, and tools | Passed. The app used company-event web research without calling the stock-price provider. |
| Discovery and extraction | Passed for live retrieval. Three searches and one five-URL extraction produced four attributed findings and 14 discovery leads. |
| Official-source priority and date validation | Failed. The third-quarter release appeared as an issuer search snippet and remained a discovery lead. Extraction covered third-party results. The report included a historical February 25 announcement with its year missing from the excerpt and left the next-call date unresolved. |
| Evidence and citations | Partial. The four findings link to the extracted third-party sources. A historical call excerpt and an unrelated revenue excerpt appeared among the findings. An estimate and an issuer-supported schedule were both absent from the answer. |
| SSE and research board | Passed. The browser showed incoming research activity while the run was active. The Evidence tab showed source-based findings and no financial chart. |
| Exports and persistence | Passed. The downloaded JSON matched the API RunDetail report, and the downloaded Markdown matched the report endpoint byte for byte. The saved Markdown and JSON agreed on the question, evidence status, unresolved summary, stop explanation, all four findings, the open question, and all 13 citation URLs. Reload restored the same result and export data. |

Tavily reported one credit each for three searches and one extraction. The local ledger reserved four credits for those calls and increased from 16 to 20 for the UTC month. The final proposal made no provider call and reserved no credit. The planning limit ended the run with one credit left under the authorized ceiling. The read-only usage preflight was separate from research usage.

### Source and date verification

- **Citation 1 — MEXC.** The excerpt accurately attributes a statement that the date was unconfirmed, but drops the surrounding late-February 2027 estimate. The page labels that estimate as unofficial. The provider date was December 2, 2026, which matches the page header. The article body separately labels November 26 as its update date. Both refer to the page, while the expected call falls in 2027. [MEXC earnings article](https://www.mexc.com/learn/article/nvidia-earnings-date-time-results-history)
- **Citations 2–4 — Public, Investing.com, and Lines.** NVIDIA's own release confirms November 17, 2026 as the prior Q3 FY2027 call and confirms the $2.68 non-GAAP EPS referenced by Public. The Investing.com excerpt refers to the February 25, 2026 call for FY2026, announced by NVIDIA on January 28, 2026. The Lines revenue excerpt does not establish a call date. [Public earnings page](https://public.com/stocks/nvda/earnings), [Investing.com article](https://au.investing.com/news/company-news/nvidia-to-host-q4-and-fiscal-2026-earnings-call-on-february-25-93CH-4228249), [Lines article](https://www.lines.com/prediction-markets/tech/what-will-nvidia-say-during-their-next-earnings-call-20260826), [NVIDIA prior call announcement](https://nvidianews.nvidia.com/news/nvidia-sets-conference-call-for-fourth-quarter-financial-results-6916259), [NVIDIA Q3 FY2027 results](https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Announces-Financial-Results-for-Third-Quarter-Fiscal-2027/)
- **Citation 8 — NVIDIA Investor Relations.** The November 17 release refers to a future Q4 and full-year FY2027 call without scheduling it. Separately from the AlphaScope run, the issuer's financial reports and event listings were checked on December 9. No official date for that call was found in the issuer material reviewed. NVIDIA's October 28 notice confirms November 17 as the previous call date. These independent checks did not consume Tavily credits. [NVIDIA Q3 FY2027 results](https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Announces-Financial-Results-for-Third-Quarter-Fiscal-2027/), [NVIDIA financial reports](https://investor.nvidia.com/financial-info/financial-reports/), [NVIDIA events](https://investor.nvidia.com/events-and-presentations/events-and-presentations/default.aspx), [NVIDIA October 28 notice](https://nvidianews.nvidia.com/news/nvidia-sets-conference-call-for-third-quarter-financial-results-6928873)

### False-premise and cutoff verification

The existing deterministic regression `test_measured_rise_refutes_causal_decline_before_search_or_hypotheses` covers a resolved security. For “Why is NVIDIA dropping lately?” the normal runner resolved NVIDIA to NVDA and sent one market-data request to the fixture. Adjusted closes rose from 100 to 106 across three observations. The report explicitly said the observations contradicted the question's assumed direction, retained the +6.00% return, and stopped for clarification without web research or a causal hypothesis. This was confirmed offline without provider calls.

The historical SIP adapter checks the end of the requested calendar date in New York against a 15-minute lag before dispatch. An interval including the current New York date, or the just-ended date during the first 15 minutes after midnight, can therefore be declined before dispatch even when earlier sessions are available. Legacy causal ranges such as “lately” and explicit ranges through today can encounter this guard. Supply completed dates which clear the lag when historical coverage is required. Calendar completeness is still unverified. The existing `test_rejected_input_never_calls_network` cases exercise pre-dispatch rejection. The cutoff behaved as implemented, so no cutoff change or duplicate regression was added.

The full regression rerun passed 486 backend tests, 15 frontend unit tests, three Playwright tests, all 34 frozen evaluations, frontend type checking, lint, production build, the M8A fixture HTTP smoke test, and the Python dependency check. The focused false-premise and pre-dispatch checks passed all five cases.

### Final browser captures

Live SSE activity during the authorized run.

![Scenario E in the Activity tab with incoming SSE events](m8c_validation/m8c-e-activity.png)

Persisted evidence after the reload check.

![Scenario E in the Evidence tab with partial evidence and an unresolved goal](m8c_validation/m8c-e.png)

## Reproduction and handoff

From the repository root, run the backend checks offline.

~~~powershell
.\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider
.\.venv\Scripts\python.exe -B -m pip check
.\.venv\Scripts\python.exe -B evals\run_evals.py --mode offline --expectations m5.1
.\.venv\Scripts\python.exe -B evals\run_report_evals.py --mode offline
.\.venv\Scripts\python.exe -B evals\run_evals.py --mode offline --expectations m7b
.\.venv\Scripts\python.exe -B -m examples.local_api_smoke
~~~

Install the frontend dependencies with `npm --prefix frontend ci`. Run `npm --prefix frontend run check:types`, `npm --prefix frontend run lint`, `npm --prefix frontend test`, `npm --prefix frontend run build`, and `npm --prefix frontend run test:browser`. The checked-in fixture browser suite uses its default ports as documented in M8B.

To exercise the live cases with the same application code, start the isolated acceptance API from the repository root with a new directory under the ignored outputs folder.

~~~powershell
.\.venv\Scripts\python.exe -B -m examples.local_m8c_acceptance --data-dir outputs\local-api\m8c-acceptance --port 8010
~~~

Build and start the frontend from the repository root in a second terminal. Use port 3000 and the existing M8A CORS allowlist.

~~~powershell
$env:NEXT_PUBLIC_ALPHASCOPE_API_ORIGIN = 'http://127.0.0.1:8010'
npm --prefix frontend run build
npm --prefix frontend start
~~~

Enter each exact question from the acceptance runner's QUESTIONS table once from Overview. Inspect the selected run, both report exports, its saved state, and the board figures. The optional --tavily-confirmed flag launches the E-only mode after current free plan and PAYGO confirmation. Use a separate fresh directory for that phase and verify the authorized budget before any additional research.

The December 9 and December 16 authorizations are both spent. Scenario E still requires a useful issuer-backed result and correct handling of historical and estimated dates. Enter-to-submit and Shift+Enter for a newline remain in the deferred UX backlog in m8_design.md.
