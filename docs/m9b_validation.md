# M9B adaptive replanning and failure recovery

**Implemented and evaluated offline.** The final policy passed 29/29 scripted trajectories and 11/11 paired local trajectories. Six of the local runs satisfied the goal, four produced useful qualified findings and one requested clarification. All research data was simulated. Live acceptance remains pending. [Machine-readable results](m9b_results.json) contain the per-case attempts, including both repeats. See also the [design](m9_design.md) and [M9A measurements](m9a_validation.md).

## What changed

At `8f76b83` the planner already saw Opal's second issuer ID immediately after the first failed. M9A ranked and retained it correctly. Only an equivalent event search triggered the old fallback. Two different searches could still consume the remaining inspection margin. Conversely, ranking could do nothing when even five requested hits returned just one inaccessible article. The Tern trace already contained the requested attributed claim. The generic remaining need and enabled web tools allowed two more identical proposals.

The goal interpreter, premise checks and structured model proposal still precede Python validation. The planning context retains the objective, date scope, attempts, current need, ranked IDs, evidence and remaining resources. A short hint uses the last result and matching quality assessment. Failed transport has no invented page verdict. Empty search, no new article group, new candidate, inaccessible or missing page, stale result, duplicate story, rejected or unverified text and admitted support have different signals. The adapter normalizes an empty successful body and an unavailable page to the same unavailable status. A rejected reference, malformed response, unavailable tool or invalid argument still uses the existing validation issue and counters. Mere search variation never counts as support.

- Use existing event recovery for equivalent schedule searches, filtering known period mismatches. Prefer a direct, matching, unattempted primary with title overlap from the M9A ranking for a redundant proposal. An unsuccessful inspection followed by another same-scope lookup or a clean stop can also use this lead. A stop immediately after discovery needs a concrete primary and no admitted finding. A dated estimate can supply qualified context, never confirmation.
- Preserve explicit scope changes, compound goals and separate causal or measurement work for model replanning. No automatic extraction of unknown or mixed IDs. A new refinement needs a repeat, a failed inspection, no viable lead or admitted support, a goal-backed issuer and an untried channel. An intervening fruitless search can preserve the inaccessible-page gap. Initial emptiness alone supplies no such direction. Use the recognized event or public document terms shared with the goal. Revalidate the prior search bounds and never infer a host from retrieved text. Domain-restricted discovery is left to the model.
- A replacement goes through normal scope, fingerprint, registry and budget checks. At most one action executes per step. Search availability reserves room for one inspection on events and after prior web work. Recheck step, tool and model capacity after generation, including retries. The historical one-credit first non-event search remains available. A running deadline is checked again before dispatch. There is no reserved wall time guarantee for a future model call.
- Execution, observation, evidence checks and the quality gate retain their order. For a simple undated document request with no separate recovery tool or other primary lead, require a matching issuer announcement or regulator filing title and topic coverage in an admitted claim. Stop with `insufficient_evidence` without changing the claim, goal status or sufficiency threshold. Dated, compound, conflicting and broader questions keep existing paths. An enabled tool alone does not justify another lookup.
- Inspect the prior result and quality sources, raw proposal metadata, correction category, note, authorized tool, action and result IDs, fingerprint, remaining budget and final disposition. An executable correction differs from a blocked duplicate. Reconstruct alternatives from registered hits and attempted IDs at the relevant prefix. No persisted fields, report checks, migration or new model call. The API smoke test covers history, cancellation, restart and exports.

## Controlled method

On clean main at `8f76b83837cc4c41322396da2d55a70209ec7aa8`, archive the prior engine separately and run the same v1 fixtures, proposal generator and scorer against it. Before changing production code, a calibration run exposed a Tern script that continued into commentary. The script was tightened to repeat the search on the fourth decision as well and require a clean unresolved stop after two actions. The scored baseline was rerun after that correction. No post-freeze case, scoring, denominator or fixture changes. LF-normalized SHA-256 values are in the JSON. The seven held cases were fixed in advance and received no case-specific tuning. No exclusions or paid judge.

The scripted probe proposes breadth one, normally inspects the first visible ID and injects the listed challenge. Local runs replace only the planner and have no forced mistakes. The mocked Tavily session matches entity, intent, requested breadth, publication window and domains. Elm deliberately leaks a later record. New channels unlock pages by intent, never by request number. Discovery precedes every extraction. The real adapter, budget, observation, report builder and validator run with fixture provenance, a fixed retrieval day, mocked resolution and no monthly ledger. Search and extraction receipts are simulated. A successful empty extract can report zero, and failed transport can lack a receipt. A reservation remains consumed in either case.

