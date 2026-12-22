# AlphaScope M8 product design

Approved December 8, 2026. M8A delivers the local API, persistence, and research-session infrastructure. M8B covers frontend implementation and M8C covers live end-to-end validation, each subject to separate approval.

## V1 workspace

Use a dark-first, minimalist research dashboard with Linear-inspired navigation and a three-panel workspace. Build the complete workflow before investing in advanced visual polish.

- **Left panel** contains Overview, New research, Settings, and all research conversations with titles, execution states, and unread or clarification indicators. The overview cards filter this sidebar.
- **Center panel** contains submitted questions, research responses, supported findings, clarification requests, actual research activity, and a question input.
- **Right panel** adapts to the question. For market research it can show observed prices, return metrics, and benchmark comparisons. It can also show evidence, citations, leads, hypotheses, activities, and report exports. A factual announcement question can show evidence and sources without a chart.

Overview contains a research question input and three cards named Total sessions, Sufficient sessions, and Needs review. The conversation list lives in the sidebar. Settings contains runtime configuration and provider usage.

The planned frontend stack is Next.js, TypeScript, Tailwind CSS, shadcn/ui, Recharts, and Lucide. M8A adds a lightweight layered backend around the existing engine. Domain models, research decisions, quality gates, calculations, and report semantics remain owned by M1–M7B.

## Deferred research and market features

- General market overview, indices and sector performance, financial news feeds, earnings calendars, and economic calendars.
- Alpaca News, advanced event studies, intraday market data, syndicated-content and cross-domain mirror detection, primary-source selection, source-relevance ranking, historical webpage version verification, runtime LLM benchmarking, and provider-credit reconciliation.
- Full multi-turn research continuation, advanced financial chart interactions, dashboard customization, and advanced frontend polish.

### Deferred research composer keyboard behavior

Apply the same submit shortcut to the Overview and conversation composers. Enter submits a valid question and Shift+Enter inserts a newline. Enter during IME composition, whitespace-only input, and disabled or busy states must leave the draft intact. Preserve the existing duplicate-submission safeguards.

## Deferred personal investment intelligence

A later version could let users maintain ticker watchlists and see the latest observed price, its timestamp and freshness, historical trends, and relevant company developments. Users could optionally register the ticker, purchase price and date, share count, investment horizon, risk tolerance, and target return.

Possible alerts include an observed price crossing below the purchase price, custom price or loss thresholds, target returns, and material company events. Observed crossings and predicted downside risks require separate labels and deduplication.

Research into plausible future price ranges could combine historical trends, fundamentals, statistical forecasts, and events. Bullish, baseline, and bearish scenarios would need explicit uncertainty, out-of-sample evaluation, and look-ahead leakage prevention.

A future exit analysis could weigh cost basis, unrealized return, expected upside and downside, investment horizon, risk tolerance, market and company events, transaction costs, relevant tax considerations, and forecast uncertainty. The aim is evidence-based decision support and improved risk-adjusted outcomes. Users make all investment decisions. Forecasts and exit analyses are uncertain, and execution remains manual.

## Deferred research modes

Quick Research could favor low latency for straightforward facts. Standard Research would balance evidence quality, time and provider use. Deep Research could offer extra bounded local planning for questions with unresolved evidence. The M8C.1 experiment found no additional correct local outcomes under the larger ceiling. Revisit this idea after testing discovery breadth and repeated proposals on fresh cases.

Any future mode must preserve evidence requirements, early stopping, explicit resource limits, external-provider safeguards, accurate execution and goal status, and cooperative cancellation. The keyboard behavior above remains deferred. M8C.1 adds no mode selector.
