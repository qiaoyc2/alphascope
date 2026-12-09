"""Deterministic runtime shared by M8A's in-process and real-HTTP checks."""

from __future__ import annotations

from collections.abc import Callable

from evals.cases import CASES, CLOCK, ScriptedProvider, registry
from financial_research_agent.agent.runner import ResearchObserver, ResearchRun, ResearchRunner
from financial_research_agent.execution import RunControl
from financial_research_agent.local_models import CreditStatus, ProviderStatus, SystemStatus


_CASES = {case.case_id: case for case in CASES}
RETURN = _CASES["E3"].question
CLARIFY = _CASES["E1"].question
PARTIAL = _CASES["E9"].question
ANNOUNCEMENT = _CASES["E11"].question
FAILURE = CLARIFY.replace("decline", "drop")
BLOCKING = RETURN.replace("historical adjusted", "simulated historical adjusted")
DEADLINE = RETURN.replace("historical adjusted", "bounded historical adjusted")
_QUESTIONS = {
    RETURN: "E3", CLARIFY: "E1", PARTIAL: "E9", ANNOUNCEMENT: "E11",
    FAILURE: "E8", BLOCKING: "E3", DEADLINE: "E3",
}


class FixtureRuntime:
    secrets = ("fixture-secret-do-not-expose",)

    def __init__(self, block: Callable[[], None] | None = None, *,
                 block_questions: tuple[str, ...] = (BLOCKING, DEADLINE)):
        self.block = block
        self.block_questions = block_questions
        self.questions: list[str] = []

    def run(self, question: str, control: RunControl, observe: ResearchObserver) -> ResearchRun:
        self.questions.append(question)
        case = _CASES[_QUESTIONS[question]]
        tools = registry(case)
        if self.block and question in self.block_questions:
            assert tools.market_data is not None
            get = tools.market_data.provider.get_price_history

            def get_price_history(request):
                self.block()
                return get(request)

            tools.market_data.provider.get_price_history = get_price_history
        limits = case.limits if question != DEADLINE else case.limits.model_copy(update={"runtime_seconds": 0.35})
        return ResearchRunner(ScriptedProvider(case), tools).run(
            question, limits, today=CLOCK, control=control, observer=observe,
        )

    def status(self) -> SystemStatus:
        fixture = ProviderStatus(name="fixture", configured=True)
        return SystemStatus(
            runtime=fixture, model="scripted", market_data=fixture, sec_edgar=fixture, web_search=fixture,
            web_search_enabled=False, web_search_free_only_verified=False, web_search_ready=False,
            credits=CreditStatus(period_utc="2026-10", reserved=0, monthly_limit=1000, per_run_limit=5),
        )
