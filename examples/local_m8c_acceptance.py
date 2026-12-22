"""Launch an isolated, one-attempt-per-question M8C acceptance API."""

from __future__ import annotations

import argparse
from pathlib import Path
from threading import Thread
import sys

import requests
import uvicorn

from financial_research_agent.agent.runner import ResearchObserver, ResearchRun
from financial_research_agent.api.app import create_app
from financial_research_agent.execution import RunControl
from financial_research_agent.local_runtime import ConfiguredRuntime


QUESTIONS = {
    "A": "How's NVIDIA's stock goes?",
    "B": "How has AAPL performed over the past month?",
    "C": "Why is Google dropping recently?",
    "D": "Compare NVIDIA and AMD over the past month.",
    "E": "When is NVIDIA's next earnings call?",
    "F": "How's the stock doing?",
}


def _confirmed_web_allowance(runtime: ConfiguredRuntime) -> int:
    settings = runtime.web
    local = runtime.status().credits
    if not settings.ready or local.reserved is None:
        raise SystemExit("Tavily free-only configuration and local ledger are required.")
    try:
        with requests.Session() as client:
            client.trust_env = False
            response = client.get(
                "https://api.tavily.com/usage", timeout=10, allow_redirects=False,
                headers={"Authorization": "Bearer " + settings.api_key.get_secret_value()},
            )
            if response.status_code != 200:
                raise ValueError
            payload = response.json()
        account, key = payload["account"], payload["key"]
        if (account["current_plan"].casefold() != "researcher" or account["plan_limit"] != 1000
                or account["paygo_usage"] != 0 or account.get("paygo_limit") not in (None, 0)):
            raise ValueError
        headroom = [account["plan_limit"] - account["plan_usage"], local.monthly_limit - local.reserved]
        if key.get("limit") is not None:
            headroom.append(key["limit"] - key["usage"])
        allowance = min(settings.max_credits, 5, *headroom)
        if not isinstance(allowance, int) or allowance < 1:
            raise ValueError
    except (requests.RequestException, KeyError, ValueError, AttributeError, TypeError):
        raise SystemExit("Could not verify free plan credit headroom for M8C scenario E.") from None
    return allowance


class AcceptanceRuntime(ConfiguredRuntime):
    def __init__(self, tavily_confirmed: bool) -> None:
        super().__init__()
        self.allowed = {question for case, question in QUESTIONS.items() if (case == "E") == tavily_confirmed}
        self.attempted: set[str] = set()
        if self.market.provider != "alpaca" or self.market.feed != "sip" or self.llm.model != "qwen3:8b":
            raise SystemExit("Expected the existing Qwen3 8B and historical Alpaca SIP configuration.")
        if tavily_confirmed:
            self.web = self.web.model_copy(update={"max_credits": _confirmed_web_allowance(self), "search_depth": "basic"})
        else:
            self.web = self.web.model_copy(update={"enabled": False})

    def run(self, question: str, control: RunControl, observe: ResearchObserver) -> ResearchRun:
        if question not in self.allowed or question in self.attempted:
            raise ValueError("Only one execution of each designated M8C scenario is allowed.")
        self.attempted.add(question)
        return super().run(question, control, observe)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", required=True, type=Path, help="A fresh directory for the isolated API.")
    parser.add_argument("--port", type=int, default=8010)
    parser.add_argument("--tavily-confirmed", action="store_true",
                        help="Use only after checking that the Researcher plan is free and PAYGO is off for this account.")
    parser.add_argument("--stop-on-stdin-close", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.data_dir.exists():
        parser.error("Choose a fresh data directory for the isolated API.")
    runtime = AcceptanceRuntime(args.tavily_confirmed)
    args.data_dir.mkdir(parents=True, exist_ok=False)
    app = create_app(args.data_dir, runtime)
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=args.port, proxy_headers=False,
                                          access_log=False, timeout_graceful_shutdown=3))
    if args.stop_on_stdin_close:
        def stop() -> None:
            sys.stdin.buffer.read(1)
            server.should_exit = True

        Thread(target=stop, daemon=True).start()
    server.run()


if __name__ == "__main__":
    main()
