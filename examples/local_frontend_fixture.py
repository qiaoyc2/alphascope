"""Serve the real M8A API with the existing scripted research engine for M8B."""

from __future__ import annotations

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic, sleep

import uvicorn

from evals.m8c1 import QUESTIONS, run_case
from examples.local_api_fixture import BLOCKING, RETURN, FixtureRuntime
from financial_research_agent.agent.runner import ResearchObserver, ResearchRun
from financial_research_agent.api.app import create_app
from financial_research_agent.execution import RunControl


class FrontendFixtureRuntime(FixtureRuntime):
    def run(self, question: str, control: RunControl, observe: ResearchObserver) -> ResearchRun:
        if question == QUESTIONS["nvidia"][0]:
            run, _, _ = run_case("nvidia", None, control=control, observer=observe)
            return run
        return super().run(question, control, observe)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--controls", type=Path, help="Optional browser-test gates for fixture market calls.")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    calls = 0

    def block() -> None:
        nonlocal calls
        if args.controls is None:
            return
        calls += 1
        release = args.controls / f"release-{calls}"
        cutoff = monotonic() + 45
        while not release.exists():
            if monotonic() > cutoff:
                raise TimeoutError("The fixture market-call gate was not released.")
            sleep(0.02)

    runtime = FrontendFixtureRuntime(block, block_questions=(RETURN, BLOCKING))
    with TemporaryDirectory(prefix="alphascope-m8b-api-") as temporary:
        uvicorn.run(
            create_app(Path(temporary), runtime, heartbeat_seconds=0.4, poll_seconds=0.04),
            host="127.0.0.1", port=args.port, proxy_headers=False, access_log=False,
            timeout_graceful_shutdown=3, log_level="warning",
        )


if __name__ == "__main__":
    main()