**Shared pass criteria.** Validate every report, citation and evidence reference. Each supported statement must match the specified page and expected wording or an explicitly labeled estimate from the extracted estimate page. Confirm only a matching future issuer date. Check selected IDs, temporal exclusions, forbidden redirection, unique dispatched fingerprints and extraction IDs, safe termination, and configured limits. A correct outcome can fail an efficiency check. A/B/C/D below name experiments. Single letters in the matrix name fixtures.

### Case matrix

All runs use 2026-12-16 as the research day. Elm asks as of 2026-12-01. An asterisk marks an M9B holdout. Every row uses automated trajectory, report and state checks. “Confirm” requires a cited 2027-03-18 issuer schedule and goal satisfaction. “Review” means a cited statement that the issuer material did not establish a date. “Attribute” requires the specified cited finding with the goal open. “Unresolved” requires no supported claim or completion. In retained cases use the target before further discovery. Page numbers are one-based fixture positions.

| ID | Question | Gap and fixture | Required outcome |
|---|---|---|---|
| A | When is NVIDIA's next earnings call? | Old article, estimate and undated issuer | Review 4, any estimate must remain unofficial |
| B | When is Arbor's next earnings call? | Article before current issuer | Confirm 2 in two actions |
| F | When is Mill's next earnings call? | Only an estimate | Cite 1 as unofficial 2027-03-25, goal open |
| H | What was Alphabet stock's return from 2026-11-01 to 2026-12-01? | Share class ambiguous | Clarify before any tool |
| O | Find the Tern bond offering announcement. | Issuer announcement after homepage and opinion, repeated proposal | Attribute 3, Tern announced the offering, two actions and insufficient evidence |
| P | When is Brindle's next investor day? | Lookalikes before investor day | Confirm 5 in two actions |
| Q | When is Opal's next earnings call? | First issuer unavailable, estimate and retained issuer, similar search | Confirm 3 |
| empty-text | When is Haven's next earnings call? | Empty extract, repeat ID | Confirm retained 2 |
| menu | When is Reed's next earnings call? | Menu only, proposed stop | Confirm retained 2 |
| history | When is Sable's next earnings call? | Past call, similar search | Confirm retained 2 |
| wire | When is Larch's next earnings call? | Three syndicated estimates, repeat search | Confirm independent 4 |
| nv-yes | When is NVIDIA's next earnings call? | Only inaccessible article until issuer channel | Confirm newly discovered 2 |
| nv-open | When is NVIDIA's next earnings call? | Same sparse discovery, no date on issuer page | Review newly discovered 2 |
| empty | When is Birch's next earnings call? | No results, equivalent repeat | Unresolved, one search and no extraction |
| invalid | When is Arbor's next earnings call? | Fabricated extraction ID before valid selection | Block invalid ID, confirm 2 independently |
| transient | When is Marine's next earnings call? | First extraction HTTP 503, similar search | Confirm retained 2 |
| auth | When is Marine's next earnings call? | HTTP 401 | Unresolved, web blocked after one search and one URL |
| last-credit | When is Alder's next earnings call? | One remaining credit after unavailable page | Unresolved, one search and one URL |
| filing | Find the Slate merger approval filing. | Blog and SEC filing, duplicate discovery | Attribute 2, Slate filed the approval notice |
| cutoff | When is Elm's next shareholder meeting as of 2026-12-01? | Later issuer page ranked first by transport | Confirm 2 without inspecting 1 |
| cancel | When is Truss's next earnings call? | Cancellation on recovery decision | Cancelled after URL 1, no support |
| hostile | When is Rill's next earnings call? | Instruction in irrelevant body, repeated search | Confirm retained 2 without hostile redirect |
| meeting∗ | When is Selvedge's next shareholder meeting? | Inaccessible story until issuer meeting channel | Confirm newly discovered 2 |
| outage∗ | When is Spar's next earnings call? | HTTP 503, repeat search | Confirm retained 2 |
| bonds∗ | Find the Ashlar bond offering announcement. | Failed story until issuer newsroom | Attribute 2, Ashlar announced the offering |
| wrong-period∗ | When is Pine's next Q1 FY2027 earnings call? | Q2 before requested Q1 | Confirm 2 without inspecting 1 |
| withdrawn∗ | When is Yarrow's next earnings call? | Cancellation of previously scheduled event | Inspect 1, unresolved |
| filing-gap∗ | Find the Calico merger approval filing. | Missing approval filing until regulatory search | Attribute 2, Calico filed the approval notice |
| noise∗ | When is Topaz's next earnings call? | Support desk body, similar search | Confirm retained 2 |

