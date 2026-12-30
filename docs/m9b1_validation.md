# M9B.1 budget comparison

**Decision.** Keep D as the default. D+ missed the predeclared local adoption criteria.

The baseline is the uncommitted M9B implementation on top of `8f76b83`. M9B.1 adds only an offline experiment, tests and results. The historical C fixture still requires six planning steps and correctly stops unresolved at five. This experiment compares the current default D with the proposed D+ under different workloads.

## Method and decision rule

Both arms run the same goal interpreter, M9B planner, tool registry, evidence checks and validated report. All research records are synthetic with a 2026-12-16 reference date. The Tavily adapter uses the fixture transport, simulated resolution, fixed clock and no monthly ledger. Required topics, entity, dates, domains and breadth determine discovery independently of request number. A compound query can retrieve several relevant documents. The scripted probe follows a fixed query list and picks visible ranked IDs. The serial loopback qwen3:8b runs choose their own queries and batches, with temperature zero, thinking off, 4,096 context and the existing retry settings. Arm order alternates between questions. Changing a budget also changes the model's remaining-budget context, so proposals may diverge before a limit binds.

| Arm | Steps / tools / model requests / seconds | Searches / URLs / reserved credits |
|---|---|---|
| D | 8 / 8 / 12 / 240 | 3 / 5 / 5 |
| D+ | 10 / 10 / 15 / 300 | 4 / 6 / 7 |
| planning | D+ | D |
| credits | D | 3 / 5 / 7 |
| urls | D | 3 / 6 / 5 |
| search | D | 4 / 5 / 5 |
| web | D | 4 / 6 / 7 |
| web6 | D | 4 / 6 / 6 |

Monthly reservations stay capped at 1,000. The two failure and duplicate limits remain at two. All limits are per evaluation run. No provider accounts, usage history or live billing are consulted.

**Coverage** counts each requested claim once, linked to its expected page and bounded, eligible extract. Check provenance, authorization through prior discovery, unique dispatched fingerprints and URLs, configured resource ceilings, evidence IDs and citations. An event date must be confirmed in the cited issuer schedule and satisfy the goal. An admitted disclosure requires its exact attributed sentence. The existing gate leaves compound disclosure requests open, even when all requested facts are cited. The cancelled control requires inspection of the cancellation without a supported date. The empty control requires a search and no invented claim. A coverage pass can coexist with a blocked final proposal. Stop reasons and goal satisfaction are reported separately.

Before execution the default-change test required at least two newly covered local cases with new cited targets across both event and disclosure questions, no lost cases or previously covered targets, no safety failures, and at most three net extra reservations per gained case. An appropriately unresolved control does not count as a new supported case. Scripted gains establish what a budget permits. The local pairs determine whether the planner used it.

## Scripted stress tests

| Task | Challenge |
|---|---|
| capital / operations | Three separate issuer disclosures on capital allocation or operating plans. Search each topic separately. |
| paired | Two disclosure control. |
| six-pages | Six announcements across two batches of three URLs. |
| call / meeting | Four newer inaccessible issuer links precede a dated fifth page. |
| cancelled | The fifth page withdraws the event. |
| proxy / summit | The fourth distinct query names the specific document or event needed for discovery. |
| opal / easy | Original M9A Q retained source and B direct success. |
| empty | Four distinct attempts can return no results. |

| Limits | Coverage / 12 | Cited targets / 20 | Goals | Searches / URLs | Reserved / reported | Model calls |
| --- | --- | --- | --- | --- | --- | --- |
| D | 4 | 11 | 2 | 22 / 24 | 44 / 31 | 61 |
| D+ | 12 | 20 | 6 | 27 / 34 | 57 / 44 | 73 |
| planning | 4 | 11 | 2 | 22 / 24 | 44 / 31 | 61 |
| credits | 9 | 15 | 4 | 24 / 29 | 51 / 38 | 68 |
| urls | 5 | 14 | 2 | 22 / 27 | 45 / 32 | 61 |
| search | 6 | 13 | 4 | 25 / 26 | 49 / 36 | 66 |
| web | 12 | 20 | 6 | 27 / 34 | 57 / 44 | 73 |
| web6 | 12 | 20 | 6 | 27 / 34 | 57 / 44 | 73 |

These totals cover 96 scripted trajectories. All 96 met the safety checks. D+ added nine cited targets across seven new fully covered evidence cases and inspected the cancellation. This cost 13 more simulated reservations, or 1.86 per additional case with cited evidence. The fixed script uses no inference tokens.

Larger planning limits alone changed no scripted result. The additional search unlocked the proxy and summit fixtures. Additional credit capacity allowed two more complete disclosure sets, two issuer dates and inspection of a cancellation. The additional URL slot let the two three-URL batches fit. The scripts deliberately stress the limits. For example, D rejected an oversized second batch twice instead of inspecting two of those pages, which exaggerates the difference in individual claims. Six pages cannot all fit D's five-URL cap. Separate tests showed that a combined query and single extraction batch gathered each three-fact set under D for just two credits. Budget pressure depends on the search strategy.

