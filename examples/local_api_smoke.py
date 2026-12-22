"""Exercise AlphaScope via a real loopback server, including an API restart.

Run from the repository root with python -m examples.local_api_smoke.
"""

from __future__ import annotations

import argparse
import json
import socket
import subprocess
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from time import monotonic, sleep

import httpx2 as httpx
import uvicorn

from examples.local_api_fixture import BLOCKING, CLARIFY, RETURN, FixtureRuntime
from financial_research_agent.api.app import create_app


def _wait_for(predicate, *, timeout: float = 10, description: str):
    deadline = monotonic() + timeout
    while monotonic() < deadline:
        result = predicate()
        if result:
            return result
        sleep(0.025)
    raise AssertionError(f"Timed out waiting for {description}.")


def _serve(directory: Path) -> None:
    def block() -> None:
        nonlocal calls
        calls += 1
        (directory / f"tool-entered-{calls}").touch()
        _wait_for((directory / f"tool-release-{calls}").exists, timeout=15, description="fixture release")

    calls = 0
    runtime = FixtureRuntime(block, block_questions=(RETURN, BLOCKING))
    app = create_app(directory, runtime, heartbeat_seconds=0.15, poll_seconds=0.025)
    config = uvicorn.Config(app, host="127.0.0.1", access_log=False, log_level="warning",
                            proxy_headers=False, timeout_graceful_shutdown=2)
    server = uvicorn.Server(config)

    def stop_on_parent_signal():
        sys.stdin.buffer.read(1)
        server.should_exit = True

    Thread(target=stop_on_parent_signal, daemon=True).start()
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        # Publish only the complete port number. A reader can otherwise see an
        # empty file between creation and the first write during a restart.
        pending = directory / "port.tmp"
        pending.write_text(str(listener.getsockname()[1]), encoding="ascii")
        pending.replace(directory / "port")
        server.run(sockets=[listener])


@contextmanager
def _server(directory: Path) -> Iterator[httpx.Client]:
    port_file = directory / "port"
    port_file.unlink(missing_ok=True)
    with subprocess.Popen(
        [sys.executable, "-B", "-m", "examples.local_api_smoke", "--serve", str(directory)],
        stdin=subprocess.PIPE,
    ) as child:
        try:
            _wait_for(port_file.exists, description="loopback listener")
            port = int(port_file.read_text(encoding="ascii"))
            with httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=6, trust_env=False) as client:
                def available():
                    try:
                        return client.get("/api/health").status_code == 200
                    except httpx.TransportError:
                        return False

                _wait_for(available, description="health check")
                yield client
        finally:
            assert child.stdin is not None
            child.stdin.close()
            try:
                child.wait(timeout=8)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()
                raise AssertionError("API child did not shut down within the smoke-test timeout.") from None
            assert child.returncode == 0


def _json(response: httpx.Response, status: int = 200) -> dict:
    assert response.status_code == status, (response.status_code, response.text)
    return response.json()


def _activity(lines) -> Iterator[dict]:
    for line in lines:
        if line.startswith("data: "):
            yield json.loads(line.removeprefix("data: "))