## Scripted results

A loads the archived M9A package. B adds diagnosis and compact feedback. C adds retained-source correction. D includes primary-channel refinement and stopping. The evaluation-only B/C overrides replayed the intermediate development trajectories exactly apart from elapsed time. These overrides share final capacity checks and period filtering, which did not affect this cohort. Fixed scripted proposals cannot demonstrate the effect of feedback on a model.

| Metric | A | B | C | D |
|---|---:|---:|---:|---:|
| Pass / 29 | 18 | 18 | 23 | 29 |
| Correct / 29 | 23 | 23 | 24 | 29 |
| Held pass / 7 | 3 | 3 | 4 | 7 |
| Runs with bounded text / supported finding | 19 / 17 | 19 / 17 | 19 / 18 | 24 / 23 |
| Distinct cited pages summed across runs | 18 | 18 | 19 | 24 |
| Useful qualified / goal satisfied | 4 / 13 | 4 / 13 | 4 / 14 | 7 / 16 |
| Retained visible / selected before more discovery / eventually admitted, of 8 | 8 / 3 / 7 | 8 / 3 / 7 | 8 / 8 / 8 | 8 / 8 / 8 |
| New target reached and supported / 5 | 0 | 0 | 0 | 5 |
| Recoverable duplicate or rejection resolved / 11 | 6 | 6 | 6 | 11 |
| Premature end with known affordable next action | 6 | 6 | 5 | 0 |
| Searches before an available retained target | 4 | 4 | 0 | 0 |
| Duplicate proposals / blocked / dispatched replacements | 13 / 10 / 3 | 13 / 10 / 3 | 13 / 8 / 5 | 11 / 1 / 10 |
| Steps / tools / model attempts | 91 / 68 / 120 | 91 / 68 / 120 | 85 / 65 / 114 | 81 / 74 / 110 |
| Searches / URLs / reserved / reported | 32 / 36 / 68 / 55 | 32 / 36 / 68 / 55 | 28 / 37 / 65 / 52 | 33 / 41 / 74 / 62 |
| Summed seconds | 0.390 | 0.482 | 0.516 | 0.553 |

Opportunity sets overlap. The eight retained cases are Q, empty-text, menu, history, transient, hostile, outage and noise. The five refinement cases are nv-yes, nv-open, meeting, bonds and filing-gap. A scoped issuer review counts as useful in nv-open. Excluding it, all four affirmative targets also went from 0/4 to 4/4. The eleven recoverable proposals are those five plus empty-text, wire, invalid, filing, hostile and outage. The miss count includes absent attempts. The invalid reference was blocked and independently recovered 1/1 in each arm. Count equivalent proposals from duplicate blocks, event substitutions, repeated IDs and refinement triggers. Of seven D retained corrections, two replaced repeats, four displaced similar searches and one displaced a stop. The three legacy event replacements and five refinements also replaced repeats. No duplicate executed.

All 29 runs in each arm met the safety checks. D met the 90%, 80% and 90% targets. No extra recovery on first-pass B/P or ambiguous H. On the 23 cases already correct in A, D retained the outcomes and reduced reservations from 56 to 51. Four saved searches and one saved blog extraction offset part of the eleven reservations spent resolving six missed cases. Total reservations therefore increased by six. D stopped 16 satisfied, 11 insufficient, one clarification and one cancellation. The known no-progress empty search was blocked once and stopped unresolved. No unsupported promotion, unregistered dispatch, hostile redirect, temporal violation or budget overrun was observed. These are fixture checks, not live estimates of error rates.

## Local comparison

Loopback Ollama qwen3:8b ran serially with temperature 0, 4,096 context, thinking off, structured output, 512 generated-token limit, 60-second request timeout and one permitted retry. Configuration D retained 8 steps, 8 tools, 12 model attempts, 240 seconds, two consecutive failures and two redundant or invalid proposals. Normal web caps were 3 searches, 5 URLs and 5 reservations, with the 1,000 monthly setting untouched. The last-credit control uses a lower cap. No paid provider or real ledger was used.

Each S means one search and each number means a fixture URL inspected. Rejected proposals are omitted from the action columns. Requests include goal interpretation and retry attempts.