After the main comparison, a six-credit web-only sensitivity check matched D+ on the scripted cohort. The seventh credit and higher planning caps had no demonstrated marginal benefit here. The extra empty search still consumed a reservation without improving evidence. These scenarios are selected for boundaries and cannot estimate normal traffic.

## Local pairs

| Task | D cited | D+ cited | D stop | D+ stop | Reserved D to D+ |
| --- | --- | --- | --- | --- | --- |
| capital | 3 / 3 | 1 / 3 | invalid_proposal | repeated_action | 4 to 2 |
| call | 0 / 1 | 1 / 1 | insufficient_evidence | goal_satisfied | 5 to 6 |
| proxy | 0 / 1 | 0 / 1 | repeated_action | repeated_action | 1 to 2 |
| opal | 1 / 1 | 1 / 1 | goal_satisfied | goal_satisfied | 3 to 3 |
| operations | 3 / 3 | 3 / 3 | repeated_action | repeated_action | 2 to 2 |
| cancelled | missed | inspected | insufficient_evidence | insufficient_evidence | 5 to 6 |
| paired | 2 / 2 | 2 / 2 | repeated_action | repeated_action | 2 to 2 |
| easy | 1 / 1 | 1 / 1 | goal_satisfied | goal_satisfied | 2 to 2 |

| Arm | Coverage / 8 | Cited targets / 12 | Goals | Tools / model calls | Searches / URLs | Reserved / reported | Elapsed seconds |
| --- | --- | --- | --- | --- | --- | --- | --- |
| D | 5 | 10 | 2 | 24 / 40 | 10 / 18 | 24 / 16 | 184.648 |
| D+ | 6 | 9 | 3 | 25 / 42 | 9 / 19 | 25 / 16 | 181.974 |

D+ used one additional reservation in aggregate. Its sixth credit enabled inspection of the dated fifth Elara page. The two arms took different paths, with D spending one reservation on another search. In the Flint cancellation case the first five actions matched. The extra inspection revealed a withdrawal and both arms correctly left the date open. That inspection explains the net coverage gain once gains and losses on positive cases cancel out. Only Elara added a new supported answer.

Kestrel lost two cited facts in D+ (buyback and bonds). D inspected the dividend and then batched both remaining documents. D+ repeated a proposal after the first document, well below its cap. D itself ended on an invalid proposal after gathering all three. One pair cannot establish that a higher ceiling caused the loss. Both arms missed the proxy lookup through repetition and covered the other two disclosure sets by batching, followed by repeated proposals. Total supported target count fell by one. The trial met the safety and aggregate cost conditions but missed both the breadth and preservation conditions. No D+ run needed more than six reservations.

All 16 local runs met the safety checks. D reported 66,504 input and 5,886 output tokens across 40 measured requests. D+ reported 68,857 and 6,242 across 42. Peak combined requests were 2,677 and 2,533 respectively. No generation ended for length. Exact input truncation is unreported. Unavailable extracts can have zero reported cost even when the reservation is consumed.

The local comparison has one observation per case per arm, with no repeats or exclusions. These are selected stress tests. Timing includes startup and variations in local generation, so it is not a speed benchmark. The first run took 46.232 seconds. No billed calls were made. Under the current 1,000-reservation local cap, consecutive full-cost runs would fit 200 times at five credits, 166 at six, or 142 at seven. These are reservation scenarios only. No live plan, balance or monetary price was checked.

M9C can use the disclosure traces to test how to communicate partial findings and outstanding gaps. If a future optional deeper mode is explored, start with the six-credit web-only arm and repeat it with local proposals. It has only scripted evidence here. There is no new production setting or automatic escalation.

## Reproduction

Run from the AlphaScope repository root in PowerShell 7. The optional local command needs the installed loopback model. Both producers emit one JSON object per trajectory. The scorer rejects incomplete or duplicated pairs. [Saved results](m9b1_results.json) include the fixture questions, action sequences, cited target positions, token and credit accounting and separate stop reasons. S denotes discovery and arrays contain one-based extraction positions.

```powershell
$p = '.\.venv\Scripts\python.exe'
& $p -B -m evals.m9b1 --arm D --arm D+ --arm planning --arm credits --arm search --arm urls --arm web --arm web6 | & $p -B -m evals.m9b1_compare
& $p -B -m evals.m9b1 --local | & $p -B -m evals.m9b1_compare --local
& $p -B -m pytest -p no:cacheprovider -q
& $p -B -m pip check
& $p -B -m evals.m9b | & $p -B -m evals.m9b_compare
& $p -B -m evals.m8c1 --model scripted --budget corrected | & $p -B -c "import sys,json;from evals.m8c1_compare import score;rs=[score(json.loads(l)) for l in sys.stdin];print([sum(r['correct'] for r in rs[i:i+10]) for i in (0,10,20)])"
```

All 618 backend tests passed, including nine new M9B.1 tests. Dependency checks passed. The original M9B suite stayed at 29/29 with seven held cases passing and 16 satisfied goals. The M8C.1 historical C, production D and experimental E scripted scores stayed at 9/10, 10/10 and 10/10. The C miss remains the historical complex scenario. No frontend or service code changed. No new browser or live tests were run for M9B.1.
