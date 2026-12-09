# M7B.1 financial research strategy and source relevance

This follow-up used the December 7 M7B report, structured report, and
validation trace. The two earlier autonomous runs verified the market
premise and spent one and two search credits respectively. Both stopped
after repeated proposals without autonomous extraction. Their searches
largely recited the original comparison. The separate Alphabet
announcement probe showed that controlled extraction could work. It did
not support an explanation for the relative return.

## Changes

- Causal hypotheses have optional structured fields for supporting and
  countervailing observations to seek and short public search terms. The
  planner asks for a conditional mechanism with an observable direction
  and distinguishes issuer, benchmark, business or regulatory, and broader
  drivers. Volatility alone has no directional implication. Reused
  hypothesis statements and focus terms are deduplicated, with defaults
  for earlier saved states.
- A comparison-only query can be focused on the planner's selected
  hypothesis or stated information gap. If neither provides a distinct
  target, the planner gets corrective feedback. Query fingerprints ignore
  word order, date tokens, generic terms, and a limited set of familiar
  financial synonyms. Search scope and cutoff remain in the provider's
  date filters. The original protections for failed and duplicate actions
  still apply.
- Source assessment distinguishes a direct lead, market context,
  administrative material, low relevance, access failures, and exclusion
  by date. Publisher classification is independent of relevance.
  Candidate rank uses issuer identity, the query and gap topics,
  publication eligibility, and observable title or content signals.
  The planner sees a condensed outcome for earlier searches and ranked
  source IDs. It can try a distinct gap, selectively inspect a result,
  or stop with partial evidence. Ranking rules are lexical and can miss
  paraphrases or less familiar issuer names.
- Quality and report projections retain discovery metadata separately
  from substantive findings. Research leads carry their evidence and
  citation references. Extracted claims remain bounded and explicitly
  attributed. Reports use human-readable Alpaca and adjustment labels
  and note that the price-request links may require authentication.

The changes preserve source-ID validation, duplicate grouping,
point-in-time filters, and conditional causal conclusions. Provider
dates can be publication or update estimates. Current page content
does not prove the date, time, or version first available to investors.

## Offline checks

The checkout passed **443 offline tests**, including all 435 baseline tests
and eight focused regressions. The dependency check passed. Frozen evaluations
passed **M7B 10/10**, **M5.1 11/11**, and **M6 13/13**. Discovery, deduplication,
and credit exhaustion are still tested by the original M7B scenarios. Their
report assertions now check the same discovery records under research leads.

```powershell
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -q
.\.venv\Scripts\python.exe -B -m pip check
.\.venv\Scripts\python.exe -B evals\run_evals.py --expectations m7b
.\.venv\Scripts\python.exe -B evals\run_evals.py --expectations m5.1
.\.venv\Scripts\python.exe -B evals\run_report_evals.py --mode offline
```

## Live conditions

Both trials used the historical period August 28 through October 12, 2026,
with an October 12 UTC date cutoff and the existing runner limits.
The user confirmed the Tavily Researcher plan with Pay As You Go off.
A read-only account preflight confirmed the plan and available credits.
The process enabled basic Tavily access temporarily. It reserved credits
against both the existing monthly ledger and a shared follow-up cap of
10 credits. Qwen3 8B ran locally. The registry offered the existing Alpaca
SIP historical market-data path with the `all` adjustment.

The previous M7B discrepancy among eight reserved credits, six
response-reported credits, and zero account-reported usage remains
unresolved. No additional search or extraction was run to investigate it.

## Live results from December 8, 2026

| Trial | Raw proposals and guarded action | LLM usage | Result |
| --- | --- | --- | --- |
| A, why GOOGL underperformed QQQ | Qwen3 identified relative underperformance, the correct benchmark, and the requested period. It proposed web search twice before measuring the price premise. The guard rejected both proposals under `premise_required`. | 4 requests, 5,417 input and 1,040 output tokens, 40.29 s | `invalid_proposal`, insufficient |
| B, locate Alphabet's third-quarter 2026 earnings-call date announcement | Qwen3 proposed `Alphabet third quarter 2026 earnings call date` twice targeting the missing issuer announcement, each time with an unavailable `H1` hypothesis reference. The guard rejected both under `invalid_evidence_reference` before duplicate checking or dispatch. | 3 requests, 4,315 input and 505 output tokens, 16.24 s | `invalid_proposal`, insufficient |

