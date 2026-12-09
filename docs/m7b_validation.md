# M7B financial web search and news evidence

Provider documentation and offline implementation reviewed December 7, 2026
(America/Los_Angeles). The starting checkout was clean on `main` at
`db02fcc099ef5142d805811503b656238593c7d7` (M7A).

## Provider and rights

Tavily provides separate discovery and extraction endpoints and a documented
free Researcher plan. AlphaScope uses Bearer authentication against the fixed
HTTPS API origin. Search sends a bounded query and result count, explicit depth
and topic, optional date and domain filters, and requests usage and date
metadata. Automatic parameter selection, generated answers, and raw search
content are disabled. Tavily's publication filter can retain undated results,
which AlphaScope surfaces as unknown. Tavily describes the returned date as an
estimate of publication or last update. Its documentation does not establish
reliable boundary inclusion, original publication time, or archived page
versions. [Search API](https://docs.tavily.com/documentation/api-reference/endpoint/search)

Basic Extract requests plain text from a batch of at most five local source IDs.
The response has separate success and failure arrays, including when HTTP 200
contains no successful results. The adapter inspects both and preserves missing,
unsafe, and unavailable results. Provider-reported credits and request IDs are
optional. [Extract API](https://docs.tavily.com/documentation/api-reference/endpoint/extract)

Use AlphaScope for research with human review. Tavily allows retention of
returned metadata and output without a general maximum retention period in
its standard terms. Publisher content rights and terms apply separately.
The integration retains bounded local excerpts and fingerprints, and the
report may reproduce at most one 22-word attributed passage per reported
source. Successful extraction does not grant permission to republish content.
The API receives focused public search terms or previously discovered public
links. The provider may share queries with external indexes and does not
promise a single API-query retention period in its privacy policy. Review
publisher terms before sharing reports with excerpts.
[Platform Terms](https://www.tavily.com/terms) ·
[Acceptable Use Policy](https://www.tavily.com/acceptable-use-policy) ·
[Output retention](https://help.tavily.com/articles/1612400809-storing-caching-retaining-output) ·
[Publisher rights and access](https://help.tavily.com/articles/4716869118-attribution-third-party-content-rights) ·
[Privacy Policy](https://www.tavily.com/privacy)

## Research integration

- `WebSearchProvider` supplies typed discovery and extraction captures without
  exposing Tavily response objects to the planner. The existing `ToolRegistry`,
  runner, research state, observation and evidence operations, and M5/M6 checks
  carry the results. The `news` registry entry continues to represent DOJ releases.
- Factual endpoint returns use market data. Causal questions need matching price
  observations before source research, and a contradicted premise leads to
  clarification. Once those checks pass, the planner can search unresolved
  public event questions, choose registered source IDs for selected extractions,
  and reassess hypotheses. Equivalent query arguments are blocked regardless of
  punctuation, case, or result-cap changes. Paraphrases can still repeat intent.
- Python resolves extraction IDs to previously discovered source URLs. The
  application sends no HTTP request to publisher hosts. It validates URLs,
  rejects unsafe schemes, credentials, local and IP-literal destinations,
  suspicious query parameters, and nonpublic DNS answers before extraction.
  Returned URLs must match the requested normalized identity and host.
  Tavily performs the publisher retrieval. Local DNS checks cannot certify its
  resolver, redirect chain, access decisions, or future address changes.
- The transport caps each JSON response at 1 MB. It keeps up to 600 characters
  per snippet and 1,800 per excerpt. Only a few validated
  records and short text fields reach each planner prompt. The planner sees web
  content as delimited untrusted data and can call only the registered tool
  schemas. M6's narrative model selects references from a bounded list. Report
  content, metrics, claims, citations, and URLs come from deterministic records.
- Search evidence establishes discovery. M5 can substantiate what a source
  reports with a short literal passage from the verified capture or keep the
  retrieval as metadata when no qualifying passage is available. Publisher
  labels and domain classifications are provisional. A narrow request to find
  a company announcement can complete when an in-period primary release and
  a relevant passage match. Reports keep analyst interpretations attributed,
  track supporting and contrary hypothesis links, and disclose coverage gaps.
  Daily price observations and concurrent reporting leave causality unresolved.
- Canonical source IDs normalize common tracking parameters. Exact extracted
  text fingerprints, matching stable publisher article identifiers when
  available, and distinctive matching headlines help collapse copies. A headline
  match is labeled possible syndication. The report keeps individual source
  records visible while the M5 evidence checks suppress duplicate support.
  Distinct articles can share upstream reporting, so the grouping is not a
  measure of editorial independence.

## Time and point-in-time scope

The goal's research interval, search publication bounds, provider date and
precision, extracted metadata, and retrieval timestamp remain separate.
Event dates stated inside a passage are source claims. AlphaScope does not
convert article timestamps into event dates or substitute retrieval time for
missing metadata. Sources dated outside the research interval remain visible
with a coverage flag. Explicitly requested retrospective coverage can appear
with that flag and cannot serve as contemporaneous hypothesis support.

Set `--as-of YYYY-MM-DD` in the live demo or `as_of_date` in the runner. Questions
can also state `as of YYYY-MM-DD`. The cutoff is inclusive at UTC calendar-date
precision. Web search bounds are clipped at that cutoff. Unknown and later
result dates are excluded from contemporaneous evidence, and an extraction
requires usable search and extraction dates at or before the cutoff to
contribute. Date-only records never gain an invented time. This is a
conservative metadata check against look-ahead, with no archived-version,
timezone-of-publication, indexing-time, or point-in-time price-adjustment
guarantee. Different calendar boundaries and Tavily's date estimate can
exclude or overlook genuinely relevant sources.

## Setup, credits and live status

The existing ignored `.env` takes local settings. Shell values take precedence.
Before enabling Tavily, verify that the Researcher plan is active, pay-as-you-go
is off, and available credits cover the intended run. Set the three local
values below only after that check.

```dotenv
WEB_SEARCH_ENABLED=true
WEB_SEARCH_FREE_ONLY_VERIFIED=true
TAVILY_API_KEY=<local key>
```

Defaults reserve one credit for a basic search or one credit for a basic
extraction request of up to five URLs. Tavily's documented rates are one per
basic search, two per advanced search, and one per five successful basic
extractions. AlphaScope rounds the basic extraction reservation up for each
request and keeps reservations on failures and timeouts. A run defaults to
three search requests, five extraction URLs, and five reserved credits in
addition to existing tool, LLM, and runtime limits. The Researcher plan
documents 1,000 monthly credits and 100 requests per minute. No automated
retry, billing API, fallback to a paid provider, or account upgrade is used.
Rate-limit, quota, and authentication responses disable further web calls
for that run. A local SQLite ledger under ignored `outputs/web-research/`
atomically reserves up to 1,000 credits per UTC month by default. Runs show
reservation counts, estimated credits, available provider-reported credits,
and request durations separately. Local reservations can include preflight
failures and are independent of authoritative account usage. The settings
flag records the operator's verification and cannot detect later account
changes. [Credits](https://docs.tavily.com/documentation/api-credits) ·
[Rate limits](https://docs.tavily.com/documentation/rate-limits) ·
[HTTP errors](https://help.tavily.com/articles/8645538886-understanding-http-errors) ·
[Free-plan billing](https://help.tavily.com/articles/8298987937-billing-credits-usage-limits)

**Initial offline checkpoint.** At that checkpoint the checkout had no Tavily
key, web search was disabled, and the account flag was unset. The live results
appear below. Once the live prerequisites are verified, use the fixed
historical interval below for three bounded runs. The first targets a primary
announcement and selective extraction. The second checks historical reporting.
The third exercises the existing market-data path and reporting with the local
Alpaca configuration. Treat a blocked, empty, insufficient, or premise-conflict
outcome as an observed validation result.

```powershell
.\.venv\Scripts\python.exe examples\web_research_demo.py --live --as-of 2026-10-12 --json --question "Find the Alphabet third quarter earnings call date announcement from 2026-08-28 to 2026-10-12."
.\.venv\Scripts\python.exe examples\web_research_demo.py --live --as-of 2026-10-12 --json --question "Which Alphabet GOOGL public earnings, regulatory, or sector developments were reported from 2026-08-28 to 2026-10-12?"
.\.venv\Scripts\python.exe examples\web_research_demo.py --live --ticker GOOGL --benchmark QQQ --start 2026-08-28 --end 2026-10-12 --as-of 2026-10-12 --json --save-report
```

Inspect search queries, eligible dates, source relevance, extraction results,
duplicate labels, raw proposals versus authorized actions, credit reservations
and reported usage, LLM usage, latency, and status in the metadata-only trace.

## Offline validation

- Baseline **375 passed**. M7B suite **431 passed**, including all previous tests
  and 56 additional cases. Dependency check found no broken requirements.
- M5.1 frozen evaluations **11/11 passed** and M6 report evaluations **13/13 passed**.
- M7B **10/10 passed** through mocked HTTP, the existing runner, M5 and M6.

| Case | Result |
| --- | --- |
| A Factual return | Goal satisfied with zero searches |
| B Contradicted decline | Clarification with zero searches |
| C Primary announcement | Goal satisfied after a targeted search and one extraction |
| D Price movement and reporting | Price and attributed event supported; causal explanation unresolved |
| E Syndication | One supported discovery for the grouped copies |
| F Look-ahead | The post-cutoff source was excluded from evidence and citation support |
| G Inaccessible article | Source metadata and failed content availability preserved |
| H Credit cap | Budget exhausted after the first reservation; findings retained |
| I Embedded instructions | Invented source and unregistered tool rejected without execution |
| J Fabricated citations | Unknown evidence blocked; report retained the deterministic projection |

```powershell
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -q
.\.venv\Scripts\python.exe -B -m pip check
.\.venv\Scripts\python.exe -B evals\run_evals.py --expectations m5.1
.\.venv\Scripts\python.exe -B evals\run_report_evals.py --mode offline
.\.venv\Scripts\python.exe -B evals\run_evals.py --expectations m7b
.\.venv\Scripts\python.exe -B examples\web_research_demo.py --fixture C --report
.\.venv\Scripts\python.exe -B examples\web_research_demo.py --ticker GOOGL --start 2026-08-28 --end 2026-10-12 --save-report
```

The primary-source report uses mocked Tavily transport and the public
October 6 Alphabet release announcing the October 28 conference call. The
publication date and the scheduled event date differ. The offline causal
case uses simulated prices and reporting. It records GOOGL at −6% versus
QQQ at −1% on two common endpoint observations. The comparison supports
−5 percentage points of relative performance and leaves the cause unresolved.
[Alphabet investor-relations announcement](https://abc.xyz/investor/news/news-details/2026/Alphabet-Announces-Date-of-Third-Quarter-2026-Financial-Results-Conference-Call-2026-8tpGZsLS6v/default.aspx)

## Alpaca News

Alpaca documents a read-only historical News endpoint for stocks and crypto,
with symbol and interval filters, pagination, a source field, and optional
article content. The reference shows authenticated access, a possible
entitlement denial, and a 15-minute delay for accounts without realtime
access. This does not establish News entitlement for the existing
credentials. Alpaca's Head of Market Data confirmed the November switch from
Benzinga to Fiscal and acknowledged the shorter history. The current
historical-news guide supplies no archive start date. The old Benzinga era
coverage cannot be assumed available. The terms restrict use and redistribution
of third-party content, so keep any future proof of access to private research
and confirm the applicable content terms.
[News API](https://docs.alpaca.markets/us/reference/news-3) ·
[Historical News guide](https://docs.alpaca.markets/us/docs/historical-news-data) ·
[Alpaca provider change](https://forum.alpaca.markets/t/news-feed-changes/20059/9) ·
[Alpaca Terms and Conditions](https://files.alpaca.markets/disclosures/library/TermsAndConditions.pdf)

The optional live request was deferred because account-specific free News
access remains unverified. Consider it as a complementary, ticker-filtered
source in M7C only after verifying free entitlement, archive depth, symbol
coverage, and publisher rights. SEC, DOJ, Yahoo, and Alpaca historical
prices remain on their existing paths.

## Files

- Added `providers/web_search.py`, `providers/tavily.py`, `tools/web_search.py`,
  and `agent/web_evidence.py` under `src/financial_research_agent/`.
- Updated `config.py`, `models.py`, the tool enum and argument validator, and
  `agent/budget.py`, `dispatch.py`, `goal.py`, `hypotheses.py`, `observe.py`,
  `planning.py`, `quality.py`, `report.py`, `report_narrative.py`, and
  `runner.py` under the same package.
- Added `examples/web_research_demo.py`, `evals/web_cases.py`,
  `evals/run_web_evals.py`, `tests/test_web_research.py`, and this guide.
- Updated `examples/autonomous_research_demo.py`, `evals/cases.py`,
  `evals/run_evals.py`, `tests/test_llm_decision.py`,
  `tests/test_m3b_planning.py`, `.env.example`, `.gitignore`, and the README.

Suggested commit message
`feat: add financial web search and source-grounded news research (M7B)`

## Live validation on December 7, 2026

**Targeted search and extraction passed. The autonomous investigation
returned partial evidence and did not meet the activation condition.**
AlphaScope's local `.env` remains unchanged with web search disabled. The
validation process temporarily enabled basic search after the user confirmed
the Researcher plan with Pay As You Go off in the Tavily dashboard.
The API key was present and the only credentialed Tavily origin was
`https://api.tavily.com`. Alpaca SIP with `adjustment=all`, local
`qwen3:8b`, Yahoo selection, and disabled paid OpenAI inference remained in
place. The credentials file and report output are ignored and untracked.
[Tavily Usage API](https://docs.tavily.com/documentation/api-reference/endpoint/usage) ·
[Free-plan billing](https://help.tavily.com/articles/8298987937-billing-credits-usage-limits)

### Search, extraction, and temporal checks

The targeted query `Alphabet investor relations announces date third quarter
2026 financial results conference call` used the `general` topic and restricted
results to `abc.xyz`. The first call returned the relevant Alphabet announcement
and a general FAQ. The retest returned the announcement and an investor-events
index. The broader `news` query `Alphabet GOOGL stock financial news September
October 2026 cloud AI antitrust earnings` returned four records. Three carried
in-window provider dates. These were an item on Yahoo Finance, a Seeking Alpha
article, and a Morningstar item. The fourth record was an undated Tavily company
profile. M5 excluded the profile from contemporaneous evidence in the as-of
replay. The non-primary results were discovery records about the entity or
benchmark, with uneven relevance to the financial question.

The existing `web_extract` tool resolved source
`web-ebbefb0bce073aee79e8f503` to the original Alphabet investor-relations
URL. Tavily returned that exact URL both times. The adapter retained 924
characters each time with no local truncation. The first extraction exposed
a defect in handling longer reporting sentences. The fixed parser keeps a
short literal passage at word boundaries and marks omitted text. On the
retest, observation `o-671b30cccd3d` and evidence `e-dc914afff73e` linked
the reported schedule to the original source. M5 replay retained that
attributed evidence with the cutoff applied. The extracted text establishes
what Alphabet announced about the schedule. [Alphabet announcement](https://abc.xyz/investor/news/news-details/2026/Alphabet-Announces-Date-of-Third-Quarter-2026-Financial-Results-Conference-Call-2026-8tpGZsLS6v/default.aspx)

The research and search window was August 28 through October 12, inclusive,
with October 12 as the inclusive UTC as-of date. Tavily reported October 6 for
the release. The publisher dated the announcement October 6 and scheduled the
call for October 28. The scheduled event date therefore falls after the
cutoff while the announcement of the schedule was already public within the
window. Retrieval occurred on December 7 Pacific time, December 8 UTC.
Tavily's reported midnight time is provider metadata and does not establish
the exact time the page first became public. No search returned a record with
a verified post-cutoff publication date in this live sample. The frozen
post-cutoff fixture passed, and the live undated item was excluded. The live
extractions returned no per-URL failures. The inaccessible-source fixture,
including an explicit reattempt, preserved metadata and blocked a second
extraction without another HTTP request.

### Autonomous GOOGL versus QQQ investigation

Both runs asked “Why did GOOGL underperform QQQ between August 28 and October
12, 2026?” Qwen3 interpreted it as relative underperformance. The existing
Alpaca and deterministic calculator path reproduced the measurements from
31 aligned daily sessions, with both requested dates available as endpoints.

| Adjusted historical SIP result | Start close (USD) | End close (USD) | Return |
| --- | ---: | ---: | ---: |
| GOOGL | 346.10 | 352.45 | +1.83472985% |
| QQQ | 715.68 | 746.04 | +4.24211938% |
| GOOGL minus QQQ | | | −2.40738954 percentage points |

The prices use Alpaca's split-, dividend-, and spin-off-adjusted OHLC.
The report retains coverage limitations and both credential-free request
citations. A positive GOOGL return coexists with negative relative performance.

| Research run | Raw planner proposals and Python decisions | Sources and result | Local inference |
| --- | --- | --- | --- |
| Initial | Market data and one search executed. A proposed invalid evidence update and an equivalent search were blocked. | Five dated discovery results, largely about QQQ. No source was selected for extraction. Partial, `repeated_action`. | 7 requests, 10,969 input and 1,288 output tokens, 148.58 s |
| After focused fixes | Market data and two searches executed. Two equivalent searches were blocked. | Ten dated discovery results, five with a company or benchmark match. No source yielded direct explanatory evidence or was selected for extraction. Partial, `repeated_action`. | 7 requests, 14,213 input and 1,578 output tokens, 54.56 s |

The first search repeated the comparison in its query. The second run
also used that query, followed by one that added generic technology-sector
event terms. These searches yielded contextual links without improving the
causal investigation. No hypothesis received a supporting or weakening
evidence ID. The quality and report checks preserved the measurements and
left causal resolution open. The successful controlled Alphabet extraction
was kept separate from the autonomous research state, so it was never
silently inserted as evidence for the price movement. Both M6 projections
passed citation validation. The selected report comes from the second run.

### Credits and offline regressions

| Probe or run | Searches | Extraction calls / URLs | Reserved credits | Per-request credits reported |
| --- | ---: | ---: | ---: | ---: |
| Targeted and broader discovery plus extraction | 2 | 1 / 1 | 3 | 2 |
| Initial autonomous investigation | 1 | 0 / 0 | 1 | 1 |
| Primary source extraction retest | 1 | 1 / 1 | 2 | 1 |
| Autonomous investigation after fixes | 2 | 0 / 0 | 2 | 2 |
| Total | 6 | 2 / 2 | 8 | 6 |

All eight requests returned HTTP 200. No Tavily billable operation was retried.
The shared validation ledger retained 12 of the 20 authorized credit
reservations. Both basic extractions reported zero credits for their individual
requests. The before and after `/usage` snapshots both reported 0 of 1,000
plan credits used and zero PAYGO usage. The account snapshot did not
reconcile with the six credits reported in the individual responses. Timing
or scope of that discrepancy was not verified. Local reservations remained
the enforcement boundary for the phase.
[Credit rules](https://docs.tavily.com/documentation/api-credits) ·
[Usage schema](https://docs.tavily.com/documentation/api-reference/endpoint/usage)

The checkout passed **435 offline tests** including the original 431 and
four focused regressions for bounded extraction, embedded instructions and
causal clauses, compound announcement requests, and post-measurement search
guidance. Dependency check passed. M5.1 remained **11/11**, M6 **13/13**, and
M7B **10/10**. The factual return and contradicted decline cases used zero web
searches. The syndication case grouped equivalent items as one discovery.
Alpaca News remained deferred.

### Saved reports and reproduction

The live Markdown, structured report, and metadata-only validation trace are
under the ignored repository path below.

```text
C:\Users\k3252\Developer\alphascope\outputs\reports\m7b-live-2026-12-07\googl-qqq.md
C:\Users\k3252\Developer\alphascope\outputs\reports\m7b-live-2026-12-07\googl-qqq.json
C:\Users\k3252\Developer\alphascope\outputs\reports\m7b-live-2026-12-07\validation-trace.json
```

The offline commands above reproduce the frozen acceptance tests. For a future
controlled live repetition, confirm free-only access and credit availability
again. From the checkout, run the phase harness retained in the validation
chat's `work/` directory. It temporarily enables the tool in process and uses
the shared 20-credit reservation ledger across invocations. Keep the same
user question, cutoff, and default runner limits.

```powershell
$harness = 'C:\Users\k3252\Documents\Codex\2026-12-07\files-pasted-by-the-user-alphascope\work\m7b_live_validation.py'
.\.venv\Scripts\python.exe -B $harness probe --free-confirmed
.\.venv\Scripts\python.exe -B $harness investigation --free-confirmed
```
