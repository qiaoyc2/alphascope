# M9 research reliability design

AlphaScope should find usable sources, spend the next request on a relevant document and keep the answer proportional to the evidence. Each stage needs its own measurements. A correct refusal can follow a discovery failure.

| Stage | Responsibility | Status |
| --- | --- | --- |
| M9A | Discovery breadth, authority and relevance, retained alternatives, compact source selection | Implemented and evaluated offline. [Validation](m9a_validation.md) |
| M9B | Adaptive replanning after failed, duplicate or rejected actions, distinct query generation, better use of open gaps and stop policy | Implemented and evaluated offline. [Validation](m9b_validation.md) |
| M9C | Evidence sufficiency, useful partial reports, completion semantics, source-date labels and separately authorized end-to-end acceptance | Planned, unimplemented |

## Control and trust

The local model interprets the objective and proposes one structured action at a time. Python owns scope, tool contracts, budgets, duplicate suppression, evidence checks, calculations and termination. Retrieved text stays untrusted. No additional inference, storage, billing or provider is needed. Configuration D remains the runtime default. Historical evaluations choose their own limits.

### Discovery

For a validated open search, ToolRegistry authorizes the greater of five and the requested count, capped by WEB_SEARCH_MAX_RESULTS. A single validated include domain expresses a targeted lookup and preserves a smaller count. The usual cap is five. This is a heuristic for intent. A date range, a topic or a bare short query does not narrow the candidate limit. Changing a count cannot bypass the existing search fingerprint. The same authorization is applied before recording and dispatch. The step note traces changed counts and the recorded action and capture store the effective request.

### Ranking and lifecycle

1. Search results remain in the validated capture, with source IDs, retrieval dates and provenance. Registration makes an ID addressable. Scope checks and completed extraction attempts restrict availability within this run.
2. The planner derives ranked leads from these IDs and the quality assessments. Event lookups require a direct event lead. General research can also consider relevant context. Known excluded, inaccessible and off-topic hits do not compete for prompt slots.
3. LeadPriority orders by requested period match, schedule signal, direct relevance, target in title, overlap with the question, target-specific authority, number of matching title terms, newest known publication day, then stable source ID. Earlier criteria dominate later ones. Period comparison reuses the fiscal year and quarter logic. An issuer signal uses the existing publisher or investor-section host and title checks. Regulator status requires a target title match. A possible calendar or an unclassified brand domain may deserve inspection even with weak metadata. None of these signals confirms a date.
4. Use one visible representative per existing article group. A failed or unsupported extract can expose another mirror. An admitted story suppresses its mirrors for selection. This changes no duplicate evidence rules. The event guard can put one promising issuer ahead of a proposed extraction, retaining the existing two-URL ceiling. Choosing the leading issuer alone leaves its alternatives unspent.
5. The recorded action documents selection and order. A failed action has an error and no invented per-page verdict. A successful action can still return missing, unsafe or unavailable pages. A bounded excerpt without an admitted finding is inspected but unverified. Only the quality gate links admitted evidence to supported findings. Attempt history is local to the run. No new retry path or persistent status is introduced.

### Recovery

Derive progress from the last result, its source assessment, admitted findings and ranked story representatives. Keep failure metadata separate from page status. The model sees a short hint alongside existing action, evidence and budget context. Python can redirect a redundant lookup to a matching unattempted primary. A repeat after an unsuccessful inspection with no viable lead can instead try an untested calendar, filing or newsroom channel. Keep validated date constraints and run the replacement through normal authorization. The search must leave capacity to inspect a result. A clean stop can be redirected to a concrete primary, never to a speculative new channel.

For a simple undated issuer announcement or regulator filing lookup, a matching primary title and attributed claim can exhaust the actionable gap when no other primary or non-web recovery tool remains. Stop unresolved and preserve the finding. Sufficiency, authentication, source safety, deadlines and duplicate limits retain precedence. See the [decision policy, measured costs and exceptions](m9b_validation.md).

### Context and observability

The planner gets at most four unexamined IDs, a remaining count and up to five separate inspection records. Titles are limited to 96 characters. General searches can include up to three title topics and an 80-character untrusted snippet outside historical as-of scope. Event lookups instead carry schedule signals. Only the last two inspections can include bounded grounded statements for general research. Full records remain in state. Existing goal, attempt, error, provenance and budget context stays in place. Character limits bound this projection but do not constitute an exact tokenizer guarantee.

Replay the captures and quality assessments to inspect the ordered signals, eligible IDs, outcomes and credit usage. The offline suite records candidate ordinals instead of raw messages. Compare scripted policy and serial loopback trajectories independently. Use known references, report validation and measured per-request tokens for checks. Reserve human review for readability and usefulness. No LLM judge is required.

## Deferred risks

Local source names, abbreviated issuer domains, missing dates, calendar layouts and syndication heuristics can mislead the ranking. A page absent from the authorized results cannot be ranked. M9B measures unnecessary discovery separately from missing coverage. M9C should assess whether qualified reports communicate scope and date provenance clearly. Live acceptance requires fresh authorization.
