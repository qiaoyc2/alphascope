"""Evaluation-only Qwen3 preflight and per-HTTP-attempt accounting."""

import re
from math import ceil

from financial_research_agent.agent.budget import LLMRequestBudgetExceeded
from financial_research_agent.providers.llm import LLMPerformance


CONTEXT = 4096
PER_REQUEST = CONTEXT * 4 // 5
TOTAL = PER_REQUEST * 24


def estimate_input(messages: list[dict[str, str]]) -> int:
    """Approximate English/JSON tokenization, including the system message's schema."""
    # Count digits individually, split long words and punctuation runs, and
    # charge each non-ASCII byte. Allow for chat delimiters and subword splits.
    count = 0
    for message in messages:
        for part in re.findall(r"[a-zA-Z]+|[0-9]|[^\w\s]+|_+|\s+|.", message["content"]):
            if not part.isascii():
                count += len(part.encode())
            elif part.isspace():
                count += part.count("\n") + len(part) // 8
            elif part.isalpha():
                count += ceil(len(part) / 7)
            else:
                count += ceil(len(part) / 2)
    return 64 + ceil(count * 1.10)


class TokenLimitExceeded(LLMRequestBudgetExceeded):
    detail = "The experimental token guard prevented further inference."


class TokenMonitor:
    def __init__(self):
        self.attempts: list[dict] = []
        self.measured = 0
        self.blocked = None
        self.planned = None

    def preflight(self, messages: list[dict[str, str]], output_limit: int) -> None:
        self.planned = estimate_input(messages) + output_limit
        if self.planned > PER_REQUEST:
            self.blocked = self.blocked or "planned_request"
        if self.measured + self.planned > TOTAL:
            self.blocked = self.blocked or "cumulative"
        if self.blocked:
            raise TokenLimitExceeded

    def record(self, performance: LLMPerformance) -> None:
        item = performance.model_dump(mode="json")
        prompt, generated = performance.input_tokens, performance.output_tokens
        actual = None
        if prompt is None or generated is None:
            self.blocked = "missing_telemetry"
        else:
            actual = prompt + generated
            self.measured += actual
            if actual > PER_REQUEST:
                self.blocked = "request_overrun"
            elif self.measured >= TOTAL:
                self.blocked = "cumulative"
        self.attempts.append(dict(item, planned=self.planned, actual=actual))