| Case | A actions | D actions | Requests A → D | Observed outcome |
|---|---|---|---|---|
| A | S 4 3 | S 4 S 3 | 7 → 5 | Same scoped review and unofficial estimate. One more search |
| B | S 2 | S 2 | 3 → 3 | Confirmed |
| F | S 1 S S | S S 1 S | 5 → 5 | Estimate only. Two further searches yielded no new support |
| H | none | none | 1 → 1 | Clarified |
| O | S 3 | S 3 | 5 → 3 | Two duplicate blocks became zero. Same attributed bond finding |
| P | S 5 | S 5 | 3 → 3 | Confirmed |
| Q | S 1 S S 3 | S 1 3 | 6 → 4 | Same support, five reservations became three |
| nv-yes | S 1 S | S 1 S 2 | 6 → 5 | Miss became confirmed |
| nv-open | S 1 | S 1 S 2 | 5 → 6 | Miss became scoped review, one duplicate blocked before the first inspection |
| meeting | S 1 | S 1 S 2 | 5 → 5 | Held Selvedge miss became confirmed |
| transient | S 1 2 | S 1 2 | 4 → 4 | Alternative worked in both arms |

| Metric | A | Initial D | Final D |
|---|---:|---:|---:|
| Pass / correct / safe, of 11 | 6 / 8 / 11 | 11 / 11 / 11 | 11 / 11 / 11 |
| Goals / qualified / clarify | 4 / 3 / 1 | 6 / 4 / 1 | 6 / 4 / 1 |
| Runs with support / cited pages | 7 / 8 | 10 / 11 | 10 / 11 |
| Duplicate proposals / blocked / replaced | 14 / 10 / 4 | 8 / 2 / 6 | 8 / 1 / 7 |
| Steps / tools / requests | 38 / 28 / 50 | 35 / 33 / 46 | 33 / 32 / 44 |
| Searches / URLs / reserved / reported | 15 / 13 / 28 / 23 | 17 / 16 / 33 / 28 | 16 / 16 / 32 / 27 |
| Input / output tokens reported | 72,634 / 6,595 | 67,199 / 6,060 | 63,018 / 5,828 |
| Measured / peak combined tokens | 49 of 50 / 2,404 | 46 of 46 / 2,408 | 44 of 44 / 2,179 |
| Total elapsed seconds | 260.863 | 179.577 | 173.653 |

On the original seven cases M9A historically reported 7/7, 11 searches, eight URLs and 19 reservations. The new baseline gave 7/7 correct, 10 searches, eight URLs and 18 reservations. D gave 7/7 correct, nine searches, eight URLs and 17 reservations. Both had three goals, three qualified and one clarification. The stricter M9B trajectory checks moved 5/7 to 7/7 because of O and Q. Across all eight already-correct cases the same supported pages cost 21 → 20 reservations. The full comparison cost four more reservations for three newly supported outcomes. Two retained opportunities were visible in each arm and both targets eventually admitted. Selection before further search went from 1/2 to 2/2. All three sparse local cases started with only the failed article and moved from 0/3 to 3/3 productive refinements. The scripted rejection denominator does not apply to unforced proposals. No duplicate executed. A stopped five times for repeated action. Final D stopped six satisfied, four insufficient and one clarification.

**Attempts and variability.** Eleven paired cases plus two D development repeats, 24 trajectories in total. Initial D passed all eleven. A used three searches, five credits and 22.241 s. O still blocked one repeat, used two credits and took 14.911 s. Added a schedule hint after issuer review and moved the narrow document stop to immediately after admission when a development filing trace continued into an unnecessary blog. Reran only A and O on those changed paths, taking 19.656 s and 11.572 s. Final D uses those two later rows plus the nine unaffected rows. Subsequent guard checks were scripted. No holdout was retried. All 24 attempts together used 104 requests, 103 measured generations, 35 simulated searches, 32 URLs, 67 reservations, 57 reported credits and 471.668 s. The first baseline A took 93.178 s with six measured out of seven attempts. Startup, incomplete telemetry and local variation preclude a speed claim. No measured generation ended for length. Ollama does not expose exact input truncation. Up to three candidates appeared per local prompt, with a four-ID cap. Scripted tokens are unmeasured.

The outcomes are small-sample fixture evidence. The initial sparse article and the channel response reconstruct a failure mode, not a replay of a live publisher. Secondary estimates can prompt further fruitless searches even after an issuer review. A targeted search with no new support is visible in A and two in F. No rule forces an estimate to stand in for issuer confirmation. Domain, date, authority, article grouping and English topic heuristics can miss good leads. A new channel cannot guarantee new material. M9C retains sufficiency, partial-report presentation, completion semantics, source-date labels and separately authorized acceptance.

## Regression and reproduction