There were zero executed tools, search results, source selections, extraction
attempts, substantive findings, hypothesis updates, or duplicate-action
corrections in either trial. Trial A's seed proposals included separate
issuer earnings and regulatory checks, benchmarking questions, and
counterevidence to seek. It collected no new market observations. The
previous M7B adjusted return calculation remains historical reference
material and was never inserted into this run. Trial B's focused query
never reached the provider. The regressions exercise the equivalent
discovery-to-extraction path with fixtures, including cutoff, access, and
citation checks.

After observing these failures, the scoped first-price prompt offers only
the required market-data tool, and the factual web schema constrains
hypothesis arrays to empty when no hypothesis exists. The guard still
rejects out-of-sequence actions and unsupported references. The live trial
count remained two.

Isolated checks with the same local Qwen3 model produced the expected
first proposal for both repaired cases. The relative case selected
`market_data` in 7.18 seconds, and the announcement case selected
`web_search` with empty hypothesis arrays in 4.58 seconds. Neither
proposal was dispatched.

In a separate offline fixture, the same local Qwen3 model discovered the
announcement through mocked Tavily HTTP and selected the returned source
ID for extraction. The pipeline produced one supported attributed web
finding and one research lead, passed citation validation, and stopped
`goal_satisfied`. It used four local LLM requests, 6,071 input and 589 output
tokens, and 18.40 seconds. This verified the repaired decision loop against
fixtures. No external research endpoint was contacted.

**Activation condition remains unmet.** No Tavily credits were reserved,
and all 10 follow-up credits remain. The existing monthly ledger and
disabled local configuration were preserved. Qwen3 8B, Alpaca, SEC filings,
and DOJ remain in scope. Alpaca News and advanced event studies remain
deferred to the existing Personal Brain backlog.

## Artifacts

The repository copies are under the ignored
`outputs/reports/m7b-1-live-2026-12-08/` directory. It contains
`trial-A.md`, `trial-A.json`, `trial-B.md`, `trial-B.json`, and
`validation-trace.json`, plus `offline-announcement.md` for the separate
fixture. The trace includes raw schema-valid proposals,
guarded steps, normalized coverage, the shared ledger outcome, and the
isolated local proposal checks. The reports contain no credential material.

## Final post-fix acceptance on December 8, 2026

**Trial A passed. Trial B stopped before price verification.** The milestone
does not meet the live acceptance criteria. Tavily remains disabled in the
ignored local `.env`.

The credentialed preflight confirmed a free Researcher plan with 994 of
1,000 credits available and zero PAYGO usage. The operator had confirmed
that PAYGO remained off. The API exposes usage counters and a limit field
but does not expose the dashboard switch. The starting account usage of
six credits was consistent with the six request-reported credits in the
earlier M7B phase. It does not change the local reservation record. The
Tavily and Alpaca credentials were present. The trials used local
`qwen3:8b` and the existing Alpaca SIP historical configuration with
`adjustment=all`. Basic Tavily was enabled only inside the trial process.
The limits remained five steps, five tool calls, eight LLM requests, and
180 seconds per run. Each run retained caps of three searches, five
extraction URLs, and five reserved credits. The two trials shared a cap
of ten additional reserved credits and the existing monthly ledger.

| Trial | Executed tools | Stop and quality | Qwen3 usage | Reserved / reported Tavily credits |
| --- | --- | --- | --- | --- |
| A, find Alphabet's third-quarter 2026 earnings call date announcement | One `web_search`, followed by one `web_extract` for three discovered IDs | `goal_satisfied`, sufficient | 3 requests, 4,943 input tokens, 496 output tokens, 23.24 seconds | 2 / 2 |
| B, explain GOOGL relative underperformance against QQQ | None | `llm_failure`, insufficient | 2 requests, 1,471 input tokens, 659 output tokens, 20.62 seconds | 0 / no usage object |

