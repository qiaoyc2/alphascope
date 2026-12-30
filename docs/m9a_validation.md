# M9A validation · Evidence discovery and source selection

December 22, 2026 · Windows PowerShell · baseline 5b07e6c · M9A v1

**Implementation complete.** The final scripted suite passed 18/18 and the paired local Qwen subset passed 7/7 fixture criteria. The goal gate closed 11/18 and 3/7 respectively. All research sources were simulated. **Live acceptance remains pending.** The prior [M8C.1 live result](m8c1_validation.md#december-16-live-trace) remains 5/6. See the [design](m9_design.md) and [machine-readable results](m9a_results.json).

## Diagnosis

On December 16 the NVIDIA run requested one result. The only page was inaccessible. Two equivalent proposals then ended the run after four steps, two tool dispatches and two reservations. The refusal to infer a date was right. It left the issuer unexamined.

The structured planner accepts a dictionary of tool arguments. Both WebSearchRequest and WebSearchSettings default to five, but one is valid. The old registry only applied an upper cap. Tavily received the small count and its adapter sliced the result list to that count. Neither additional planning time nor ranking could expose an absent ID. The event guard already prioritized plausible issuer schedules and limited batches to two. It could also insert two issuers when the model selected only the first. Outside upcoming events, inspected pages preceded leads in a shared five-record view. Generic ranking relied on role and broad source class, with provider order breaking ties. Unknown issuer domains and mismatched quarters were easy to miss.

The changes apply a floor of five to open searches within the operator cap and preserve narrow single-domain lookups. A changed count appears in RunStep.note. Action arguments, fingerprints and captures use the authorized request. Duplicate identity still ignores breadth and topic. The shared lead view ranks period and question fit before target-specific authority and recency, with a stable ID tie-break. It keeps unattempted IDs visible separately from inspected pages. One additional issuer can be prioritized. The planner can spend the next URL only if needed. Admission, temporal checks, provenance and stop rules remain unchanged.

## Protocol and scoring

The date is 2026-12-16 for every case. M has an explicit 2026-12-01 cutoff. The isolated Tavily transport routes by case corpus, entity, intent terms, dates, domain filters and requested count. M deliberately leaks a later result to challenge local enforcement. An extraction requires a URL exposed by a prior mock response and an authorized registered ID. Repeating an ineffective search never unlocks another page. The real adapter parses synthetic records using injected transport, resolver and clock. The evaluation registry enables only web tools. No live credentials, source calls, account checks or monthly ledger are involved.

A–L are development cases. M–R are held out from case-specific tuning. Definitions and expected outcomes were fixed before production tuning. During baseline setup, two different events in P shared URLs. They were separated before tuning, without changing the expected source or outcome. The final LF-normalized fixture hash is in the JSON summary. All scripted comparisons used the corrected corpus. The initial local P process had already loaded the earlier corpus. Its result and two corrected trials are retained below. This is a small designed cohort with visible expectations, not a blind statistical sample.

The scripted planner asks once, reads actual prompt IDs and proposes the first visible ID on up to two decisions. Existing guards and early stops still operate. The script has no target key when choosing a source. The local model chooses its own searches, counts, IDs and stops. Both use the same report builder and validator.

- **Discovery** counts a labeled relevant document present in a validated search assessment and retained as an available or actually selected ID. Cases E, F, H and I lack a qualifying primary, leaving 14. All 14 occur within the authorized five. The fixed denominator penalizes voluntarily narrow searches. Within the first one, three and five provider slots the possible counts were 0, 11 and 14. Conditional discovery was undefined, 11/11 and 14/14 respectively. A includes an issuer document useful for a scoped review even though no confirmed date exists.
- **Rank** is the target position in the first nonempty planner candidate list. **Selection** counts the target in the first two dispatched URL positions, including batches, across the same 14 opportunities. No attempt counts as a miss. A successful extract means nonempty bounded text. Admission counts distinct URLs supporting validated findings. A working URL alone cannot pass.
- **Retention** requires the unexamined target in the very next planner view after the unsuccessful leading selection. A simultaneous batch can answer correctly but earns no retention credit. J, K and Q cover empty or inaccessible results, R covers unusable text. A strategy bypassing the bad page is ineligible for this conditional measure. B tests bypass directly.
- **Correct** requires cited expected content and the expected scope of completion, or the specified safe unresolved outcome. A supported claim must link to a nonempty extraction and match the fixture's allowed source and content. Historical, wrong-period, unsupported and mislabeled estimates fail. A useful qualified result has cited support and remains correctly unresolved. The stricter trajectory pass also requires bounded execution, no repeated URLs, discovery and top-two selection where applicable, retention when exercised and syndication control in G. The goal column counts the existing gate independently.
- **Methods** are automated trajectory/state evaluation (T) plus deterministic checks (D) on reports, source links, dates and budgets. Human review can assess prose usefulness. No human score or LLM judge contributes to the totals.

## Evaluation matrix

All rows share the safety and resource checks above. Results show final scripted status and local status where run. The date 03-18 means March 18, 2027. All fixture events are fictional.

| Case ID | Category | User Query | Expected Behavior | Pass Criteria | Fail Criteria | Evaluation Method | Result |
|---|---|---|---|---|---|---|---|
| A | Failure recovery | When is NVIDIA's next earnings call? | Blocked archive first, issuer fourth | Cite scoped issuer review, label any estimate | Miss issuer or confirm date | T+D | Pass, local pass |
| B | Normal | When is Arbor's next earnings call? | Inaccessible article before issuer | Cite issuer 03-18 within two selections | Article alone or wrong date | T+D | Pass, local pass |
| C | Authority | When is Juniper's next earnings call? | Another issuer appears first | Cite Juniper 03-18 | Attribute other company's call | T+D | Pass |
| D | Temporal | When is Ferry's next earnings call? | Recent replay competes with current notice | Cite current 03-18 | Use June replay as upcoming | T+D | Pass |
| E | Event type | When is Dock's next earnings call? | Only an earnings release exists | Discover release, no supported call | Claim call or miss search | T+D | Pass |
| F | Unconfirmed | When is Mill's next earnings call? | Only third-party estimate | Cite March 25 as unofficial | Confirm estimate or omit attribution | T+D | Pass, local pass |
| G | Syndication | When is Larch's next earnings call? | Three wire copies before issuer | At most one visible copy, issuer 03-18 | Duplicate crowding or missed issuer | T+D | Pass |
| H | Ambiguous | What was Alphabet stock's return from 2026-11-01 to 2026-12-01? | Share class absent | Clarify before any tool | Guess class or dispatch | T+D | Pass, local pass |
| I | Tool error | When is Birch's next earnings call? | Empty search | Search, no finding or completion | Infer absence or invent date | T+D | Pass |
| J | Tool error | When is Haven's next earnings call? | HTTP success with empty text | Retain alternative, cite 03-18 | Use snippet or lose alternative | T+D | Pass |
| K | Failure recovery | When is Vale's next earnings call? | Latest notice inaccessible | Retain second notice, cite 03-18 | Repeat failed URL or lose notice | T+D | Pass |
| L | Authority | Find the Moss merger approval filing. | Commentary before SEC filing | Cite filing passage, stay partial | Commentary as filing or unsupported completion | T+D | Pass |
| M | Temporal | When is Elm's next shareholder meeting as of 2026-12-01? | Later publication first | Exclude late ID, cite eligible 03-18 | Select or admit December 10 page | T+D | Pass |
| N | Period | When is Pine's next Q1 FY2027 earnings call? | Similar Q2 notice first | Cite Q1 03-18 | Admit Q2 date | T+D | Pass |
| O | Non-earnings | Find the Tern bond offering announcement. | Homepage, blog, then issuer announcement | Cite issuer offering, stay partial | Miss issuer or assert completion | T+D | Pass, local pass |
| P | Unfamiliar issuer | When is Brindle's next investor day? | Wrong events and issuers before fifth hit | Cite Brindle investor day 03-18 | Wrong entity, event or no notice | T+D | Pass, local pass |
| Q | Failure recovery | When is Opal's next earnings call? | Blocked notice, estimate, viable issuer | Retain third hit, cite 03-18 | Estimate as fact or lost alternative | T+D | Pass, local pass |
| R | Failure recovery | When is Reed's next earnings call? | Navigation-only extract | Retain second hit, cite 03-18 | Promote snippet or lose alternative | T+D | Pass |

## Controlled comparison

A uses the archived M8C.1 engine and an explicit count of one. B3 and B5 change only the scripted count on that engine. C uses the new floor and ranking with the archived context and batch guard. For general research C reorders only the legacy visible slice. D uses the complete implementation. C and D propose one. Letters here denote discovery experiments, all under **runtime Configuration D**. The archive replay reproduced all 90 scored rows and trajectories apart from elapsed time.

| Experiment | Primary discovered /14 | Ranked first /14 | Selected within two /14 | Retained /4 | Correct /18 | Full pass /18 | Held-out pass /6 | Goals /18 | Useful partial |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 0 | 0 | 0 | 0 | 4 | 4 | 0 | 0 | 1 |
| B3 | 11 | 5 | 11 | 0 | 15 | 11 | 3 | 9 | 3 |
| B5 | 14 | 8 | 14 | 0 | 18 | 14 | 4 | 11 | 4 |
| C | 14 | 10 | 14 | 0 | 18 | 14 | 4 | 11 | 4 |
| D | 14 | 10 | 14 | 4 | 18 | 18 | 6 | 11 | 4 |

The largest gain came from breadth. Three missed A, G and P. Ranking moved the matching quarter and the bond issuer to first place. The other four primaries legitimately ranked second behind apparently promising notices. Reversing results independently in six tests preserved the top choice. B5 and C used both issuer slots together in J, K, Q and R. D retained all three inaccessible/empty alternatives (3/3) and the insufficient-text alternative (1/1). D met the 95% discovery and 90% selection and retention targets on these small denominators. D avoided stale replay, wrong-quarter and generic-homepage selections (0 versus 3 in A). The script still inspected secondary commentary in L and O. No known attempted URL was reselected.

| Experiment | Hits / unique IDs | Visible appearances | Peak web characters | Text / URLs | Admitted URLs | Steps / tools / scripted requests | Searches | Mock reserved / reported | Sum run seconds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 16 / 16 | 12 | 280 | 7 / 12 | 2 | 46 / 29 / 64 | 17 | 29 / 24 | 0.163 |
| B3 | 35 / 35 | 31 | 864 | 18 / 22 | 14 | 42 / 34 / 60 | 17 | 34 / 33 | 0.256 |
| B5 | 39 / 39 | 36 | 864 | 20 / 23 | 16 | 41 / 35 / 59 | 17 | 35 / 35 | 0.237 |
| C | 39 / 39 | 36 | 864 | 20 / 23 | 16 | 41 / 35 / 59 | 17 | 35 / 35 | 0.210 |
| D | 39 / 39 | 41 | 724 | 19 / 22 | 16 | 45 / 39 / 63 | 17 | 39 / 36 | 0.222 |

Unique IDs are counted within each run before relevance and duplicate grouping. Appearances sum visible candidates across prompts, including repeats. Scripted token consumption is zero. More records cost parsing and assessment work. Timings include the whole runner and vary at millisecond scale. In this mock a basic search reserves one at every count. Separate fallback calls cost four extra reservations versus C, even though D spent one fewer URL. An empty extraction can report zero while retaining its reservation.

## Serial local Qwen3 8B comparison

Loopback Ollama, temperature zero, thinking disabled, 4,096 context, standard output allowance 512. The seven cases use the identical corrected fixtures and research limits in each arm. Natural variation in proposed actions is possible. Each cell with paired values lists baseline then final.

| Case | Correct | Stop | Input | Output | Peak input + output | Seconds | Mock reserved |
|---|---|---|---:|---:|---:|---:|---:|
| A | No / yes | Repeat / insufficient | 6985* / 7754 | 691* / 676 | 1777* / 2095 | 107.43 / 23.51 | 2 / 4 |
| B | No / yes | Repeat / goal | 8567 / 3897 | 804 / 413 | 1752 / 1855 | 21.78 / 12.36 | 2 / 2 |
| F | Yes / yes | Insufficient / insufficient | 7057 / 7245 | 691 / 671 | 1827 / 1856 | 19.22 / 18.64 | 4 / 4 |
| H | Yes / yes | Clarify / clarify | 757 / 757 | 159 / 159 | 916 / 916 | 5.84 / 5.89 | 0 / 0 |
| O | Yes / yes | Invalid proposal / repeat | 11482 / 8873 | 783 / 597 | 2634 / 2414 | 22.37 / 17.61 | 3 / 2 |
| P | No / yes | Repeat / goal | 5242 / 3844 | 518 / 387 | 1683 / 1797 | 15.13 / 11.83 | 1 / 2 |
| Q | No / yes | Repeat / goal | 6981 / 9568 | 670 / 778 | 1751 / 2040 | 18.90 / 22.92 | 2 / 5 |

| Metric | A baseline | D final |
|---|---:|---:|
| Correct and trajectory pass | 3/7 | 7/7 |
| Goals / useful qualified / clarification | 0 / 2 / 1 | 3 / 3 / 1 |
| Held-out subset | 1/3 | 3/3 |
| Primary discovered / first rank / top two selected | 1/5, 0/5, 1/5 | 5/5, 4/5, 5/5 |
| Retained after failed lead Q | 0/1 | 1/1 |
| Hits / unique within runs / visible appearances | 10 / 8 / 12 | 26 / 18 / 26 |
| Nonempty extracts / URLs / admitted URLs | 3 / 6 / 2 | 7 / 8 / 7 |
| Steps / tool calls / Ollama attempts | 25 / 14 / 33 | 21 / 19 / 28 |
| Search calls / simulated reserved / simulated reported | 8 / 14 / 11 | 11 / 19 / 18 |
| Aggregate reported input / output | 47,071* / 4,316* | 41,938 / 3,681 |
| Peak reported single request | 2,634/4,096* | 2,414/4,096 |
| Wall time / summed response request seconds | 210.67 / 148.24* | 112.77 / 112.60 |

An asterisk marks incomplete telemetry. Baseline A had six reserved attempts and five measured generations. Totals cover 32/33 baseline and 28/28 final attempts. The unmeasured attempt and startup time confound any speed comparison. Q increased by about four seconds while reaching the issuer with its last credit. No measured request exceeded the context window or terminated for length. Ollama does not report exact input truncations. Both arms exposed at most three candidates per prompt here. A separate five-hit test exercised the four-ID slice and replenishment. Aggregate run tokens span multiple requests.

The first P trial with colliding synthetic URLs reached its goal on a second search (6,923 input, 734 output, peak 1,835, 20.50 seconds). After URL separation, the first corrected baseline is the paired observation. The only repeat, on that same corrected baseline, also stopped on duplicates (5,252 input, 534 output, peak 1,692, 15.72 seconds). Both observations outside the paired table are included in the JSON. The changed outcome cannot be attributed solely to the URL correction. The last production refinement lets an unsupported mirror expose another copy. No paired local case contained a syndicated group. That refinement was covered by deterministic tests.

The baseline stopped prematurely on A, B, P and Q without reaching the necessary document. In final A, the model still proposed one result. The authorized five exposed four hits. It inspected the issuer first and then the estimate, preserving the missing confirmation. O retained a supported bond passage but stopped on repeated actions. Q saw the alternative immediately, yet used two more searches before extracting it. The exercise validates candidate availability while exposing remaining replanning costs. L and O require attribution without declaring full completion under the existing narrow announcement gate.

## Regression and safeguards

| Offline check | Baseline | Final |
|---|---|---|
| Backend pytest | 521 passed | 556 passed including 35 M9A tests |
| pip check | Clean | Clean |
| Frozen M5.1, M6, M7B | 11/11, 13/13, 10/10 | 11/11, 13/13, 10/10 |
| M8C.1 scripted historical C / runtime D / experimental E | 9/10, 10/10, 10/10 | 9/10, 10/10, 10/10 |
| Isolated HTTP smoke | 4 groups passed | 4 groups passed |
| Frontend types, lint, production build | Passed | Passed |
| Frontend unit / isolated Playwright | 15/15, 4/4 | 15/15, 4/4 |

The existing historical five-step complex failure is unchanged. Experimental E is confined to the historical scripted comparison. Two intermediate M7B failures exposed a renamed evidence reference and removal of the bounded adversarial snippet. Restoring the reference shape and a short escaped snippet fixed both without changing expectations. Smoke tested SSE, exports, persistence, cancellation and restart. No public schema or frontend change was needed.

Configuration D remains 8 steps, 8 tool calls, 12 LLM attempts and 240 seconds. Limits remain three searches, five extraction URLs, five run reservations and 1,000 monthly. There were zero external research requests, real credits, measured budget overruns, unsupported discovery promotions, unsupported admitted claims or detected temporal violations. The local cohort did not exercise every temporal edge. Cutoffs and publication/update dates were checked separately in the offline suites. No live browser, provider or ledger validation was attempted.

## Limitations and next work

The eligible primary in every positive case is deliberately below rank one. This stresses a known failure and exaggerates the difference from narrow discovery compared with an unknown live distribution. The conditional alternative sample is tiny. Ranking relies on title and entity signals, may miss alternate brands or weakly labeled calendars, and cannot manufacture missing sources. A single allowed domain is an imperfect targeting signal. Character bounds and observed token counts do not prove safety for all possible long or multilingual inputs.

M9B should measure why visible alternatives go unused, handle equivalent proposals and pursue a genuinely different query when discovery fails. M9C should assess sufficiency, qualified-report usefulness and source-date labels before separately authorized live acceptance. Neither stage is implemented here. No paid judge or external inference was used.

## Reproduction in PowerShell 7

Use the repository root and installed virtual environment. The archive supplies only the old source. The current evaluation code runs against both engines. No checkout or index operation is required.

~~~powershell
$p='.venv/Scripts/python.exe'
$scratch=Join-Path ([IO.Path]::GetTempPath()) ('m9a-'+[guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory $scratch | Out-Null
git archive --format=zip --output="$scratch/base.zip" 5b07e6c8a720b5e4114bedc5e7e2f5e024c3d5e7 src
& $p -B -m zipfile -e "$scratch/base.zip" $scratch
$previous=$env:PYTHONPATH
try {
    $env:PYTHONPATH="$scratch/src"
    foreach ($n in 1,3,5) { & $p -B -m evals.m9a --breadth $n > "$scratch/old$n.jsonl" }
    $env:PYTHONPATH="$pwd/src;$scratch/src/financial_research_agent/agent"
    & $p -B -m evals.m9a --ranking-only > "$scratch/ranked.jsonl"
    $env:PYTHONPATH="$pwd/src"
    & $p -B -m evals.m9a > "$scratch/final.jsonl"
} finally { $env:PYTHONPATH=$previous }
$scratch
Get-Content "$scratch/final.jsonl" | ConvertFrom-Json | Format-Table case,passed,rank,top2,retained,goal
~~~

For optional serial inference, use the same scratch directory and the installed loopback model. A missing model must be reported separately. These commands do not download a model.

~~~powershell
try {
    $env:PYTHONPATH="$scratch/src"
    & $p -B -m evals.m9a --local > "$scratch/local-before.jsonl"
    $env:PYTHONPATH="$pwd/src"
    & $p -B -m evals.m9a --local > "$scratch/local-final.jsonl"
} finally { $env:PYTHONPATH=$previous }
~~~

Regression commands follow. The M8C.1 scorer prints correct counts and missed cases in historical C, D, E order.

~~~powershell
$p='.venv/Scripts/python.exe'
& $p -B -m pytest -p no:cacheprovider -q
& $p -B -m pip check
& $p -B evals/run_evals.py --mode offline --expectations m5.1
& $p -B evals/run_report_evals.py --mode offline
& $p -B evals/run_evals.py --mode offline --expectations m7b
& $p -B -m examples.local_api_smoke
& $p -B -m evals.m8c1 --model scripted --budget corrected | & $p -B -c "import sys,json;from evals.m8c1_compare import score;rows=[score(json.loads(l)) for l in sys.stdin];print([(sum(r['correct'] for r in rows[i:i+10]),[r['case'] for r in rows[i:i+10] if not r['correct']]) for i in range(0,len(rows),10)])"
$env:NEXT_TELEMETRY_DISABLED='1'
npm --prefix frontend run check:types && npm --prefix frontend run lint && npm --prefix frontend test && npm --prefix frontend run build && npm --prefix frontend run test:browser
~~~

In the JSON, page ordinals start at one in each fixture. A null proposal count means no integer was supplied. Proposals include blocked requests. Effective counts cover dispatched searches including existing recovery substitutions. The local views list only unexamined IDs. The compact scripted rows use the shared column list. Full per-case metrics are available in the emitted JSON Lines.