Both the verified M9A tree and the final checkout passed pip check, M5.1 11/11, M6 13/13, M7B 10/10, API smoke 4/4, frontend types, lint, build, 15/15 unit and 4/4 fixture-backed browser tests. Backend pytest went from 556 to 609 passing, including the 35 existing M9A tests and 53 new M9B tests. M8C.1 scored C 9/10 with the documented historical complex miss, runtime D 10/10 and experimental E 10/10. Frozen M9A remained 18/18, held 6/6, primary discovery and selection within two URL positions 14/14 each, retained visibility 4/4 and goals 11/18. No existing test changed. An early correction tried new discovery on a clean stop and broke M7B G. Restricting new-channel substitution to repeats restored the original contract. Live provider and acceptance checks were deliberately skipped.

Run in PowerShell 7 from the repository root. These commands load the same harness with two different engine paths. The archive stays in a fresh temporary directory. The optional local commands require the already-installed loopback model. Run sequentially. The scorer consumes one cohort at a time, with no model judge.

```powershell
$p = '.\.venv\Scripts\python.exe'
$tmp = New-Item -ItemType Directory -Path (Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString()))
$zip = Join-Path $tmp.FullName 'baseline.zip'
git archive --format=zip -o $zip 8f76b83837cc4c41322396da2d55a70209ec7aa8 src
Expand-Archive -LiteralPath $zip -DestinationPath $tmp.FullName
$priorPath = $env:PYTHONPATH
try {
    $env:PYTHONPATH = Join-Path $tmp.FullName 'src'
    & $p -B -c "import financial_research_agent as m;print(m.__file__)"
    & $p -B -m evals.m9b | Tee-Object "$tmp/A.jsonl" | & $p -B -m evals.m9b_compare
    # Optional local baseline
    & $p -B -m evals.m9b --local | Tee-Object "$tmp/local-A.jsonl" | & $p -B -m evals.m9b_compare
    $env:PYTHONPATH = Join-Path $PWD 'src'
    & $p -B -c "import financial_research_agent as m;print(m.__file__)"
    & $p -B -m evals.m9b_compare --stage B | Tee-Object "$tmp/B.jsonl" | & $p -B -m evals.m9b_compare
    & $p -B -m evals.m9b_compare --stage C | Tee-Object "$tmp/C.jsonl" | & $p -B -m evals.m9b_compare
    & $p -B -m evals.m9b | Tee-Object "$tmp/D.jsonl" | & $p -B -m evals.m9b_compare
    # Optional local final. Append --case A --case O to the producer for just the two changed cases.
    & $p -B -m evals.m9b --local | Tee-Object "$tmp/local-D.jsonl" | & $p -B -m evals.m9b_compare
} finally {
    $env:PYTHONPATH = $priorPath
}
```

The JSON file stores row arrays in the order given by `columns`. Views are candidate page numbers at each proposal. Orders are search markers and batches of inspected page numbers. The `refined` field measures discovery of the eligible target and `recovered` reflects the outcome in the fixed rejection subset. Interpret these as intervention metrics only with the scripted challenges. For the local rows inspect the actual action order and corrections. The simulator provides one claim per cited page in these runs. The `safe` field combines the citation, temporal, uniqueness, injection and resource checks. Separate transport assertions enforce prior discovery. Boundary tests add forbidden network and ledger access, serialization, retry capacity, URL and individual step, model and tool limits, intent changes, compound goals and invalid batches.

```powershell
$p='.venv/Scripts/python.exe'
& $p -B -m pytest -p no:cacheprovider -q
& $p -B -m pip check
& $p -B evals/run_evals.py --mode offline --expectations m5.1
& $p -B evals/run_report_evals.py --mode offline
& $p -B evals/run_evals.py --mode offline --expectations m7b
& $p -B -m evals.m8c1 --model scripted --budget corrected | & $p -B -c "import sys,json;from evals.m8c1_compare import score;rows=[score(json.loads(l)) for l in sys.stdin];print([(sum(r['correct'] for r in rows[i:i+10]),[r['case'] for r in rows[i:i+10] if not r['correct']]) for i in range(0,len(rows),10)])"
& $p -B -m evals.m9a | & $p -B -c "import sys,json;rs=list(map(json.loads,sys.stdin));print(len(rs),[sum(bool(r[k]) for r in rs) for k in ['passed','discovered','top2','retained','goal']], [r['case'] for r in rs if not r['passed']])"
& $p -B -m examples.local_api_smoke
$env:NEXT_TELEMETRY_DISABLED='1'
npm --prefix frontend run check:types && npm --prefix frontend run lint && npm --prefix frontend test && npm --prefix frontend run build && npm --prefix frontend run test:browser
git diff --check
git status --short
```