### Trial A

Qwen3 proposed `Alphabet third quarter 2026 earnings call date`. The
runtime supplied the August 28 to October 12 publication filters and
applied the October 12, 2026 as-of cutoff. The search returned four
records. Qwen3 selected three registered source IDs for extraction and
left the unrelated Lear announcement unselected. The raw search and
extraction proposals both passed their contracts and had no guard
correction. Both Tavily requests succeeded. No source URL, evidence
identifier, or expected answer was supplied to the runner in advance.

The original Alphabet investor-relations release, dated October 6,
reported the planned October 28 call at 1:30 p.m. Pacific time.
The extractor retained 924 characters from the original source, and
1,122 and 1,007 characters from the two BigGo variants. The report's
citation projection validated. It shows one underlying announcement
with three attributed records and four separately labeled research
leads. The two BigGo variants repeated the issuer's wording and do not
provide independent corroboration. The automated duplicate grouping
left those variants separate in this run. The event was scheduled after
the cutoff, while the original schedule announcement was published
within it. The cutoff validates available date metadata. It does not
establish an archived version or a precise historical availability time.
[Alphabet investor-relations release](https://abc.xyz/investor/news/news-details/2026/Alphabet-Announces-Date-of-Third-Quarter-2026-Financial-Results-Conference-Call-2026-8tpGZsLS6v/default.aspx)

### Trial B

Qwen3 correctly resolved GOOGL, QQQ, relative underperformance, and the
requested dates and cutoff. The hypothesis-generation response was
rejected as `invalid_response` after producing 512 output tokens, exactly
the unchanged generation ceiling. This is consistent with an incomplete
generation. The trace did not capture an Ollama termination reason.
The run stopped before producing a planning proposal or dispatching
Alpaca, Tavily, or any other research tool. It therefore produced no
new return calculation, search query, extraction, or causal finding.
The earlier M7B measurements remain historical reference material.
Both reports passed citation projection validation, including the empty
findings projection for Trial B. There were no duplicate proposals to
check during this trial. The frozen evaluation still covers duplicate
and invalid proposal rejection.

The shared cap retained **8 of 10** credits. No extra live trials were
run, and no paid operations or configuration changes were made. The
full unchanged offline suite passed **443 tests**. The dependency check,
M7B **10/10**, M5.1 **11/11**, and M6 **13/13** also passed.

The ignored repository directory
`outputs/reports/m7b-final-acceptance-2026-12-08/` contains
`trial-A.md`, `trial-A.json`, `trial-B.md`, `trial-B.json`, and
`validation-trace.json`.

## Final runtime reliability check on December 8, 2026

The previous live Trial B recorded 748 input tokens, 512 output tokens,
and `invalid_response` during hypothesis generation before any market
tool dispatched. Its telemetry did not include Ollama's termination
reason. A local replay of the saved goal with the old prompt, model,
context, and output budget reproduced the same counts and failure.
Ollama reported `done=true` and `done_reason=length` in that replay.
The replay dispatched no research tools and establishes truncation
in the reproduced failure. The original response body was not retained.

The runtime now measures scoped relative returns before generating causal
hypotheses. Contradictory prices still trigger clarification. A structured
hypothesis failure can receive one corrective generation within the run's
existing request and elapsed-time budgets. When usable hypotheses cannot
be generated after verification, the runner records the failure and keeps
the citation-linked price result in a partial report. Pydantic validation
still applies to every completed response.

Hypothesis generation asks for two concise conditional mechanisms, each
with an observable test and a focused research gap. Its ceiling is
1,024 tokens with the existing 4,096-token context, leaving at least
three quarters of the context for input. Other requests retain their
512-token ceiling under the current local settings. Telemetry records the
schema name, configured output ceiling, provider-reported token usage,
allowlisted termination reason, and error category. Prompts, response
bodies, and private reasoning are excluded from telemetry.

The unchanged evaluation cohorts passed M7B **10/10**, M5.1 **11/11**,
and M6 **13/13**. The dependency check passed. The full offline suite
passed **449 tests**, including all 443 baseline tests and six runtime
regressions. With real local Qwen3 8B and mocked research providers,
both price series were fetched before hypothesis generation. The model
produced two valid hypotheses with 593 input and 255 output tokens,
terminated normally, and preserved the fixture price result through
search and extraction. The fixture stopped at the existing tool-call
limit with a validated partial report. It used no external research API.

### Deferred design note for Personal Brain

Personal Brain's AlphaScope project note and canonical task list were
available to read outside this chat's writable workspace. This is a
proposed backlog note dated 2026-12-08. No Personal Brain file was edited.

- Detect syndicated content and cross-domain mirrors more reliably.
  Count a syndicated article as one underlying source.
- Prefer authoritative primary sources when equivalent copies exist.
- Improve extraction selection to avoid spending attention and credits on
  low-value or redundant copies.
- Distinguish inspected leads from leads the agent has yet to inspect.
- Evaluate more advanced source relevance ranking.
- Benchmark other runtime models in a separate scope.

### Single live retry of Trial B

**M7B live acceptance passed.** The previous live Trial A already passed
autonomous search, extraction, and citation validation. It was not repeated.
The single post-fix Trial B verified prices first, generated valid
hypotheses, used bounded research tools, and returned an honest partial
report. The local Tavily opt-in and free-only flags were enabled after
acceptance. The checked-in defaults and other local settings were preserved.

The user had confirmed PAYGO off. The read-only live preflight confirmed
the Researcher plan, 994 plan credits available, and zero recorded PAYGO
usage. The API does not expose the dashboard switch. The 8-credit
remaining aggregate allowance was enforced alongside the existing monthly
ledger and per-run caps of three searches, five extraction URLs, and five
reserved credits. The trial reserved **4 of 8** and Tavily reported **3**
credits across its responses. Four reservations remain. These observations
do not establish reconciliation with delayed account counters.

Alpaca SIP returned 31 aligned daily sessions from August 28 through
October 12, 2026, with the October 12 as-of boundary and the existing
split-, dividend-, and spin-off-adjusted methodology.

| Series | Start close | End close | Return |
| --- | ---: | ---: | ---: |
| GOOGL | 346.10 | 352.45 | +1.83472985% |
| QQQ | 715.68 | 746.04 | +4.24211938% |
| GOOGL minus QQQ | | | −2.40738954 percentage points |

Qwen3 generated two usable but broad hypotheses after the first market
observation. Hypothesis generation took 593 input and **251 output
tokens**, with `stop` at the 1,024-token ceiling and no corrective call.
The older failed hypothesis call used 748 input and 512 output tokens.
The full live retry used seven local model calls, 14,164 input tokens,
1,457 output tokens, and 55.14 seconds.

The first web query, `GOOGL earnings report 2026`, targeted issuer
disclosures and earnings expectations. The second, `Alphabet GOOGL
underperformance QQQ August 2026`, partly restated the comparison. The
two searches returned nine records, including an undated profile excluded
from as-of evidence. Controlled extraction used five eligible registered
IDs in two calls. Sources included an earnings preview, the issuer's
conference schedule announcement, Investing.com commentary on frontier
models, a Tickeron analyst-target summary, and a broader Bybit stocks
article. Several leads were administrative or contextual and the
excerpts provided no validated causal evidence. Publisher dates can
reflect updates, and the cutoff does not verify historical page versions.

All five raw tool proposals were accepted under the existing contracts.
There were no corrections or duplicate proposals in this trial.
The report kept thirteen research leads separate from the price finding
and gave no extracted passage evidentiary weight toward a causal
conclusion. It passed citation projection validation and stopped at
the five-tool limit with partial quality. No further live trial,
paid operation, or source-ranking enhancement was performed.

The live Markdown, JSON, and metadata-only trace are in the ignored
repository directory `outputs/reports/m7b-runtime-live-2026-12-08/`
as `trial-B.md`, `trial-B.json`, and `validation-trace.json`.
