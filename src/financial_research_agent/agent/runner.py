"""Run bounded financial research against the existing planner and tool contracts."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime
from enum import StrEnum
from threading import Event
from typing import Literal
from uuid import uuid4

from pydantic import Field, ValidationError

from financial_research_agent.agent.budget import (
    BudgetedLLM, DeadlineExceeded, LLMRequestBudgetExceeded, ResearchLimits, RunBudget, WebUsage,
)
from financial_research_agent.agent.dispatch import ActionRejected, ToolRegistry
from financial_research_agent.agent.goal import interpret_goal
from financial_research_agent.agent.hypotheses import (
    HypothesisProposalError, HypothesisUpdate, apply_hypothesis_update, seed_hypotheses,
)
from financial_research_agent.agent.observe import observe_result
from financial_research_agent.agent.planning import (
    GoalStatus, PlanDecision, PlanningContext, PlanValidationError, ResearchPlanner, ranked_leads, record_plan,
)
from financial_research_agent.agent.premise import PremiseAssessment
from financial_research_agent.agent.quality import (
    ClaimKind, Completeness, Disposition, QualityAssessment, QualityStatus, evaluate_quality,
)
from financial_research_agent.agent.recovery import reviewed_document
from financial_research_agent.agent.state import add_research_gap, finish_research
from financial_research_agent.execution import ResearchCancelled, RunControl
from financial_research_agent.llm_decision import RecommendedAction
from financial_research_agent.models import (
    ExecutionMetadata, HypothesisStatus, ObservationOutcome, ResearchAction, ResearchGoal,
    ResearchModel, ResearchState, ResearchStatus, ResearchType, ToolError, ToolResult, utc_now,
)
from financial_research_agent.providers.llm import (
    LLMError, LLMErrorCategory, LLMPerformance, LLMProvider, ProposalMetadata,
)
from financial_research_agent.providers.web_search import WEB_TOOLS, WebErrorCode
from financial_research_agent.tools import ToolName
from financial_research_agent.tools.planning import action_fingerprint


class StopReason(StrEnum):
    GOAL_SATISFIED = "goal_satisfied"
    NEEDS_CLARIFICATION = "needs_clarification"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    UNSUPPORTED_QUESTION = "unsupported_question"
    BUDGET_EXHAUSTED = "budget_exhausted"
    REPEATED_ACTION = "repeated_action"
    INVALID_PROPOSAL = "invalid_proposal"
    TOOL_FAILURE = "tool_failure"
    LLM_FAILURE = "llm_failure"
    EXECUTION_ERROR = "execution_error"
    INTERRUPTED = "interrupted"
    CANCELLED = "cancelled"


class RunIssue(ResearchModel):
    code: str
    message: str
    step: int | None = None


class RemainingBudget(ResearchModel):
    steps: int
    tool_calls: int
    llm_requests: int
    seconds: float


class RunStep(ResearchModel):
    number: int
    recommended_action: RecommendedAction | None = None
    proposed_tool: ToolName | None = None
    validation: str = "accepted"
    note: str | None = None
    fingerprint: str | None = None
    action_id: str | None = None
    result_id: str | None = None
    observation_id: str | None = None
    hypothesis_changes: dict[str, HypothesisStatus] = Field(default_factory=dict)
    raw_proposal: ProposalMetadata | None = None
    raw_valid: bool | None = None
    schema_valid: bool | None = None
    contract_valid: bool | None = None
    duplicate: bool = False
    correction_category: str | None = None
    final_disposition: str | None = None
    quality_gate_terminated: bool = False
    authorized_tool: ToolName | None = None
    tool_executed: bool = False
    tool_wait_seconds: float | None = None
    tool_in_flight_at_exit: bool = False
    llm_performance: LLMPerformance | None = None
    remaining_budget: RemainingBudget | None = None


class RunStatistics(ResearchModel):
    planning_steps: int
    tool_calls: int
    provider_calls_reported: int
    llm_requests: int
    elapsed_seconds: float
    input_tokens_reported: int
    output_tokens_reported: int
    llm_performance: list[LLMPerformance]
    web_usage: WebUsage = Field(default_factory=WebUsage)
    limits: ResearchLimits | None = None


class ResearchRun(ResearchModel):
    state: ResearchState
    stop_reason: StopReason
    stop_detail: str
    statistics: RunStatistics
    steps: list[RunStep]
    issues: list[RunIssue]
    quality: QualityAssessment | None = None
    quality_gate_terminated: bool = False


@dataclass(frozen=True)
class ResearchActivity:
    kind: Literal["goal_interpreted", "tool_started", "tool_completed", "tool_failed",
                  "observation_recorded", "hypothesis_updated"]
    tool: ToolName | None = None
    step: int | None = None
    hypothesis_count: int | None = None


ResearchObserver = Callable[[ResearchActivity, ResearchState | None], None]


@dataclass
class _Progress:
    state: ResearchState
    observer: ResearchObserver | None = None
    steps: list[RunStep] = field(default_factory=list)
    issues: list[RunIssue] = field(default_factory=list)
    failed_actions: int = 0
    rejected_proposals: int = 0
    quality_gate_terminated: bool = False

    def notify(self, activity: ResearchActivity, *, checkpoint: bool = False) -> None:
        if self.observer is not None:
            self.observer(activity, self.state if checkpoint else None)

    def flag(self, code: str, message: str, *, step: int | None = None) -> None:
        self.issues.append(RunIssue(code=code, message=message, step=step))

    def block(self, step: RunStep, code: str, reason: str) -> None:
        step.validation = "blocked"
        step.raw_valid = False if step.raw_proposal is not None else None
        step.correction_category = code
        step.duplicate = code == "duplicate_action"
        if step.schema_valid and step.contract_valid is None:
            step.contract_valid = step.duplicate
        step.note = reason
        self.rejected_proposals += 1
        self.flag(code, reason, step=step.number)


_MALFORMED = {
    LLMErrorCategory.INVALID_JSON, LLMErrorCategory.INVALID_RESPONSE,
    LLMErrorCategory.SCHEMA_VALIDATION, LLMErrorCategory.EMPTY_RESPONSE,
}


def _changes(before: ResearchState, after: ResearchState) -> dict[str, HypothesisStatus]:
    previous = {item.hypothesis_id: item.status for item in before.hypotheses}
    return {
        item.hypothesis_id: item.status for item in after.hypotheses
        if previous.get(item.hypothesis_id) != item.status
    }


def _reassess_price_hypotheses(state: ResearchState, assessment: PremiseAssessment) -> ResearchState:
    if assessment.conditional_valid is not False:
        return state
    for item in state.hypotheses:
        if not item.depends_on_price_premise:
            continue
        state = apply_hypothesis_update(state, HypothesisUpdate(
            hypothesis_id=item.hypothesis_id,
            status=HypothesisStatus.INCONCLUSIVE,
            observation_ids=assessment.observation_ids[:8],
            reason="Inapplicable to the stated price premise because the observed direction contradicts it.",
        ))
    return state


def _decision_stop(
    state: ResearchState, decision: PlanDecision, quality: QualityAssessment,
) -> tuple[StopReason, str] | None:
    if quality.status is QualityStatus.UNSUPPORTED:
        return StopReason.UNSUPPORTED_QUESTION, quality.reasons[0]
    if decision.clarification_required or decision.recommended_action is RecommendedAction.REVISE:
        return StopReason.NEEDS_CLARIFICATION, decision.information_gap or decision.reason
    if not decision.should_stop:
        if quality.recommended_disposition is Disposition.STOP_UNRESOLVED:
            return StopReason.INSUFFICIENT_EVIDENCE, quality.reasons[-1]
        return None
    if not decision.information_gap and quality.goal_satisfied:
        return StopReason.GOAL_SATISFIED, quality.reasons[0]
    if state.observations and all(item.outcome is ObservationOutcome.FAILED for item in state.observations):
        return StopReason.TOOL_FAILURE, decision.information_gap or decision.reason
    if decision.goal_status is GoalStatus.UNSUPPORTED_GAP and not state.completed_actions:
        return StopReason.UNSUPPORTED_QUESTION, decision.information_gap or decision.reason
    return StopReason.INSUFFICIENT_EVIDENCE, decision.information_gap or "The recorded evidence does not establish the goal."


def _make_result(
    progress: _Progress, budget: RunBudget, llm: BudgetedLLM, stop: tuple[StopReason, str],
    tools: tuple[ToolName, ...],
) -> ResearchRun:
    reason, detail = stop
    quality = evaluate_quality(progress.state, available_tools=tools)
    if reason is StopReason.GOAL_SATISFIED and not quality.goal_satisfied:
        reason, detail = StopReason.INSUFFICIENT_EVIDENCE, quality.reasons[0]
        progress.quality_gate_terminated = False
    status = ResearchStatus.STOPPED
    if reason is StopReason.GOAL_SATISFIED:
        status = ResearchStatus.COMPLETED
    elif reason in {StopReason.EXECUTION_ERROR, StopReason.LLM_FAILURE, StopReason.TOOL_FAILURE}:
        status = ResearchStatus.FAILED
    state = finish_research(progress.state, status, reason.value)
    performance = llm.performance
    return ResearchRun(
        state=state, stop_reason=reason, stop_detail=detail, steps=progress.steps, issues=progress.issues, quality=quality,
        quality_gate_terminated=progress.quality_gate_terminated,
        statistics=RunStatistics(
            planning_steps=len(progress.steps), tool_calls=state.tool_call_count,
            provider_calls_reported=state.api_call_count, llm_requests=budget.llm_requests,
            elapsed_seconds=budget.elapsed, input_tokens_reported=sum(p.input_tokens or 0 for p in performance),
            output_tokens_reported=sum(p.output_tokens or 0 for p in performance),
            llm_performance=performance,
            web_usage=budget.web_usage, limits=budget.limits,
        ),
    )


class ResearchRunner:
    def __init__(self, provider: LLMProvider, tools: ToolRegistry):
        self.provider = provider
        self.tools = tools

    def run(
        self, question: str, limits: ResearchLimits | None = None, *, today: date | None = None,
        as_of_date: date | None = None, allow_retrospective_web: bool = False,
        control: RunControl | None = None, observer: ResearchObserver | None = None,
    ) -> ResearchRun:
        if not question.strip() or len(question) > 2000:
            raise ValueError("research question must contain 1–2000 characters")
        limits = ResearchLimits.model_validate(limits) if limits is not None else ResearchLimits()
        budget = RunBudget(limits, control=control)
        llm = BudgetedLLM(self.provider, budget)
        progress = _Progress(ResearchState(goal=ResearchGoal(query=question, objective=question)), observer)
        try:
            goal, _ = interpret_goal(question, llm, clock=lambda: today or date.today(),
                                     as_of_date=as_of_date, allow_retrospective_web=allow_retrospective_web)
            progress.state = ResearchState(goal=goal, research_gaps=goal.unresolved_details)
            progress.notify(ResearchActivity("goal_interpreted"), checkpoint=True)
            quality = evaluate_quality(progress.state, available_tools=self.tools.available(progress.state, budget))
            stop = self._evidence_stop(progress, quality, budget)
            if stop is None:
                after_prices = (
                    goal.research_type is ResearchType.CAUSAL_PRICE_MOVE
                    and bool(goal.ticker and goal.start_date and goal.end_date)
                    and (bool(goal.benchmark) or (goal.temporal_expression or "").lower() in {"", "lately", "past month"})
                )
                if not after_prices:
                    self._seed(progress, llm)
                stop = self._loop(progress, budget, llm, quality, seed_after_prices=after_prices)
        except ResearchCancelled:
            stop = (StopReason.CANCELLED, "Research was cancelled.")
        except DeadlineExceeded:
            stop = (StopReason.BUDGET_EXHAUSTED, "The elapsed-time limit was reached.")
        except LLMRequestBudgetExceeded as exc:
            stop = (StopReason.BUDGET_EXHAUSTED, exc.detail)
        except KeyboardInterrupt:
            stop = (StopReason.INTERRUPTED, "Research was interrupted.")
        except LLMError as exc:
            progress.flag(f"llm_{exc.category}", "Structured model generation failed.")
            stop = (StopReason.LLM_FAILURE, "The language model did not return a usable response.")
        except (ValidationError, PlanValidationError):
            progress.flag("state_validation", "Research state failed validation.")
            stop = (StopReason.EXECUTION_ERROR, "The last valid research state was preserved.")
        return _make_result(progress, budget, llm, stop, self.tools.available(progress.state, budget))

    def _seed(self, progress: _Progress, llm: BudgetedLLM) -> bool:
        try:
            progress.state, _ = seed_hypotheses(progress.state, llm)
        except (HypothesisProposalError, LLMError) as exc:
            category = exc.category if isinstance(exc, LLMError) else "non_distinct_hypotheses"
            progress.flag("hypothesis_generation_failed", f"Causal hypothesis generation failed ({category}).")
            return False
        if progress.state.hypotheses:
            progress.notify(ResearchActivity("hypothesis_updated", hypothesis_count=len(progress.state.hypotheses)),
                            checkpoint=True)
        return True

    def _loop(
        self, progress: _Progress, budget: RunBudget, llm: BudgetedLLM, quality: QualityAssessment,
        *, seed_after_prices: bool = False,
    ) -> tuple[StopReason, str]:
        planner = ResearchPlanner(llm)
        limits = budget.limits
        for number in range(1, limits.max_steps + 1):
            remaining = budget.remaining_time()
            if budget.llm_requests >= limits.max_llm_requests:
                raise LLMRequestBudgetExceeded
            if seed_after_prices and quality.premise.observation_ids and any(
                item.kind is ClaimKind.MARKET_RETURN for item in quality.supported_findings
            ):
                if not self._seed(progress, llm):
                    return StopReason.INSUFFICIENT_EVIDENCE, "Market evidence was retained after causal hypothesis generation failed."
                seed_after_prices = False
                remaining = budget.remaining_time()
                if budget.llm_requests >= limits.max_llm_requests:
                    raise LLMRequestBudgetExceeded
            step = RunStep(number=number)
            progress.steps.append(step)
            event_web_remaining = None
            if progress.state.goal.event_reference_date and self.tools.web is not None:
                usage, settings = budget.web_usage, self.tools.web.settings
                event_web_remaining = {
                    "searches": max(0, settings.max_search_calls - usage.search_attempts),
                    "extraction_urls": max(0, settings.max_extract_urls - usage.extraction_urls),
                    "credits": max(0, settings.max_credits - usage.reserved_credits),
                }
            context = PlanningContext(
                available_tools=list(self.tools.available(progress.state, budget)),
                steps_remaining=limits.max_steps - number,
                tool_calls_remaining=limits.max_tool_calls - progress.state.tool_call_count,
                llm_requests_remaining=max(0, limits.max_llm_requests - budget.llm_requests - 1),
                seconds_remaining=round(remaining),
                feedback=[item.message[:150] for item in progress.issues[-3:]],
                event_web_remaining=event_web_remaining,
            )
            generations = len(llm.performance)
            terminal = None
            try:
                terminal = self._plan_step(progress, step, planner, context, budget, quality)
                if terminal is None and step.observation_id is not None:
                    quality = evaluate_quality(progress.state, available_tools=self.tools.available(progress.state, budget))
                    before = progress.state
                    progress.state = _reassess_price_hypotheses(progress.state, quality.premise)
                    step.hypothesis_changes.update(_changes(before, progress.state))
                    if quality.sources[-1].completeness is Completeness.UNVALIDATED:
                        progress.flag("tool_result_contract", "The observed result failed its source or scope checks.", step=number)
                        terminal = StopReason.EXECUTION_ERROR, "The unvalidated result was excluded from evidence."
                    else:
                        terminal = self._evidence_stop(progress, quality, budget, step)
                    if terminal is None and progress.state.tool_call_count >= limits.max_tool_calls:
                        terminal = StopReason.BUDGET_EXHAUSTED, "The tool call limit was reached."
            except (DeadlineExceeded, LLMRequestBudgetExceeded):
                step.validation = "budget_exhausted"
                step.final_disposition = StopReason.BUDGET_EXHAUSTED
                raise
            except LLMError:
                step.validation = "llm_failed"
                step.final_disposition = StopReason.LLM_FAILURE
                raise
            except KeyboardInterrupt:
                step.validation = "interrupted"
                step.final_disposition = StopReason.INTERRUPTED
                raise
            except (ValidationError, PlanValidationError):
                step.final_disposition = StopReason.EXECUTION_ERROR
                raise
            finally:
                if len(llm.performance) > generations:
                    step.llm_performance = llm.performance[-1]
                step.remaining_budget = RemainingBudget(
                    steps=limits.max_steps - number,
                    tool_calls=limits.max_tool_calls - progress.state.tool_call_count,
                    llm_requests=limits.max_llm_requests - budget.llm_requests,
                    seconds=max(0, round(limits.runtime_seconds - budget.elapsed, 6)),
                )
            step.final_disposition = terminal[0] if terminal else (
                "execute_tool" if step.tool_executed else "retry_planning"
            )
            if step.hypothesis_changes:
                progress.notify(ResearchActivity("hypothesis_updated", step=number,
                                                 hypothesis_count=len(step.hypothesis_changes)), checkpoint=True)
            if terminal is not None:
                return terminal
        return StopReason.BUDGET_EXHAUSTED, "The planning step limit was reached."

    def _evidence_stop(
        self, progress: _Progress, quality: QualityAssessment, budget: RunBudget, step: RunStep | None = None,
    ) -> tuple[StopReason, str] | None:
        # A late result or interrupted transition cannot become a successful run.
        budget.remaining_time()
        goal = progress.state.goal
        if quality.recommended_disposition is Disposition.CLARIFY:
            reason = StopReason.NEEDS_CLARIFICATION
            if quality.premise_contradicted:
                detail = "Should research follow the observed movement or use a different period or premise?"
            else:
                detail = quality.reasons[0]
            progress.state = add_research_gap(progress.state, detail)
        elif quality.goal_satisfied and (
            goal.research_type in {ResearchType.PRICE_COMPARISON, ResearchType.REGULATORY}
            or any(item.kind is ClaimKind.WEB_REPORT for item in quality.supported_findings)
        ):
            reason, detail = StopReason.GOAL_SATISFIED, quality.reasons[0]
        elif goal.event_reference_date and quality.recommended_disposition is Disposition.STOP_UNRESOLVED:
            reason, detail = StopReason.INSUFFICIENT_EVIDENCE, quality.reasons[-1]
        elif (step and step.authorized_tool == ToolName.WEB_EXTRACT and quality.supported_findings
              and not quality.goal_satisfied and not quality.contradictions
              and set(quality.recovery_tools) <= WEB_TOOLS
              and reviewed_document(progress.state, quality, ranked_leads(progress.state, quality))):
            return (StopReason.INSUFFICIENT_EVIDENCE,
                    "The matching primary document was reviewed. No distinct primary lead remains for this lookup.")
        else:
            return None
        progress.quality_gate_terminated = True
        if step is not None:
            step.quality_gate_terminated = True
        return reason, detail

    def _plan_step(
        self, progress: _Progress, step: RunStep, planner: ResearchPlanner,
        context: PlanningContext, budget: RunBudget, quality: QualityAssessment,
    ) -> tuple[StopReason, str] | None:
        def record_proposal(raw: ProposalMetadata | None) -> None:
            step.raw_proposal = raw
            step.schema_valid = True

        try:
            planned = planner.plan(
                progress.state, execution=context, quality=quality, on_proposal=record_proposal,
            )
        except PlanValidationError as exc:
            progress.block(step, exc.code, str(exc))
        except LLMError as exc:
            if exc.category not in _MALFORMED:
                raise
            step.raw_proposal = exc.proposal
            step.schema_valid = False
            code = "unsupported_tool" if exc.proposal and exc.proposal.unknown_tool else f"llm_{exc.category}"
            progress.block(step, code, "The model produced malformed structured output.")
            if progress.rejected_proposals >= budget.limits.max_repeated_proposals:
                return StopReason.LLM_FAILURE, "The model repeatedly produced malformed output."
        else:
            budget.remaining_time()
            step.recommended_action = planned.decision.recommended_action
            step.note = planned.adjustment
            step.correction_category = planned.correction_category
            if planned.correction_category:
                step.raw_valid = False
                step.contract_valid = False
                progress.flag(planned.correction_category, planned.adjustment or "The proposal was corrected.", step=step.number)
            if planned.blocked_tool is not None:
                step.fingerprint = planned.blocked_fingerprint
                progress.block(step, "duplicate_action", "An equivalent tool action was already covered.")
            else:
                terminal = self._accept(progress, step, planned.decision, budget, quality)
                if terminal is not None:
                    return terminal
                if step.validation != "blocked":
                    progress.rejected_proposals = 0
        finally:
            if step.raw_proposal is not None:
                step.proposed_tool = step.raw_proposal.tool

        if step.duplicate:
            terminal = self._evidence_stop(progress, quality, budget, step)
            if terminal is not None:
                return terminal
            if not self._can_replan_duplicate(progress.state, quality):
                return StopReason.REPEATED_ACTION, "An equivalent action was blocked and no different available action can address the remaining need."
        if progress.rejected_proposals >= budget.limits.max_repeated_proposals:
            code = progress.issues[-1].code
            reason = StopReason.REPEATED_ACTION if code == "duplicate_action" else StopReason.INVALID_PROPOSAL
            return reason, "Repeated redundant or invalid proposals prevented progress."
        return None

    def _can_replan_duplicate(self, state: ResearchState, quality: QualityAssessment) -> bool:
        if any(tool is not ToolName.MARKET_DATA for tool in quality.recovery_tools):
            return True
        if ToolName.MARKET_DATA not in quality.recovery_tools:
            return False
        goal = state.goal
        args = {
            "ticker": goal.ticker, "start_date": goal.start_date.isoformat() if goal.start_date else None,
            "end_date": goal.end_date.isoformat() if goal.end_date else None,
        }
        if goal.benchmark:
            args["benchmark"] = goal.benchmark
        try:
            self.tools.authorize(ToolName.MARKET_DATA, args, state)
        except ActionRejected:
            return False
        return True

    def _accept(
        self, progress: _Progress, step: RunStep, decision: PlanDecision, budget: RunBudget,
        quality: QualityAssessment,
    ) -> tuple[StopReason, str] | None:
        before = progress.state
        terminal = _decision_stop(before, decision, quality)
        if terminal is not None:
            if step.contract_valid is None:
                step.contract_valid = True
            if step.raw_proposal and step.raw_proposal.requests_satisfaction and not quality.goal_satisfied:
                progress.block(step, "quality_gate_rejection", quality.reasons[0])
            elif decision.next_tool is not None:
                progress.block(step, "quality_gate_rejection", quality.reasons[0])
            elif step.raw_proposal and step.raw_valid is None:
                step.raw_valid = True
            if decision.next_tool is None:
                progress.state = record_plan(before, decision)
            step.hypothesis_changes = _changes(before, progress.state)
            return terminal

        tool = decision.next_tool
        if tool is None:
            progress.block(step, "invalid_proposal", "The recommendation did not specify a useful next action.")
            return None
        if before.tool_call_count >= budget.limits.max_tool_calls:
            step.validation = "budget_exhausted"
            return StopReason.BUDGET_EXHAUSTED, "The tool call limit was reached."
        try:
            args = self.tools.authorize(tool, decision.tool_arguments, before, budget=budget)
        except ActionRejected as exc:
            step.fingerprint = action_fingerprint(tool, decision.tool_arguments) if exc.code == "duplicate_action" else None
            progress.block(step, exc.code, str(exc))
            if exc.code == "web_credit_limit":
                return StopReason.BUDGET_EXHAUSTED, "The web credit limit was reached."
            return None
        if step.contract_valid is None:
            step.contract_valid = True
        budget.remaining_time()
        if tool is ToolName.WEB_SEARCH:
            # Recheck after inference including any provider retries. A recovery
            # search needs a later planning decision and tool call for inspection.
            if ((before.goal.event_reference_date or any(a.tool_name in WEB_TOOLS for a in before.completed_actions))
                    and (step.number >= budget.limits.max_steps
                         or budget.llm_requests >= budget.limits.max_llm_requests
                         or before.tool_call_count + 2 > budget.limits.max_tool_calls)):
                step.validation = "budget_exhausted"
                return StopReason.BUDGET_EXHAUSTED, "Insufficient capacity to inspect a new search result."
            requested = decision.tool_arguments["max_results"]
            effective = args["max_results"]
            if requested != effective:
                note = f"Search max_results adjusted from {requested} to {effective}."
                step.note = f"{step.note} {note}" if step.note else note
        progress.state = record_plan(before, decision.model_copy(update={"tool_arguments": args}))
        action = progress.state.planned_actions[-1]
        step.action_id = action.action_id
        step.fingerprint = action_fingerprint(tool, args)
        step.authorized_tool = tool
        if step.raw_valid is None:
            step.raw_valid = True
        terminal = self._execute(progress, step, action, budget)
        step.hypothesis_changes = _changes(before, progress.state)
        return terminal

    def _execute(
        self, progress: _Progress, step: RunStep, action: ResearchAction, budget: RunBudget,
    ) -> tuple[StopReason, str] | None:
        started = utc_now()
        wait_started = budget.elapsed
        abort: tuple[StopReason, str] | None = None
        dispatched = Event()
        finished = Event()
        pending = progress.state

        def dispatch() -> ToolResult:
            if progress.observer is not None:
                progress.notify(ResearchActivity("tool_started", ToolName(action.tool_name), step.number))
                budget.remaining_time()
            dispatched.set()
            try:
                if action.tool_name in WEB_TOOLS:
                    return self.tools.execute(pending, action, budget=budget)
                return self.tools.execute(pending, action)
            finally:
                finished.set()

        try:
            result = budget.call(dispatch)
        except ResearchCancelled:
            raise
        except DeadlineExceeded:
            abort = StopReason.BUDGET_EXHAUSTED, "The elapsed-time limit was reached during a tool call."
            result = _failure(action, "DEADLINE_EXCEEDED", started)
        except KeyboardInterrupt:
            abort = StopReason.INTERRUPTED, "Research was interrupted during a tool call."
            result = _failure(action, "INTERRUPTED", started)
        except ActionRejected as exc:
            dispatched.clear()
            progress.flag(exc.code, str(exc), step=step.number)
            abort = StopReason.EXECUTION_ERROR, "Dispatch rejected the recorded action. Prior evidence was preserved."
            result = _failure(action, exc.code, started)
        except Exception:
            progress.flag("tool_execution", "The tool failed outside its result contract.", step=step.number)
            abort = StopReason.EXECUTION_ERROR, "The tool failed to return a structured result. Prior evidence was preserved."
            result = _failure(action, "TOOL_EXECUTION_ERROR", started)
        finally:
            step.tool_executed = dispatched.is_set()
            step.tool_wait_seconds = round(budget.elapsed - wait_started, 6)
            step.tool_in_flight_at_exit = step.tool_executed and not finished.is_set()
        try:
            progress.state = observe_result(progress.state, action, result, self.tools.provenance(ToolName(action.tool_name)))
        except (ValidationError, ValueError):
            progress.flag("tool_result_validation", "The result failed validation for the dispatched action.", step=step.number)
            result = _failure(action, "INVALID_TOOL_RESULT", started)
            progress.state = observe_result(progress.state, action, result, self.tools.provenance(ToolName(action.tool_name)))
            step.result_id = result.result_id
            step.observation_id = progress.state.observations[-1].observation_id
            progress.notify(ResearchActivity("tool_failed", ToolName(action.tool_name), step.number))
            progress.notify(ResearchActivity("observation_recorded", ToolName(action.tool_name), step.number),
                            checkpoint=True)
            return StopReason.EXECUTION_ERROR, "The invalid result was discarded and the last valid evidence was preserved."
        observation = progress.state.observations[-1]
        step.result_id = result.result_id
        step.observation_id = observation.observation_id
        tool = ToolName(action.tool_name)
        if step.tool_executed:
            progress.notify(ResearchActivity("tool_completed" if result.success else "tool_failed", tool, step.number))
        progress.notify(ResearchActivity("observation_recorded", tool, step.number), checkpoint=True)
        if result.success:
            progress.failed_actions = 0
            if observation.outcome in {ObservationOutcome.EMPTY, ObservationOutcome.INCOMPLETE}:
                progress.flag(f"observation_{observation.outcome}", observation.summary[:230], step=step.number)
            return None
        assert result.error is not None
        progress.failed_actions += 1
        progress.flag(f"tool_{result.error.code}", observation.summary, step=step.number)
        if abort is not None:
            return abort
        if result.error.code == WebErrorCode.BUDGET and not set(self.tools.available(progress.state, budget)) & WEB_TOOLS:
            return StopReason.BUDGET_EXHAUSTED, "The web credit limit was reached."
        if progress.failed_actions >= budget.limits.max_consecutive_failures:
            return StopReason.TOOL_FAILURE, "The consecutive tool failure limit was reached."
        return None


def _failure(action: ResearchAction, code: str, started: datetime) -> ToolResult:
    return ToolResult(
        result_id="r-" + uuid4().hex, action_id=action.action_id, tool_name=action.tool_name, success=False,
        error=ToolError(code=code, message="The dispatched action did not return a usable result."),
        metadata=ExecutionMetadata(started_at=started, finished_at=utc_now()),
    )
