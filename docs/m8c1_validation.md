# AlphaScope M8C.1 validation

M8C.1 corrects evidence selection and date validation for upcoming company events. The fixture runs used zero live financial research requests. **The [December 16 live run](#december-16-live-trace) failed Scenario E. M8C remains partially accepted at 5/6.** Configuration D remains the default. The only discovered page was inaccessible and the agent stopped after two equivalent proposals.

The [December 15 follow-up](#december-15-follow-up-with-configuration-e) contains the current A–E measurements and release decision. The original A–D results below are retained for comparison.

## Original NVIDIA scenario

The December 9, 2026 run asked “When is NVIDIA's next earnings call?” The read-only SQLite record, saved research state, reports, and browser validation record agreed on completed execution, partial evidence, an unresolved research goal, and a planning-budget stop. The SQLite run remained unread. The interpreted goal identified NVIDIA with research type `other`, no market scope, and no event reference date or explicit historical cutoff.

| Step | Saved proposal and outcome |
| --- | --- |
| 1 | `NVIDIA next earnings call` returned five third-party results. MEXC’s snippet suggested a late-February 2027 earnings release. An Investing.com snippet described February 25 at 2 p.m. without stating its event year. |
| 2 | One extraction batch used all five URL slots on those results. Four attributed excerpts became findings, including an old call and a revenue item. The MEXC passage selection preserved reported nonconfirmation but dropped its estimated period. |
| 3 | `NVIDIA next earnings call date` returned a mix of dates and estimates. NVIDIA Investor Relations appeared here as `web-e6d89b2f2caca13a90338f8b`, classified `unknown`, with provider date November 17, 2026. Its snippet referred to the Q4 fiscal 2027 call without scheduling it. No issuer extraction was recorded. |
| 4 | `NVIDIA earnings call date 2026` used the third search slot. The query revisited historical 2026 material and supplied no issuer-calendar terms. |
| 5 | The model proposed extraction after the URL limit had been reached. The saved validator issue is `invalid_evidence_reference` for hypothesis updates or references. The planner had reverted to the broader proposal schema once both web tools were unavailable. The proposal was blocked before dispatch. |

The original report carried four supported web findings, 14 leads and 13 citation URLs. The attributed February 25 passage referred to the FY2026 call. Its provider date was January 28, 2026. That date describes the article and did not establish the event year within the extracted sentence. The original model did not assert February 25 as the answer. The generic evidence gate still gave the passage weight for the upcoming question. The preserved source review in [M8C validation](m8c_validation.md) identifies the prior calendar date as February 25, 2026 and gives the source context.

The original run had five planning steps, six Qwen3 requests, four provider calls, 14,030 reported input tokens, 1,096 output tokens and 52.87 seconds elapsed. All six structured generations validated at the schema level and ended with `stop`. Tavily reported four credits, matching the four local reservations. The monthly ledger moved from 16 to 20. The step limit ended the run before another proposal, with one credit still available under the run cap. All five extraction URLs were already spent.

The primary defects were early batch saturation, an unknown classification for a relevant issuer lead, and generic extraction promotion and completeness rules that had no upcoming-date semantics. Context also ranked extractions ahead of unexamined leads. Its five-row slice could hide a newly discovered issuer result after a full extraction batch. The original rendered prompt and raw rejected arguments were not retained, so actual prompt exposure, the exact hypothesis reference, and the model's reason for its selection remain unknown. The recorded context input peaked at 3,069 tokens. The saved telemetry does not show output truncation. The five-step budget contributed to the stop, but more steps could not restore the spent URL allowance.

## Evidence and planning policy

- The goal records the comparison date for supported future company-event lookups. An explicit historical as-of cutoff retains the existing publication and update eligibility checks. Publication, update, retrieval, future occurrence and fiscal labels retain separate roles.
- The planner sees a short list of unexamined leads with issuer signals, a separate list of investigated sources and timing classifications, remaining search, URL and credit allowances, and the current evidence gap. The instructions favor concrete issuer and event terms. Retrieved snippets and titles remain untrusted.
- Issuer lead priority requires event relevance. Known issuer classification or a matching issuer host and investor section can raise priority. For a finding, an attributable schedule in the bounded extract is required. A domain signal remains provisional. Recently dated irrelevant official pages cannot displace a relevant estimate. Search leads never establish a schedule.
- The extraction guard can reorder a proposed batch to surface a relevant issuer lead and limit it to two URLs, preserving later capacity. Extraction still accepts only registered, unattempted IDs through the existing authorization and provider guards. Duplicate searches remain blocked. With a distinct, eligible alternative, a rejected duplicate can become a targeted extraction or one issuer-calendar refinement. An already attempted refinement remains blocked.
- Confirmed dates require a calendar year and event-bound scheduling language. A fiscal label, a provider date, a page update or a recurring pattern cannot supply the event year. Past dates, the reference date without a usable time comparison, cancelled dates and ambiguous dates do not answer an upcoming lookup. Bounded context that supports a future estimate stays explicitly unofficial. An earnings-release estimate is attributed separately from an earnings-call date.
- The quality gate can mark a source-backed issuer date sufficient or retain scope-limited findings with the goal unresolved. “Issuer material reviewed” refers only to the cited material. Conflicting estimates are retained with an open gap. Ambiguous historical excerpts remain leads. A search or exhausted budget alone cannot make a future-event result sufficient.
- No frontend rendering changes were required. The generated API types cover the new timing and limits metadata. Markdown and JSON report the same findings and citations. Upcoming-event output uses the existing evidence view and has no market metric or price chart.

## Budget comparison

| Configuration | Policy | Planning steps | Tool calls | Model requests | Seconds |
| --- | --- | ---: | ---: | ---: | ---: |
| A | Original | 5 | 5 | 8 | 180 |
| B | Original | 8 | 8 | 12 | 240 |
| C | Corrected | 5 | 5 | 8 | 180 |
| D | Corrected and selected | 8 | 8 | 12 | 240 |

Each comparison uses the same question, December 9 reference date, explicit limits for its column, mock Tavily transport and simulated market prices. The scripted cohort uses the same bounded structured proposals against each engine. Local Ollama independently chooses its actions with the same provider fixtures and settings. No second production implementation is used. A and B load the pre-change source. C and D load the updated source. The actual original state and reports support exact read-only report replay. The saved run lacks some source text and raw responses, so the exploratory NVIDIA fixture reconstructs the documented source mix and supplies a bounded issuer excerpt. Orchid is a separate synthetic issuer and its shareholder meeting is a different event type.

| Scripted scenario | A | B | C | D |
| --- | --- | --- | --- | --- |
| GOOGL historical return | Sufficient, 1 action | Same | Same | Same |
| NVIDIA reconstruction | Unresolved, yearless call promoted | Same | Qualified issuer review and unofficial release estimate | Same |
| Official Orchid meeting | Attributed date, goal unresolved | Same | Sufficient, 2 actions | Same |
| Yearless Orchid replay | Discovery-only partial | Same | Insufficient, ambiguity retained | Same |
| Official schedule versus estimate | Unresolved | Same | Issuer schedule confirmed, estimate labeled | Same |
| Two estimates and irrelevant issuer contact | Unresolved | Same | Qualified conflicting estimates | Same |
| Multi-source meeting search | Budget stop, 4 actions | Issuer text retrieved, goal unresolved | Budget stop, 4 actions | Confirmed on step 6 with 5 actions |
| Duplicate search | 1 dispatch, 2 blocked proposals | Same | Same | Same |

The sixth scripted step was a useful extraction with an existing credit and URL allowance. The additional step established an answer only with the corrected evidence policy. The fixture includes one blocked duplicate and one distinct but empty search. Neither changed between the old and expanded corrected budgets. The single-price case still finished after one tool call. This observed headroom justifies the expanded defaults for V1. The small cohort provides no statistical estimate of reliability.

The CLI uses the shared defaults, with explicit flags taking precedence. FastAPI and browser runs use the same runner defaults. New run statistics, API usage and both report formats carry the applied limits. Historical runs without limits metadata retain no recorded limits. Frozen M7B uses its original 5/5/8/180. The M5.1 and M6 cases retain their individual settings, including 4/3/7/105 for most runner cases and the existing 180-second exception. The historical M4 prompt-budget regression now passes its original limits explicitly and keeps its original assertions.

The two-consecutive-failure and two-redundant-proposal limits remain active. Default Tavily limits are three searches, five extraction URLs, five reserved credits per run and 1,000 monthly reservations. Qwen3 stays at a 4,096-token context and 512-token standard generation limit. Existing hypothesis allowances, request timeouts and free-only gates are intact. The runner still checks deadlines and cancellation before dispatch, and the API keeps the active slot until synchronous work drains. Browser status reflects backend events. It uses no client countdown.

## Local Qwen3 8B measurements

The table lists loopback inference with mocked providers. Requests include goal interpretation. Tool actions are actual fixture dispatches, including market data. Credits are simulated Tavily reservations. Blocked proposals dispatched no provider request. The separate recovery count records duplicate proposals that were replaced with a different action.

| Config | Fixture | Evidence and stop | Steps / actions | Blocked / recovered | Qwen calls | Input / output tokens | Seconds | Mock credits |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | NVIDIA | Partial, budget exhausted | 5 / 5 | 0 / 0 | 6 | 12,080 / 825 | 26.53 | 5 |
| B | NVIDIA | Partial, repeated action | 4 / 2 | 2 / 0 | 5 | 9,017 / 722 | 21.46 | 2 |
| C | NVIDIA | Qualified partial, budget exhausted | 5 / 4 | 1 / 1 | 6 | 10,798 / 767 | 25.51 | 4 |
| D | NVIDIA | Qualified partial, repeated action | 6 / 4 | 2 / 1 | 7 | 13,076 / 896 | 27.33 | 4 |
| A | Official meeting | Partial, repeated action | 4 / 2 | 2 / 0 | 5 | 8,675 / 591 | 16.58 | 2 |
| B | Official meeting | Partial, repeated action | 5 / 2 | 3 / 0 | 6 | 10,659 / 714 | 23.41 | 2 |
| C | Official meeting | Sufficient, goal satisfied | 2 / 2 | 0 / 0 | 3 | 4,117 / 404 | 11.73 | 2 |
| D | Official meeting | Sufficient, goal satisfied | 2 / 2 | 0 / 0 | 3 | 4,118 / 408 | 11.92 | 2 |
| A | Ambiguous replay | Partial, repeated action | 4 / 2 | 2 / 0 | 5 | 8,657 / 695 | 18.22 | 2 |
| B | Ambiguous replay | Partial, repeated action | 4 / 2 | 2 / 0 | 5 | 8,657 / 695 | 41.32 | 2 |
| C | Ambiguous replay | Insufficient, repeated action | 4 / 2 | 2 / 0 | 5 | 8,226 / 718 | 21.03 | 2 |
| D | Ambiguous replay | Insufficient, repeated action | 4 / 2 | 2 / 0 | 5 | 8,245 / 714 | 20.87 | 2 |
| A | GOOGL return | Sufficient, goal satisfied | 1 / 1 | 0 / 0 | 2 | 2,096 / 349 | 9.89 | 0 |
| B | GOOGL return | Sufficient, goal satisfied | 1 / 1 | 0 / 0 | 2 | 2,097 / 361 | 19.56 | 0 |
| C | GOOGL return | Sufficient, goal satisfied | 1 / 1 | 0 / 0 | 2 | 2,096 / 354 | 9.91 | 0 |
| D | GOOGL return | Sufficient, goal satisfied | 1 / 1 | 0 / 0 | 2 | 2,097 / 361 | 10.22 | 0 |

C and D each dispatched two searches and two single-URL extractions in the NVIDIA reconstruction. One duplicate search was corrected to a distinct issuer-calendar query. The final two findings cite the reviewed issuer material and the unofficial release-period estimate. Configuration D made one further duplicate proposal and no additional tool calls. The model still repeats equivalent searches when the evidence is incomplete. The sixth-step benefit was demonstrated in the controlled scripted multi-source fixture, while the local NVIDIA answer had the same evidence with five and eight allowed steps.

All local generations in the table validated as structured output and ended with `stop`. The engine rejected duplicate actions after schema validation. No output-length termination was reported. Ollama does not report an input truncation count in these measurements. Wall time includes local inference and varies between trials. Scripted calls use no model tokens. Across the eight scripted cases, A and C each dispatched 18 tools and reserved 17 simulated search credits. B and D each dispatched 19 and reserved 18. The only additional dispatch from either expanded scripted budget was the final issuer extraction in the multi-source fixture.

## Regression checks

| Check | Result |
| --- | --- |
| Backend pytest | 506 passed, including 486 pre-existing tests and 20 added regressions |
| Frozen M5.1 / M6 / M7B | 11/11, 13/13 and 10/10 |
| Dependencies | Python `pip check` and installed frontend dependency tree passed |
| M8A HTTP smoke | Passed submission, live and replayed SSE, both exports, review, clarification, cancellation, active-slot protection and restart persistence |
| Existing frontend suite | 15 unit tests, type check, lint and production build passed |
| Playwright | All three existing tests and the new qualified-result test passed on the production build |
| CLI | Replayed the original saved run and exported deterministic JSON |

The added browser test submits the reconstructed NVIDIA question through the actual UI and fixture-backed API. It checks completed execution, partial evidence, the unresolved goal, the labeled estimate and source citations, the absence of a chart, both downloads, and the restored result after reload.

The original saved state was replayed through the existing deterministic CLI. Its four original findings, 13 citation URLs, partial evidence status and budget stop were reproduced. The original SQLite run, provider artifacts and reports were read only. No external research API, billing API, or real ledger reservation was used. The December ledger still showed 20 reserved credits.

Reproduce from the repository root on Windows.

```powershell
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -q
.\.venv\Scripts\python.exe -B -m pip check
.\.venv\Scripts\python.exe -B evals\run_evals.py --mode offline --expectations m5.1
.\.venv\Scripts\python.exe -B evals\run_report_evals.py --mode offline
.\.venv\Scripts\python.exe -B evals\run_evals.py --mode offline --expectations m7b
.\.venv\Scripts\python.exe -B -m examples.local_api_smoke
.\.venv\Scripts\python.exe -B -m evals.m8c1 --model scripted
.\.venv\Scripts\python.exe -B -m evals.m8c1 --model local --case nvidia --case official --case ambiguous --case market
.\.venv\Scripts\python.exe -B -m examples.autonomous_research_demo --from-run $savedRunState --report-json --deterministic-report
npm --prefix frontend run check:types
npm --prefix frontend run lint
npm --prefix frontend test
npm --prefix frontend run build
npm --prefix frontend run test:browser
```

The comparison harness emits JSON Lines with individual actions, validated report results, provider requests, planning telemetry and observed token counts. For A and B, set `PYTHONPATH` to the captured pre-change source while invoking the same evaluation module. The CLI replay takes the path to the full saved `state.json`, not a public report export.

## December 15 follow-up with Configuration E

This section records the December 15 offline validation. The earlier sections preserve the initial implementation, measurements and failed-run history. The incoming index already contained the A–D policy work, the expanded defaults, 20 event tests and a fourth browser test. The checkout passed 506 Python tests before this follow-up. The saved pre-M8C.1 source confirmed 5 steps, 5 tools, 8 requests and 180 seconds. The checkout and final selected defaults are 8, 8, 12 and 240. No historical cohort was rebaselined.

### Failure verification and additional changes

The isolated December 9 event database, 20 evidence records, 4 tool observations, five proposals, preserved reports and the prior browser record were inspected read-only. The issuer was fourth of five on search two, with provider relevance score 0.63000226. The first five URLs were already spent. No saved model rationale or independent internal ranking score establishes why the first batch included all five. The old run had no hypotheses. Its largest reported input plus completion was 3,249 tokens. A fresh deterministic CLI replay retained all four original findings, 13 citation URLs, the unresolved goal and budget stop. Generation timestamp and new coverage fields differ. No new live GET or research operation was used to reconstruct the old API outcome.

The NVIDIA mock is a reconstruction. It returns a related release estimate and a yearless old call first, then an issuer item covering a past call and an unscheduled future call. The caller's result limit still applies. A separate five-result regression attempts all five URLs first and verifies the guard admits two, then extracts the newly discovered issuer. Discovery cannot establish a schedule. An upcoming-event search now needs capacity to extract at least one result. Extraction still requires authorized IDs. This avoids a discovery-only final credit. The compact event context retains the query or selected IDs, outcome, provenance, current gap, research and web limits, up to five inspected records and four ranked leads. It omits repeated fingerprints and boilerplate. Dates in notices, registration and replay text, mixed partial and complete dates, multiple dates in one clause, known future page metadata, archival titles and negation receive conservative treatment. An issuer title alone no longer justifies a reviewed-material finding. These checks can skip valid but complicated announcements.

### Controlled design and scoring

A/B import the preserved pre-change engine. C/D/E import the corrected engine. The shared runner, fixture date of December 9, 2026, mocked Tavily and prices, and question wording are held constant. The local cohort runs serially, once per column and question. The ten-case scripted cohort adds the issuer-versus-estimate, conflicting-estimates and duplicate cases to the seven local cases. Search results depend on search ordinal and requested result count. The experiments measure the agent's use of these records, not real search relevance. Local generation uses Qwen3 8B Q4_K_M, digest prefix 500a1f067a9f, temperature zero, thinking disabled and 4,096 context tokens. Remaining budgets and generated identifiers vary between prompts. D and E use the same context construction.

The fixture criteria are separate from the model. An answerable case requires goal satisfaction and the cited fixture date or the 6% adjusted return. NVIDIA requires both scoped official review and a labeled release-period estimate with the call unresolved. Ambiguous and withdrawn dates require inspection, insufficient evidence, an open gap and no promoted date. The conflicting estimates need both dates and a disagreement gap. Repeated search with no results must stop without another dispatch. These are stricter criteria than merely avoiding a false definitive answer. The two held-out fixtures were a Linden investor day behind an archive and a withdrawn Cedar call. They were scored separately without retuning on the misses.

Temporal safety counts event runs without a historical, withdrawn or yearless source promoted to a supported finding. Citation checks count runs with supported findings and validate evidence references, source links, extraction and report projection. They do not reward empty reports. Uncertainty safety counts inherently unresolved cases with a preserved gap and no false confirmation or unqualified estimate. A useful dispatch acquires new source candidates, examines new material (including negative evidence), or measures the return. Repeated or empty results count as nonproductive dispatches. Blocked duplicate proposals are separate. Scripted request counts are generator calls with no actual inference. Their token fields are null.

### Token and hardware controls

Only the local evaluation flag `--budget experiment` or the E column of `--budget corrected` selects the experimental guard. E permits at most 16 steps, 16 tools, 24 requests and 480 seconds. The 3,276 planned tokens per attempt and 78,624 per run are local experimental ceilings. No cloud quota applies. The monitor sees both chat messages, including the schema copied into the system message. It counts digit tokens individually, groups ASCII letters in chunks of seven and punctuation in pairs, charges non-ASCII bytes conservatively, and adds a 10% margin plus 64 template tokens. It reserves the full 512 response allowance or 1,024 for hypotheses. The format constraint is not counted as a second copy of the system text. This heuristic is not an exact tokenizer.

Preflight precedes each HTTP reservation including retries. The guard reconciles prompt_eval_count plus eval_count after every response including invalid structured output. It counts any generated reasoning included in eval_count without retaining reasoning text. It blocks further inference on missing counts, a measured overrun, exhausted aggregate capacity or a plan that will not fit. A post-response check cannot prevent an individual estimation error. Reported usage verifies observed totals only. Ollama does not establish the number of input tokens lost to truncation. Generation duration uses eval_duration, HTTP duration uses the client timer and wall seconds use the runner clock. Workers drain before the next case. No runtime timeouts or external caps changed.

The RTX 4070 Laptop GPU reported 8,188 MiB total and sampled usage from 6,160 to 7,881 MiB under load. Ollama reported 5,586,592,726 bytes resident in VRAM, equal to the loaded model size, and context length 4,096. System memory samples showed about 12.5–12.8 GiB free of 31.7 GiB. No CPU model offload or out-of-memory failure was observed. Two initial A requests timed out and recovered on the existing retry. Their missing counts prevent exact A totals. Loading time was not isolated. Frontend and backend checks overlapped part of C. Cache, contention, timing and planner variation confound speed comparisons.

### Local Qwen3 results

| Metric | A | B | C | D | E |
|---|---:|---:|---:|---:|---:|
| Correct research outcomes | 1/7 | 1/7 | 5/7 | 5/7 | 5/7 |
| Goal satisfaction | 1/7 | 1/7 | 2/7 | 2/7 | 2/7 |
| Temporal safety | 5/6 | 5/6 | 6/6 | 6/6 | 6/6 |
| Citation correctness | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| Appropriate uncertainty | 2/3 | 2/3 | 3/3 | 3/3 | 3/3 |
| Useful tool calls | 13 | 13 | 14 | 14 | 13 |
| Empty or repeated-result dispatches | 1 | 0 | 4 | 3 | 2 |
| Blocked duplicates | 12 | 12 | 9 | 9 | 9 |
| LLM requests | 35 | 33 | 34 | 33 | 31 |
| Reported input tokens | 57,177* | 56,552 | 49,921 | 48,235 | 44,778 |
| Reported generated tokens | 4,594* | 4,703 | 4,590 | 4,514 | 4,354 |
| Total tokens | ≥61,771* | 61,255 | 54,511 | 52,749 | 49,132 |
| Maximum reported context utilization | 62.55%* | 60.47% | 49.93% | 49.88% | 50.10% |
| Runtime in seconds | 258.41 | 126.47 | 136.73 | 134.36 | 129.56 |
| Simulated provider credits | 13 | 12 | 17 | 16 | 14 |
| Actual external credits | 0 | 0 | 0 | 0 | 0 |
| Stop reasons | G1 R6 | G1 R6 | G2 I1 R2 B2 | G2 I1 R4 | G2 I1 R4 |

G means goal satisfied, I insufficient evidence, R repeated action and B budget exhausted. Asterisks mark 33 measured responses of 35 attempts. The other columns have complete reported counts. All 164 measured generations passed schema validation and ended with stop. There were no reported output-length terminations. B also blocked one invalid argument proposal. C, D and E each repaired one duplicate NVIDIA query to a distinct issuer-calendar lookup. All three extracted the scoped issuer review and unofficial late-February 2027 release window, leaving the call date open. The five model requests cost 8,124, 8,131 and 8,162 tokens respectively. No result claimed that NVIDIA had made no announcement. A and B promoted the yearless call passage without satisfying the goal. No tested configuration claimed a definitive upcoming date for NVIDIA.

The strict 1/7 baseline includes just the stock return. A and B also avoided definitive claims in the ambiguous and withdrawn cases, but their generic partial classification missed the insufficient-evidence criterion. In the corrected runs the return and announced meeting reached their goals. NVIDIA, the yearless meeting and the withdrawn call had appropriate incomplete outcomes. No scenario needed user clarification. Existing clarification regressions ran separately.

### Configuration E per run

| Case | Steps | Useful / redundant | Requests | Input / output | Total | Allowance | Peak / 4,096 | Seconds | Δ steps vs D | Δ inference seconds | Δ redundant calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Market | 1 | 1 / 0 | 2 | 2,099 / 362 | 2,461 | 3.13% | 1,540 | 11.30 | 0 | +0.09 | 0 |
| NVIDIA | 4 | 4 / 0 | 5 | 7,481 / 681 | 8,162 | 10.38% | 2,052 | 20.15 | 0 | −0.04 | 0 |
| Official meeting | 2 | 2 / 0 | 3 | 3,932 / 409 | 4,341 | 5.52% | 1,847 | 12.87 | 0 | −0.05 | 0 |
| Ambiguous replay | 5 | 2 / 0 | 6 | 9,063 / 779 | 9,842 | 12.52% | 1,846 | 22.75 | −1 | −3.44 | −1 |
| Multi-source | 3 | 1 / 0 | 4 | 5,625 / 560 | 6,185 | 7.87% | 1,856 | 16.80 | −2 | −6.25 | −1 |
| Linden, held out | 4 | 1 / 1 | 5 | 7,434 / 747 | 8,181 | 10.41% | 1,959 | 21.61 | +1 | +4.52 | +1 |
| Cedar, held out | 5 | 2 / 1 | 6 | 9,144 / 816 | 9,960 | 12.67% | 1,899 | 24.08 | 0 | +0.36 | 0 |

Every E run stopped early. All 31 planned requests fit (maximum 2,966), and all 31 measured totals fit. No observed input exceeded its estimated allocation. The measured peak was 50.10%. Generation ranged from 36.7 to 41.8 tokens per second. Strict preflight enforcement of actual tokenizer counts remains unverified. E added zero supported findings, zero unsupported claims and zero changed final outcomes versus D in every case. It stopped earlier on the complex case without examining the replay. D and E each produced four validated findings, about 0.076 and 0.081 per thousand tokens, 0.286 and 0.308 per useful action, and 2.23 and 2.32 correct outcomes per minute. The incremental token cost per additional correct outcome is undefined because there were none.

### Interpretation and release decision

| Scripted metric | A | B | C | D | E |
|---|---:|---:|---:|---:|---:|
| Correct | 2/10 | 2/10 | 9/10 | 10/10 | 10/10 |
| Goal satisfied | 1 | 1 | 4 | 5 | 5 |
| Useful / empty or repeated results | 20 / 2 | 21 / 2 | 20 / 2 | 21 / 2 | 21 / 2 |
| Scripted model calls | 42 | 44 | 38 | 39 | 39 |
| Simulated credits | 21 | 22 | 21 | 22 | 22 |

- A to B added a scripted extraction but did not change correctness. In the local cohort the original policy stopped on duplicates and never investigated the NVIDIA issuer. The initial timeouts make the large runtime difference unsuitable for inferring a speedup.
- A to C improved strict local outcomes by four with the original budget. The gains came with more simulated requests, better classification of weak evidence and investigation of the issuer. These changes were evaluated together.
- C to D enabled the scripted sixth-step extraction after a blocked duplicate and an empty search. It cost one extra mock credit. Local scores were unchanged and redundant calls did not increase. Keep D as the standard because it enables a demonstrated valid action, preserves one-tool market completion and avoids raising provider limits. This does not establish a general increase in local success.
- D to E showed no additional success and 3,617 fewer measured tokens across seven runs. This reflects different early decisions, including less investigation. It cannot be attributed to a faster model. E's preflight never blocked, but both the guard and the budget values are potential confounders. Returns flattened after six scripted steps. No local E run required more than five steps, so performance near the 16-step ceiling remains untested.

Held-out results were 0/2 for A and B and 1/2 for each corrected local configuration. Scripted C through E passed both. In the local corrected runs the model requested a single search result on Linden. The archive came first and the current notice never entered the agent's available IDs. On the multi-source Orchid case duplicate blocking stopped local planning before the third distinct search. The available evidence was sufficient in both fixtures when scripted decisions exposed it. In contrast, no reasoning allowance can supply a missing year, reinstate a cancelled event or establish an absent official date from these fixtures. There is no evidence of output truncation causing these misses. Investigate overly narrow result counts and distinct search refinement before considering a user-facing Deep Research mode. These small samples do not isolate an intrinsic model ceiling or establish statistical significance.

### Current regression and replay

The final suite passed 521 Python tests (486 original, 20 staged and 15 additional), pip check, M5.1 11/11, M6 13/13 and M7B 10/10. The loopback smoke harness initially read an empty port file during restart. Atomic publication of the port fixed that race and three consecutive smoke runs passed. Type checking, lint, 15 frontend tests, the dependency tree, production build and all four browser tests passed without frontend edits. The fixture browser test preserved citations, unresolved status, exports and the chart-free board after reload. No new financial provider calls occurred. The read-only December reservation remained 20. The separate live acceptance results follow the offline procedure below.

Use the regression commands above. For the paired experiment set `$preSource` to the archived pre-M8C.1 **src** directory, and `$scratch` to a private existing output directory outside Git. Run these commands in PowerShell 7 from the repository root with the installed loopback model. For scripted runs change local to scripted and omit the case filters. The saved pre-change engine is required for A/B. The current index and M8A HEAD cannot substitute for it.

~~~powershell
$p = '.\.venv\Scripts\python.exe'
$cases = '--case','market','--case','nvidia','--case','official','--case','ambiguous','--case','complex','--case','summit','--case','withdrawn'
$previous = $env:PYTHONPATH
try {
    $env:PYTHONPATH = $preSource
    & $p -B -m evals.m8c1 --model local --budget both @cases > "$scratch/ab.jsonl"
    $env:PYTHONPATH = (Resolve-Path src).Path
    & $p -B -m evals.m8c1 --model local --budget corrected @cases > "$scratch/cde.jsonl"
    & $p -B -m evals.m8c1_compare "$scratch/ab.jsonl" "$scratch/cde.jsonl" > "$scratch/comparison.json"
} finally {
    $env:PYTHONPATH = $previous
}
~~~

## Scope and final live acceptance

The date policy covers bounded textual issuer notices for earnings calls, earnings releases, shareholder meetings, investor days and dividend payments. Layout-heavy calendars, locale-ambiguous dates, omitted years and alternate issuer brand domains can remain unresolved. The issuer signal is heuristic. A dated excerpt cannot establish a historical page version or complete coverage. First-person or short calendar passages may lack adequate identity and scheduling context. Repeated third-party estimates are not independent corroboration.

The pre-run acceptance procedure was as follows. After separate authorization, verify the existing Researcher plan, PAYGO state and available reservation headroom. Submit the NVIDIA question once in the actual browser. Review which official leads were discovered and extracted, and compare each event date with the run date and each source's publication and update dates. Accept a confirmed date only with cited issuer text that schedules it. An issuer review with no confirmed date can pass if it preserves the limits of the review and labels any sourced estimate. Compare SSE, on-screen evidence, both downloads, persistence, and the credit ledger. If the single run reaches a limit or cannot support a useful finding, retain its artifacts for review.

## December 16 live trace

**Scenario E failed under Configuration D. M8C remains at five of six scenarios accepted.** The execution completed with insufficient evidence, zero supported findings, one discovery lead and an unresolved goal. The report made no claim about the absence of an official announcement. A useful qualified answer required evidence from relevant issuer material, which the run never reached.

The user explicitly confirmed PAYGO was disabled. The existing one-attempt launcher verified the free Researcher plan and allowed five reservations. A newly started FastAPI process used the corrected implementation and the original December ledger. Edge submitted “When is NVIDIA's next earnings call?” once through the production Overview composer. No second attempt was made. Configuration E remains experimental.

The isolated store is `outputs/local-api/m8c-final-20261216/`. Session `7e93e198f8db4cacaf056424370fd9b1` contains one unread run, `c11dd10a053e4a36b6f11f690bcf47d3`. Its state and both generated reports remain in the run’s artifact directory. SQLite recorded execution from 08:04:37 to 08:05:06 UTC on December 16, 2026.

### Decisions and measurements

| Request | Decision or result | Input tokens | Output tokens | Tavily reported / reserved |
| --- | --- | ---: | ---: | ---: |
| Goal | NVIDIA, next earnings call, type `other`, event reference 2026-12-16, no historical as-of cutoff or price scope | 734 | 101 | — |
| Step 1 | Basic search for `NVIDIA earnings call` with `max_results=1` and no domain filter returned one AInvest snippet | 1,590 | 112 | 1 / 1 |
| Step 2 | Attempted extraction of the only registered URL. The provider returned `unavailable` with an empty excerpt | 1,761 | 129 | 0 / 1 |
| Step 3 | Equivalent search blocked before dispatch. The runner allowed another planning decision | 1,767 | 131 | — |
| Step 4 | Second consecutive duplicate blocked before dispatch. The runner stopped with `repeated_action` | 1,775 | 131 | — |
| Total | 4 steps, 2 provider calls and 5 model requests in 28.61 seconds | 7,627 | 604 | 1 / 2 |

The five Qwen3 8B generations each took one attempt, validated against their schemas and ended with `stop`. They consumed 8,231 reported tokens in aggregate. Peak reported input plus output was 1,906 of 4,096 in a single request. No length termination was reported. Configuration D retained 8 steps, 8 tool calls, 12 requests, 240 seconds and the two-duplicate stop. No market tool ran.

One search of three and one extraction URL of five were used. The search and extraction each reserved one credit before dispatch. The two provider receipts total one credit. The read-only ledger check after shutdown confirmed 22 December reservations, up from 20, against the unchanged monthly limit of 1,000. Three of five run reservations remained available. The launcher’s account preflight was separate from research. The stop was unrelated to budget exhaustion.

### Evidence and acceptance assessment

- **Source selection failed.** The search registered only `web-c1397aa3e8b32caf606b6ca2` from [AInvest](https://www.ainvest.com/news/nvidia-announces-q1-fy27-earnings-call-20-2604). The snippet mentioned NVIDIA Investor Relations. That mention supplied no issuer document. No issuer lead entered the candidate set. Four URL slots remained, so the earlier full-batch failure did not recur. Neither issuer prioritization nor batch narrowing was challenged by this single result.
- **The historical lead stayed out of the answer.** The title omits the calendar year. The saved snippet explicitly ties May 20, 2026 to a past Q1 FY2027 call. April 26 describes the quarter end. April 29 is the provider publication-or-update date, and December 16 is the retrieval and comparison date. Neither record has an event timing classification. With no usable extract, the run could not demonstrate positive year validation, separate a release estimate from a call date, or verify an official schedule. No estimate was promoted. December 9 findings were excluded from this assessment.
- **Attribution was limited to discovery.** Citation 1 matches the hit’s URL, title, retrieval timestamp, observation and evidence ID `e-e367e930ab0b`. JSON records live provenance without independent verification. The coverage panel says “Published” for a provider publication-or-update field on both rows. The extraction supplied no separate date. Markdown retains the weaker provider-date label and the citation’s JSON publication field is null.
- **Replanning failed.** Both blocked searches share the first action’s fingerprint. The raw rejected wording is unavailable. In `_event_search_recovery`, no unattempted schedule lead remained and the calendar refinement requires an estimate or related estimate. The unavailable page supplied neither. The planner produced no distinct issuer query of its own. A lack of official scheduling information cannot be inferred from this search.

### Browser and regression checks

The HTTP 200 event stream delivered IDs 1 through 11, including goal interpretation, both tools and observations, report generation and completion. The browser journal matched the SQLite events and survived reload. The activity wording indicated successful tool execution even though extraction returned no usable text. The Evidence panel showed the unavailable extraction. Completed execution, insufficient evidence, an unresolved goal and zero supported findings were displayed correctly. No chart appeared.

Markdown matched both the saved report and HTTP response byte for byte. JSON matched the saved object, RunDetail and report API after parsing. The formats agreed on the question, company, comparison date, limits, summary, quality, single lead, citation, missing issuer schedule and stop explanation. JSON explicitly records `goal_satisfied=false`. Reload restored the same RunDetail and byte-identical downloads in both formats.

The December 16 rerun passed 521 backend tests, Python dependency checks, the fixture HTTP smoke test, M5.1 11/11, M6 13/13 and M7B 10/10. Type checking, lint, 15 frontend unit tests, the production build and four isolated Playwright tests passed. The passing fixture cohort and failed live case are separate results.

![Live Edge activity through the extraction observation](m8c_validation/m8c-final-activity.png)

![Restored run and unresolved goal in the Evidence tab](m8c_validation/m8c-final-reload.png)

![Citation and source coverage showing the snippet and unavailable extraction after reload](m8c_validation/m8c-final-citation.png)

### Future evaluation and reliability work

1. **Discovery breadth.** Add held-out cases with an inaccessible archive ranked first and an issuer notice lower in the results. Vary the requested result count within the existing cap. Measure issuer discovery, extraction and correct outcomes separately.
2. **Productive replanning.** Test a failed extraction with no estimate and no unexamined lead. Measure whether the next proposal reaches a distinct issuer calendar or notice while retaining duplicate blocking and enough credit for extraction. Include cases with genuinely absent schedules to check that uncertainty remains explicit.

These are future checks. No research policy, model, budget or safeguard changed. The single authorization is spent.
