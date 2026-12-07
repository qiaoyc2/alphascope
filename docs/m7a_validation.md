# M7A — Alpaca historical market data validation

Implementation validated December 6; live validation completed December 7, 2026
(America/Los_Angeles). Scope ends at M7A.

## Architecture and provider selection

`AlpacaProvider` implements the existing `MarketDataProvider.get_price_history`
protocol. `MarketDataTool`, the existing registry/runner, observations, state,
M5 quality checks, and M6 report builder remain the research path. The planner
continues to request `market_data`. No second research agent was added.

`create_market_data_provider(load_market_data_settings())` selects the backend.
The default is Yahoo, including when Alpaca credentials are absent. Activating
`MARKET_DATA_PROVIDER=alpaca` selects Alpaca without fallback. A missing key then
produces `MISSING_CREDENTIALS` at the tool boundary. Yahoo remains explicitly
selectable. Fixture runs do not load or require Alpaca credentials.

Settings load the checkout's `.env` explicitly; process values win. Existing
SEC and LLM configuration is preserved. Keys use `SecretStr`; credentials are
headers only, never source URLs, result payloads, or printed configuration.
No local `.env` was edited during implementation. The successful live phase
changed only its provider selector, as authorized; all other local settings were preserved.

## Official contract verified

Sources checked December 6, 2026:

- [Single-symbol historical bars](https://docs.alpaca.markets/us/reference/stockbarsingle-1)
- [Multi-symbol historical bars](https://docs.alpaca.markets/us/reference/stockbars)
- [Market Data API plans](https://docs.alpaca.markets/us/docs/about-market-data-api)
- [Market data FAQ, authentication and feeds](https://docs.alpaca.markets/us/docs/market-data-faq)
- [yfinance history parameters](https://ranaroussi.github.io/yfinance/reference/yfinance.price_history.html)
- [yfinance split and dividend repair behavior](https://ranaroussi.github.io/yfinance/advanced/price_repair.html)

The implementation uses only `GET https://data.alpaca.markets/v2/stocks/{symbol}/bars`
with `timeframe=1Day`, inclusive start/end, explicit feed and adjustment, USD,
ascending sort, a page limit, and `next_page_token`/`page_token`. `asof=-` disables
implicit symbol-name mapping. Source URLs retain the original request parameters
without page tokens. The complete response sequence must finish before success.

Both inclusive calendar boundaries are constructed in `America/New_York`, ending
at 23:59:59.999999 local time. Returned timestamps retain offsets; trading dates
are interpreted in New York, including DST changes. Yahoo's exclusive end is
still advanced one day by its existing adapter.

## Free-first limits and errors

The documented Basic plan has 200 historical requests/minute, history since 2016,
and a restriction on the latest 15 minutes. Historical SIP access can therefore
be available outside that interval; credentials and actual entitlement still
require live verification. SIP is consolidated coverage; IEX is one exchange.
IEX volume is explicitly labeled as such. A successful explicit feed request is
recorded as accepted, while `actual_feed` stays unknown because bars do not echo
it. No IEX substitution occurs after SIP denial.

This implementation accepts only SIP/IEX and raw/all, and conservatively rejects
daily ranges whose end enters the latest 15 minutes even for an entitled account.
It has no subscription-upgrade, trading, brokerage, account, or billing calls.
The origin is restricted to the official data host and redirects are disabled.

Defaults: 10-second timeout, one retry, 20 pages, 1,000 bars/page, and an 8 MB
response/page cap. Configuration bounds retries to two, pages to 100, and page
size to 10,000. Calls are spaced at least 0.31 seconds apart per provider instance;
this is not a shared quota coordinator. Retryable 429/5xx/network failures are
bounded. Long `Retry-After` delays return a rate-limit error for later retry.
401, 403, invalid parameters/adjustments, malformed JSON/bars, no data, and
pagination failures have explicit error categories. Error text is sanitized.
HTTP attempt counts include retries/pages, including failed benchmark retrievals.

## Price and coverage semantics

The shared `PriceBar.adjusted_close` becomes optional; existing Yahoo captures
retain that separate field. Alpaca never fills it. For Alpaca raw, OHLC is
unadjusted. For Alpaca all, OHLC itself contains split, cash-dividend, and spin-off
adjustments; split adjustments also affect volume. No second adjustment is made.
The history records OHLC basis, exact methodology, adjustment mode, volume basis,
requested/confirmed feed information, timestamp, currency, request, and warnings.
Incompatible requests for raw/adjusted closes fail explicitly.

Yahoo keeps its legacy `raw_close` enum and adjustment-policy string for old
captures, but new metadata warns that Yahoo Close may already reflect splits.
It is not declared equivalent to Alpaca raw. Yahoo adjusted-close methodology is
also not declared equivalent to Alpaca's spin-off-inclusive all mode. Labels alone
cannot establish equivalent corporate-action methods.

Nonfinite, missing, negative/zero prices, inconsistent OHLC, noninteger/negative
volume, invalid dates and out-of-range bars fail. Conflicting duplicate dates
fail; exact duplicates are deduplicated with a warning. Out-of-order bars are
sorted with disclosure. Empty weekends/holidays return `NO_DATA`. Half-days are
not expanded into fabricated sessions. No exchange-calendar completeness claim
is made. Endpoint mismatch and gaps longer than four calendar days are warnings,
not proof of missing sessions; holidays, listings and suspensions remain possible.

## Deterministic comparison and research/report integration

`compare_providers` accepts normalized histories and matches ticker, requested
interval, currency, methodology, and feed coverage. It aligns common dates and
lists dates seen on only one side. Compatible captures yield endpoint closing
differences (left minus right and percent of right) and return differences in
percentage points using existing calculators. Default warning thresholds are
1% of the right close and 0.5 percentage points of return, configurable in Python
and the demo. Calendar-gap thresholds are configurable in Python.

Incompatible bases, uncertain cross-provider method equivalence, or differing
feeds suppress numerical discrepancy metrics. Raw captures from two providers
can be compared only when their declared methodologies and feed coverage agree.
The test fixtures exercise this compatible path; current Yahoo/Alpaca defaults
conservatively yield a structured noncomparable result. Neither source is chosen
as correct. This milestone does not add a corporate-action reconciliation engine.

Provider captures retain distinct source/retrieval metadata. Observations name
their provider, basis and feed. M5 comparability includes methodology, feed,
currency and effective dates before flagging conflicts. Agreement does not confer
independent verification, since upstream feeds can overlap. Reports use the actual
available basis for metrics and disclose provider, adjustment, feed, session count,
coverage limits and retrieval timestamp. Benchmark reports retain both providers
and feeds. Request citations pass through the existing M6 URL-redaction layer.
Financial values continue to come from deterministic calculations, not the LLM.

## Offline validation

- Full suite: **375 passed**, including all **305** existing tests and **70** new tests.
- Dependency check: **No broken requirements found**.
- M5.1 offline evaluations: **11/11 passed**.
- M6 offline report evaluations: **13/13 passed**.

Mocked tests cover authentication headers, selection, missing credentials without
fallback, raw/all and SIP/IEX metadata, pagination and attempt accounting,
boundaries/DST, duplicates/order, invalid bars and response shapes, empty and
partial sessions, rate limits, auth/entitlement denial, adjustment rejection,
timeouts, server failures, origin restrictions, comparisons and configurable
thresholds, gaps, state serialization, M5 incompatibility, M6 attribution and
citations, and the CLI's explicit second-provider opt-in. No tests access the
network or perform paid/trading requests. No dependencies were added.

## Live validation and Yahoo comparison findings

**Succeeded December 7, 2026 (America/Los_Angeles).** The initial implementation
was validated offline December 6 with live validation deferred. After the user
configured local credentials, this phase verified actual historical SIP access.

### Configuration and security checks

Both credentials were present; only presence booleans were printed. Git confirmed
`.env` is ignored and untracked. Alpaca requests were guarded to allow only GET
requests to `https://data.alpaca.markets/v2/stocks/GOOGL/bars` and the corresponding
QQQ bars path, with this exact historical interval, `1Day`, and `feed=sip`.
No account, trading, order, billing, subscription, or IEX endpoints were accessed.
Seven Alpaca HTTP requests returned 200: four raw/all captures and three requests
through the end-to-end research scenarios. All returned data on a single page;
no live retries were needed. Two Yahoo retrieval sequences were also completed.
Only historical requests eligible under the documented Basic limits were made.
No subscription was purchased or changed and no paid service was invoked.

Historical SIP entitlement is established for these symbols, interval and request
times only. This does not establish recent/realtime SIP access or the account's
subscription tier; no account or billing API was queried.

### Live prices and session alignment

Requested and effective dates are **2026-08-28 through 2026-10-12, inclusive**
for every capture. Each contains **31 sessions**. All raw/all Alpaca captures and
Yahoo captures have the same 31 trading dates; there are **zero Alpaca-only or
Yahoo-only dates**, zero conflicting duplicates, and no normalization warnings
beyond unverified calendar completeness. Prices below are USD, as retrieved.

| Provider / price basis | Ticker | Sessions | Starting close | Ending close | Endpoint return |
| --- | --- | ---: | ---: | ---: | ---: |
| Alpaca SIP raw | GOOGL | 31 | 346.59000000 | 352.72000000 | +1.76866038% |
| Alpaca SIP raw | QQQ | 31 | 716.43000000 | 746.04000000 | +4.13299276% |
| Alpaca SIP all-adjusted OHLC | GOOGL | 31 | 346.10000000 | 352.45000000 | +1.83472985% |
| Alpaca SIP all-adjusted OHLC | QQQ | 31 | 715.68000000 | 746.04000000 | +4.24211938% |
| Yahoo Close (legacy raw_close; split basis) | GOOGL | 31 | 346.58999634 | 352.72000122 | +1.76866180% |
| Yahoo separate adjusted close | GOOGL | 31 | 346.36737061 | 352.72000122 | +1.83407305% |
| Yahoo Close (legacy raw_close; split basis) | QQQ | 31 | 716.42999268 | 746.03997803 | +4.13299075% |
| Yahoo separate adjusted close | QQQ | 31 | 715.68426514 | 746.03997803 | +4.24149508% |

Alpaca all-adjusted OHLC carries the documented split/dividend/spin-off basis;
its raw OHLC is unadjusted. Yahoo supplies its own Close and separate adjusted
close; the adapter does not certify equivalence to either Alpaca methodology.
Yahoo's feed is not independently identified by its response. The historical
Alpaca requests explicitly selected SIP and succeeded; bars do not echo the feed,
so the captures retain `actual_feed=null` and an explicit acceptance statement.

### Benchmark returns and provider comparison

All within-provider benchmark calculations use the same 31 common dates.
Relative performance means GOOGL return minus QQQ return in percentage points.

| Provider / basis | GOOGL return | QQQ benchmark return | Relative performance (pp) |
| --- | ---: | ---: | ---: |
| Alpaca SIP raw | +1.76866038% | +4.13299276% | -2.36433238 |
| Alpaca SIP all-adjusted | +1.83472985% | +4.24211938% | -2.40738954 |
| Yahoo adjusted close | +1.83407305% | +4.24149508% | -2.40742202 |

The deterministic cross-provider service marks both raw-mode and adjusted-mode
comparisons **not comparable** for both tickers. Method equivalence is unverified
and Yahoo feed coverage is unspecified. It therefore emits **no cross-provider
closing-discrepancy or return-difference metric**. This is an explicit limitation,
not a provider failure and not a selection of a correct price. Alpaca's adjusted
GOOGL endpoints (346.10, 352.45) differ from Yahoo's adjusted endpoints
(346.36737061, 352.72000122); the cause was not established. Similar-looking returns
do not prove methodological equivalence, independence, or correctness.

### AlphaScope integration checks

Two end-to-end runs used the existing `ResearchRunner`, `ToolRegistry`, and live
Alpaca provider: a GOOGL adjusted endpoint return, and GOOGL versus QQQ adjusted
returns. The validation router supplied only fixed intent and tool arguments;
it supplied no financial values, evidence, or source details. It made no LLM
network requests. This validates the real research/data/state/quality/report path,
not free-form LLM planning quality.

Both runs stopped as `goal_satisfied` through M5, with quality `sufficient`, no
contradictions, `live_provider` observations, and no independent-verification claim.
Both `ResearchState` and full `ResearchRun` JSON round-tripped successfully. M6
metrics retain Alpaca, SIP, the adjustment basis, 31 sessions, actual endpoints,
retrieval timestamps, and actual credential-free data-request citations.
The benchmark report cites both symbols' requests.

Artifacts are saved under:

`C:\Users\k3252\Documents\Codex\2026-12-06\files-pasted-by-the-user-alphascope\outputs\m7a-live-2026-12-07`

- `alpaca_return_report.md` and `alpaca_benchmark_report.md`: generated M6 reports.
- Corresponding `*_report.json`, `*_research_run.json`, and `*_quality.json`:
  complete report/state and quality traces.
- `alpaca_{raw,all}_{GOOGL,QQQ}.json` and `yahoo_{GOOGL,QQQ}.json`:
  six normalized captures with OHLCV, timestamps where supplied, and provenance.
- `live_validation.json`: exact values, benchmark results, date alignment,
  comparison limitations, and sanitized Alpaca HTTP audit.
- `m7a_validation.md`: a copy of this updated validation document.

The complete offline suite was rerun: **375 passed in 3.22 seconds**.
Dependency check: **No broken requirements found**. The earlier M5.1 11/11 and
M6 13/13 offline evaluation results above remain from the implementation phase.

### Local provider activation and remaining limitations

After the live, integration and offline checks succeeded, only
`MARKET_DATA_PROVIDER` in the existing local `.env` was changed from Yahoo to
`alpaca`. Credentials, feed/adjustment, SEC and LLM entries were preserved.
`ALPACA_STOCK_FEED=sip` and `ALPACA_ADJUSTMENT=all` remain the effective settings.
Yahoo stays independently selectable with `--provider yahoo` or a process-level
`MARKET_DATA_PROVIDER=yahoo` override; no fallback was introduced.

Session agreement is a cross-capture check, not an independent exchange-calendar
audit. Daily-bar coverage does not prove completeness within each session, and
partial sessions, halts and late corrections are not verified. Corporate-action
methodology equivalence, volume reconciliation and cross-provider correctness
remain unresolved. Yahoo retrieval emitted upstream pandas deprecation warnings
but returned valid normalized histories. Live checks did not test pagination or
failure/retry branches because every request succeeded on its first single page;
those remain covered by mocked offline tests. No recent/realtime entitlement,
account state or paid plan was inspected.

This live phase changes only `docs/m7a_validation.md` and the Git-ignored local
provider setting; source/test files remain the previously uncommitted M7A work.
The branch remains `main` at `ca00aeb`, with 13 modified and 6 untracked M7A files.
The `.env` remains ignored and untracked. No commit, push, history operation or
M7B work occurred. Existing M1–M6 validation documents remain intact.

## Local setup and reproduction

Enter keys locally in the existing Git-ignored `.env` without sharing them in chat.
Preserve the SEC/LLM entries, then set:

```dotenv
MARKET_DATA_PROVIDER=alpaca
ALPACA_API_KEY_ID=<local key>
ALPACA_API_SECRET_KEY=<local secret>
ALPACA_DATA_BASE_URL=https://data.alpaca.markets
ALPACA_STOCK_FEED=sip
ALPACA_ADJUSTMENT=all
```

Use `MARKET_DATA_PROVIDER=yahoo` for Yahoo. A denied SIP request must be investigated
locally; no paid entitlement is enabled automatically. Explicitly select IEX only
when its narrower coverage is intended.

```powershell
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -q
.\.venv\Scripts\python.exe -B -m pip check
.\.venv\Scripts\python.exe -B evals\run_evals.py --mode offline --expectations m5.1
.\.venv\Scripts\python.exe -B evals\run_report_evals.py --mode offline
.\.venv\Scripts\python.exe examples\market_data_comparison_demo.py --ticker GOOGL --start 2026-08-28 --end 2026-10-12 --provider alpaca
.\.venv\Scripts\python.exe examples\market_data_comparison_demo.py --ticker QQQ --start 2026-08-28 --end 2026-10-12 --provider alpaca --compare --json
# Raw-only capture (not automatically comparable to Yahoo Close):
.\.venv\Scripts\python.exe examples\market_data_comparison_demo.py --ticker GOOGL --start 2026-08-28 --end 2026-10-12 --provider alpaca --adjustment raw --basis raw_close --json
```

The comparison demo makes one provider request sequence unless `--compare` is
explicit. JSON includes normalized bars and provenance; a failed second provider
retains the first capture and returns a nonzero exit status. The existing research
demo's live-market scenario now honors provider settings.

## Files and Git

Created:

- `src/financial_research_agent/providers/alpaca.py`
- `src/financial_research_agent/providers/market_data_comparison.py`
- `examples/market_data_comparison_demo.py`
- `tests/test_alpaca.py`
- `tests/test_market_data_comparison.py`
- `docs/m7a_validation.md`

Modified:

- `src/financial_research_agent/providers/market_data.py`
- `src/financial_research_agent/providers/yahoo_finance.py`
- `src/financial_research_agent/config.py`
- `src/financial_research_agent/tools/market_data.py`
- `src/financial_research_agent/agent/observe.py`
- `src/financial_research_agent/agent/premise.py`
- `src/financial_research_agent/agent/quality.py`
- `src/financial_research_agent/agent/report_metrics.py`
- `src/financial_research_agent/agent/report.py`
- `examples/autonomous_research_demo.py`
- `examples/market_data_demo.py`
- `.env.example`
- `README.md`

Starting branch: `main`; starting commit: `ca00aeb` (M6). Working tree was clean
before edits. M7A changes are left uncommitted. No commit, push, rebase, reset,
remote changes, or history changes were performed. M1–M6 validation documents are
unchanged. No M7B work was started.

Suggested commit message:

`feat: add Alpaca historical market data and provider comparison (M7A)`