def _smoke(directory: Path) -> None:
    with _server(directory) as client:
        session = _json(client.post("/api/sessions", json={"title": "Alphabet fixture research"}), 201)
        session_url = f"/api/sessions/{session['id']}"

        def submit(question: str) -> str:
            result = _json(client.post(f"{session_url}/runs", json={"question": question}), 202)
            assert result["status"] == "queued"
            return f"/api/runs/{result['id']}"

        result_url = submit(RETURN)
        try:
            with client.stream("GET", f"{result_url}/events") as streaming:
                assert streaming.status_code == 200
                activity = _activity(streaming.iter_lines())
                recorded = []
                for event in activity:
                    recorded.append(event)
                    if event["type"] == "tool_started":
                        break
                _wait_for((directory / "tool-entered-1").exists, description="live tool dispatch")
                assert _json(client.get(result_url))["operation_in_flight"]
                (directory / "tool-release-1").touch()
                recorded.extend(activity)
        finally:
            (directory / "tool-release-1").touch()
        kinds = [entry["type"] for entry in recorded]
        assert {"goal_interpreted", "tool_started", "tool_completed", "observation_recorded"} <= set(kinds)
        assert kinds[-1] == "run_completed"
        body = client.get(f"{result_url}/events", headers={"Last-Event-ID": str(recorded[-2]["id"])})
        assert list(_activity(body.iter_lines())) == recorded[-1:]
        result = _json(client.get(result_url))
        assert result["status"] == "completed" and result["evidence_quality"] == "sufficient"
        assert result["result"]["supported_findings"] and result["price_series"]
        assert _json(client.get("/api/overview"))["needs_review"]["total"] == 1
        assert _json(client.get("/api/sessions?filter=needs_review"))["total"] == 1
        assert _json(client.post(f"{result_url}/read"))["review_state"] == "read"
        assert _json(client.get("/api/overview"))["needs_review"]["total"] == 0
        markdown = client.get(f"{result_url}/report")
        assert markdown.status_code == 200 and markdown.headers["content-type"].startswith("text/markdown")
        assert "GOOGL" in markdown.text
        assert _json(client.get(f"{result_url}/report?format=json")) == result["result"]
        print("PASS  conversation, run submission, live and replayed SSE, typed findings, review, Markdown and JSON")

        clarification_url = submit(CLARIFY)
        clarification_stream = client.get(f"{clarification_url}/events")
        assert list(_activity(clarification_stream.iter_lines()))[-1]["type"] == "clarification_required"
        clarification = _json(client.get(clarification_url))
        assert clarification["status"] == "awaiting_input" and clarification["clarification"]["request"]
        assert _json(client.get("/api/overview"))["needs_review"]["awaiting_input"] == 1
        print("PASS  persisted clarification and overview classification")

        cancel_url = submit(BLOCKING)
        try:
            _wait_for((directory / "tool-entered-2").exists, description="in-flight fixture call")
            # Read a heartbeat and close the stream while the run is still in progress.
            with client.stream("GET", f"{cancel_url}/events") as stream:
                assert stream.status_code == 200
                assert any(line == ": heartbeat" for line in stream.iter_lines())
            assert _json(client.get(cancel_url))["status"] == "running"
            assert _json(client.post(f"{cancel_url}/cancel"), 202)["status"] == "cancellation_requested"
            conflict = client.post(f"{session_url}/runs", json={"question": RETURN})
            assert _json(conflict, 409)["error"]["code"] == "active_run"
            pending = _json(client.get(cancel_url))
            assert pending["status"] == "cancellation_requested" and pending["operation_in_flight"]
        finally:
            (directory / "tool-release-2").touch()
        assert list(_activity(client.get(f"{cancel_url}/events").iter_lines()))[-1]["type"] == "run_cancelled"
        cancelled = _json(client.get(cancel_url))
        assert cancelled["status"] == "cancelled" and cancelled["result"]["supported_findings"]
        print("PASS  heartbeat, disconnect independence, cooperative cancellation, active-run conflict")

    with _server(directory) as client:
        restored = _json(client.get(session_url))
        assert restored["id"] == session["id"] and restored["total_runs"] == 3
        assert [run["status"] for run in restored["runs"]] == ["completed", "awaiting_input", "cancelled"]
        assert _json(client.get(result_url))["review_state"] == "read"
        assert _json(client.get(f"{result_url}/report?format=json")) == result["result"]
        print("PASS  API process restart, persisted history, review state and report")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serve", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.serve is not None:
        _serve(args.serve)
        return
    with TemporaryDirectory(prefix="alphascope-m8a-") as temporary:
        _smoke(Path(temporary))


if __name__ == "__main__":
    main()
