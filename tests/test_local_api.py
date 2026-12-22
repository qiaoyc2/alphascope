"""Local API contracts, lifecycles, and persistence using offline research fixtures."""

from __future__ import annotations

import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event
from time import monotonic, sleep
from uuid import uuid4

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx2")

from fastapi.testclient import TestClient

from examples.local_api_fixture import (
    ANNOUNCEMENT, BLOCKING, CLARIFY, DEADLINE, FAILURE, PARTIAL, RETURN, FixtureRuntime,
)
from examples.autonomous_research_demo import FixturePrices
from financial_research_agent.api.app import create_app
from financial_research_agent.execution import ResearchCancelled, RunControl, provider_control
from financial_research_agent.local_models import (
    ActivityMetadata, ExecutionStatus, LocalError, SessionFilter,
)
from financial_research_agent.local_runtime import ConfiguredRuntime
from financial_research_agent.local_service import LocalResearch
from financial_research_agent.storage.artifacts import RunArtifacts
from financial_research_agent.storage.sqlite import EVENT_LIMIT, SessionRepository
from financial_research_agent.tools.market_data import MarketDataTool


BASE_URL = "http://localhost:8000"


@pytest.fixture
def local(tmp_path):
    runtime = FixtureRuntime()
    with TestClient(create_app(tmp_path, runtime, poll_seconds=0.01), base_url=BASE_URL) as client:
        yield client, runtime


def session(client, title="Alphabet"):
    response = client.post("/api/sessions", json={"title": title})
    assert response.status_code == 201, response.text
    return response.json()["id"]


def submit(client, identifier, question, **fields):
    response = client.post(f"/api/sessions/{identifier}/runs", json={"question": question, **fields})
    assert response.status_code == 202, response.text
    assert response.json()["status"] == "queued"
    return response.json()["id"]


def detail(client, run_id):
    response = client.get(f"/api/runs/{run_id}")
    assert response.status_code == 200
    return response.json()


def await_run(client, run_id):
    until = monotonic() + 5
    while monotonic() < until:
        result = detail(client, run_id)
        if result["status"] not in {"queued", "running", "cancellation_requested"}:
            return result
        sleep(0.01)
    pytest.fail("The fixture research did not finish")


def events(client, run_id, *, after=0, last=None):
    response = client.get(f"/api/runs/{run_id}/events", params={"after": after},
                          headers={"Last-Event-ID": str(last)} if last is not None else None)
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/event-stream")
    return [json.loads(line.removeprefix("data: ")) for line in response.text.splitlines() if line.startswith("data: ")]


def test_session_validation_filter_order_and_openapi(local):
    client, runtime = local
    first = session(client)
    second = session(client, "  Microsoft  ")
    page = client.get("/api/sessions", params={"limit": 1}).json()
    assert page["total"] == 2
    assert [(item["id"], item["title"]) for item in page["sessions"]] == [(second, "Microsoft")]
    assert client.get("/api/sessions", params={"offset": 1}).json()["sessions"][0]["id"] == first
    assert client.patch(f"/api/sessions/{first}", json={"title": "Renamed"}).json()["title"] == "Renamed"
    assert client.get("/api/sessions").json()["sessions"][0]["id"] == first
    for url in ("/api/sessions?limit=0", "/api/sessions?limit=101", "/api/sessions?offset=-1",
                "/api/sessions?filter=invalid", "/api/runs/not-a-uuid", "/api/sessions/123"):
        assert client.get(url).status_code == 422
    assert client.get(f"/api/sessions/{uuid4().hex}").status_code == 404
    assert client.get(f"/api/runs/{uuid4().hex}").status_code == 404
    for question in ("  ", "a" * 2001):
        assert client.post(f"/api/sessions/{first}/runs", json={"question": question}).status_code == 422
    assert client.patch(f"/api/sessions/{first}", json={"title": "x" * 161}).status_code == 422
    assert client.post("/api/sessions", json={"unexpected": "value"}).status_code == 422
    paths = client.get("/openapi.json").json()["paths"]
    assert paths["/api/sessions/{session_id}/runs"]["post"]["responses"]["202"]
    assert "text/event-stream" in paths["/api/runs/{run_id}/events"]["get"]["responses"]["200"]["content"]
    assert not runtime.questions


def test_run_visualization_exports_and_replay(local):
    client, runtime = local
    identifier = session(client)
    run_id = submit(client, identifier, RETURN)
    result = await_run(client, run_id)
    assert result["status"] == "completed"
    assert result["evidence_quality"] == "sufficient"
    assert result["review_state"] == "unread"
    assert result["scope"]["ticker"] == "GOOGL"
    assert result["usage"]["llm_requests"] >= 1
    assert result["usage"]["search_credits_reserved"] == 0
    assert result["evidence"] and result["result"]["supported_findings"] and result["result"]["citations"]
    assert result["result"]["metrics"][0]["stock"]["return_pct"] == pytest.approx(6)
    assert [point["close"] for point in result["price_series"][0]["points"]] == [100.0, 106.0]
    report_url = f"/api/runs/{run_id}/report"
    assert client.get(report_url + "?format=json").json() == result["result"]
    md = client.get(report_url)
    assert md.headers["content-type"].startswith("text/markdown")
    assert md.headers["content-disposition"].startswith("attachment;")
    assert "GOOGL" in md.text
    assert client.get(report_url + "?format=txt").status_code == 422
    activity = events(client, run_id)
    assert [event["id"] for event in activity] == list(range(1, len(activity) + 1))
    assert [event["type"] for event in activity] == [
        "run_created", "run_started", "goal_interpreted", "tool_started", "tool_completed",
        "observation_recorded", "report_generated", "run_completed",
    ]
    assert activity[3]["metadata"]["tool"] == "market_data"
    assert activity[3]["run_id"] == run_id
    assert RETURN not in json.dumps(activity)
    assert events(client, run_id, last=activity[-2]["id"]) == activity[-1:]
    assert events(client, run_id, after=1, last=activity[-1]["id"]) == []
    assert client.get(f"/api/runs/{run_id}/events?after=99999").status_code == 409
    announcement = await_run(client, submit(client, identifier, ANNOUNCEMENT))
    assert announcement["result"]["supported_findings"]
    assert not announcement["price_series"]
    assert runtime.questions == [RETURN, ANNOUNCEMENT]


def test_unique_review_counts_and_clarification_resolution(local):
    client, _ = local
    first = session(client)
    second = session(client, "Other")
    first_result = submit(client, first, RETURN)
    await_run(client, first_result)
    second_result = submit(client, first, RETURN)
    await_run(client, second_result)
    clarification_id = submit(client, first, CLARIFY)
    clarification = await_run(client, clarification_id)
    assert clarification["status"] == "awaiting_input"
    assert clarification["clarification"]["request"]
    assert clarification["clarification"]["resolved_at"] is None
    assert events(client, clarification_id)[-1]["type"] == "clarification_required"
    expected = {
        "total_sessions": 2, "sufficient_sessions": 1,
        "needs_review": {"total": 1, "unread_results": 1, "awaiting_input": 1, "overlap": 1},
    }
    assert client.get("/api/overview").json() == expected
    for selected in ("sufficient", "needs_review"):
        assert [item["id"] for item in client.get(f"/api/sessions?filter={selected}").json()["sessions"]] == [first]
    assert client.get(f"/api/sessions/{first}?limit=2&offset=1").json()["total_runs"] == 3
    assert client.get("/api/overview").json() == expected
    assert client.post(f"/api/runs/{clarification_id}/read").json()["review_state"] == "read"
    assert client.get("/api/overview").json() == expected
    for identifier in (first_result, second_result, second_result):
        assert client.post(f"/api/runs/{identifier}/read").json()["review_state"] == "read"
    assert client.get("/api/overview").json()["needs_review"]["awaiting_input"] == 1
    assert client.post(f"/api/sessions/{second}/runs",
                       json={"question": RETURN, "resolves_run_id": clarification_id}).status_code == 409
    assert client.get(f"/api/sessions/{second}").json()["total_runs"] == 0
    partial_id = submit(client, first, PARTIAL, resolves_run_id=clarification_id)
    partial = await_run(client, partial_id)
    assert partial["status"] == "completed"
    assert partial["evidence_quality"] == "partial"
    assert partial["clarification"] is None
    assert detail(client, clarification_id)["clarification"]["resolving_run_id"] == partial_id
    assert detail(client, clarification_id)["clarification"]["resolution"] == "restated"
    assert client.get("/api/overview").json()["sufficient_sessions"] == 0
    client.post(f"/api/runs/{partial_id}/read")
    assert client.get("/api/overview").json()["needs_review"]["total"] == 0
    other = submit(client, first, CLARIFY)
    await_run(client, other)
    for _ in range(2):
        assert client.post(f"/api/runs/{other}/clarification/dismiss").json()["clarification"]["resolution"] == "dismissed"
    assert client.get("/api/overview").json()["needs_review"]["total"] == 0


def test_failed_run_preserves_supported_finding_and_sufficient_count(local):
    client, _ = local
    identifier = session(client)
    await_run(client, submit(client, identifier, RETURN))
    run_id = submit(client, identifier, FAILURE)
    run = await_run(client, run_id)
    assert run["status"] == "failed"
    assert run["stop_reason"] == "tool_failure"
    assert run["error_code"] == "research_failed"
    assert run["evidence_quality"] == "partial"
    assert run["result"]["supported_findings"]
    assert run["review_state"] == "unread"
    assert events(client, run_id)[-1]["type"] == "run_failed"
    assert client.get("/api/overview").json()["sufficient_sessions"] == 1


@pytest.mark.parametrize("blocking_question", [BLOCKING, DEADLINE])
def test_active_slot_survives_cancel_and_deadline_drain(tmp_path, blocking_question):
    entered, release = Event(), Event()

    def block():
        entered.set()
        assert release.wait(5)

    with TestClient(create_app(tmp_path, FixtureRuntime(block), poll_seconds=0.01), base_url=BASE_URL) as client:
        identifier = session(client)
        await_run(client, submit(client, identifier, RETURN))
        try:
            run_id = submit(client, identifier, blocking_question)
            assert entered.wait(3)
            if blocking_question == DEADLINE:
                sleep(0.45)
            assert client.get("/api/health").status_code == 200
            assert client.get("/api/overview").json()["sufficient_sessions"] == 1
            assert client.get(f"/api/runs/{run_id}/report").status_code == 409
            assert client.post(f"/api/runs/{run_id}/cancel").json()["status"] == "cancellation_requested"
            assert client.post(f"/api/runs/{run_id}/cancel").json()["status"] == "cancellation_requested"
            assert client.post(f"/api/sessions/{identifier}/runs", json={"question": RETURN}).status_code == 409
            pending = detail(client, run_id)
            assert pending["status"] == "cancellation_requested"
            assert pending["operation_in_flight"]
        finally:
            release.set()
        cancelled = await_run(client, run_id)
        assert cancelled["status"] == "cancelled"
        assert not cancelled["operation_in_flight"]
        assert cancelled["stop_reason"] == "cancelled"
        if blocking_question == BLOCKING:
            assert cancelled["result"]["supported_findings"]
            assert cancelled["result"]["stop_reason"] == "cancelled"
        assert [event["type"] for event in events(client, run_id)].count("cancellation_requested") == 1
        assert events(client, run_id)[-1]["type"] == "run_cancelled"
        assert client.post(f"/api/runs/{run_id}/cancel").status_code == 409
        assert client.get("/api/overview").json()["sufficient_sessions"] == 1
        assert await_run(client, submit(client, identifier, RETURN))["status"] == "completed"


def test_concurrent_reservations_are_atomic(tmp_path):
    repo = SessionRepository(tmp_path / "sessions.sqlite3")
    repo.initialize()
    identifier = repo.create_session("Concurrent").id
    gate = Barrier(2)

    def attempt():
        gate.wait()
        try:
            return repo.reserve(identifier, RETURN, None).id
        except LocalError as exc:
            return exc.code

    with ThreadPoolExecutor(max_workers=2) as executor:
        jobs = [executor.submit(attempt) for _ in range(2)]
        results = [job.result(timeout=5) for job in jobs]
    assert results.count("active_run") == 1
    assert repo.session(identifier, 10, 0).total_runs == 1


def test_recovery_marks_interrupted_and_reopens_history(tmp_path):
    runtime = FixtureRuntime()
    with TestClient(create_app(tmp_path, runtime), base_url=BASE_URL) as client:
        identifier = session(client)
        good = submit(client, identifier, RETURN)
        await_run(client, good)
    repo = SessionRepository(tmp_path / "sessions.sqlite3")
    unfinished = repo.reserve(identifier, RETURN, None)
    repo.mark_started(unfinished.id)
    snapshots = []
    runtime.run(RETURN, RunControl(), lambda _activity, state: snapshots.append(state) if state else None)
    RunArtifacts(tmp_path / "artifacts").write_state(unfinished.id, snapshots[-1])
    clean_runtime = FixtureRuntime()
    with TestClient(create_app(tmp_path, clean_runtime), base_url=BASE_URL) as client:
        assert not clean_runtime.questions
        previous = detail(client, good)
        assert previous["status"] == "completed"
        interrupted = detail(client, unfinished.id)
        assert interrupted["status"] == "interrupted"
        assert interrupted["result"]["supported_findings"]
        assert interrupted["usage"] is None
        assert events(client, unfinished.id)[-1]["type"] == "run_interrupted"
        assert client.get("/api/overview").json()["sufficient_sessions"] == 1
        assert client.get(f"/api/sessions/{identifier}").json()["latest_run_id"] == unfinished.id


def test_repository_version_owner_and_rollback(tmp_path):
    from contextlib import closing

    path = tmp_path / "sessions.sqlite3"
    repo = SessionRepository(path)
    repo.initialize()
    repo.initialize()
    with closing(sqlite3.connect(path)) as db:
        assert db.execute("PRAGMA user_version").fetchone() == (1,)
    with repo.owner(), pytest.raises(RuntimeError, match="reserve"):
        with SessionRepository(path).owner():
            pytest.fail("A second process owner was admitted")
    identifier = repo.create_session("Rollback").id
    with pytest.raises(LocalError, match="clarification_not_open"):
        repo.reserve(identifier, RETURN, uuid4().hex)
    assert not repo.unfinished()
    assert repo.sessions(SessionFilter.ALL, 5, 0).sessions[0].latest_run_id is None
    with closing(sqlite3.connect(path)) as db:
        db.execute("PRAGMA user_version = 99")
    with pytest.raises(RuntimeError, match="schema version"):
        repo.initialize()


def test_event_retention_preserves_monotonic_ids(tmp_path, monkeypatch):
    import financial_research_agent.storage.sqlite as storage

    monkeypatch.setattr(storage, "EVENT_LIMIT", min(4, EVENT_LIMIT))
    repo = SessionRepository(tmp_path / "sessions.sqlite3")
    repo.initialize()
    identifier = repo.create_session("Events").id
    run = repo.reserve(identifier, RETURN, None)
    repo.mark_started(run.id)
    for _ in range(5):
        repo.publish(run.id, "tool_started", ActivityMetadata(tool="market_data", step=1))
    result = repo.events(run.id, 0)
    assert (result.first_id, result.last_id) == (4, 7)
    assert [event.id for event in repo.events(run.id, 4).events] == [5, 6, 7]


def test_fresh_sse_replay_starts_at_oldest_retained_event(local, monkeypatch):
    import financial_research_agent.storage.sqlite as storage

    monkeypatch.setattr(storage, "EVENT_LIMIT", 3)
    client, _ = local
    run_id = submit(client, session(client), RETURN)
    await_run(client, run_id)
    assert client.get(f"/api/runs/{run_id}/events?after=1").status_code == 409
    replay = events(client, run_id, after=0)
    assert [item["id"] for item in replay] == [6, 7, 8]
    assert replay[-1]["type"] == "run_completed"
    assert events(client, run_id, last=8) == []


def test_missing_and_unsafe_artifact_references(tmp_path):
    runtime = FixtureRuntime()
    with TestClient(create_app(tmp_path, runtime), base_url=BASE_URL) as client:
        identifier = session(client)
        run_id = submit(client, identifier, RETURN)
        result = await_run(client, run_id)
        assert result["report_available"]
        with pytest.raises(ValueError, match="reference"):
            RunArtifacts(tmp_path / "artifacts").read_report(run_id, "../escape", "md")
        with pytest.raises(ValueError, match="run ID"):
            RunArtifacts(tmp_path / "artifacts").state("../escape")
        report_file = next((tmp_path / "artifacts" / run_id).glob("alphascope-*.json"))
        report_file.unlink()
        assert client.get(f"/api/runs/{run_id}/report?format=json").status_code == 404
        assert not detail(client, run_id)["report_available"]


def test_security_errors_and_origin_allowlist(local):
    client, runtime = local
    allow = {"Origin": "http://localhost:3000"}
    assert client.get("/api/health", headers={"Host": "unapproved.invalid"}).status_code == 400
    for headers in ({"Origin": "https://unapproved.invalid"}, {"Origin": "null"},
                    {"Sec-Fetch-Site": "cross-site"}, {"Origin": "http://localhost:3001"}):
        assert client.post("/api/sessions", json={}, headers=headers).status_code == 403
    response = client.options("/api/sessions", headers={
        **allow, "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "Content-Type",
    })
    assert response.status_code == 200
    assert response.headers["Access-Control-Allow-Origin"] == allow["Origin"]
    allowed = client.post("/api/sessions", json={}, headers=allow)
    assert allowed.status_code == 201
    assert allowed.headers["Access-Control-Allow-Origin"] == allow["Origin"]
    assert client.post("/api/sessions", content="title=testing").status_code == 415
    assert client.post("/api/sessions", content=b"a" * 16_385).status_code == 413
    assert client.post("/api/sessions", content=iter([b"a" * 8193, b"b" * 8193]),
                       headers={"content-type": "application/json"}).status_code == 413
    credential = runtime.secrets[0]
    invalid = client.post("/api/sessions", json={credential: credential})
    assert invalid.status_code == 422 and credential not in invalid.text
    rejected = client.post("/api/sessions", json={"title": credential})
    assert rejected.status_code == 422 and credential not in rejected.text
    assert credential not in client.get("/api/system/status").text
    assert not runtime.questions


def test_status_reads_ledger_without_calling_providers(tmp_path, monkeypatch):
    import financial_research_agent.local_runtime as runtime_module

    ledger_path = tmp_path / "credits.sqlite3"
    monkeypatch.setattr(runtime_module, "WEB_CREDIT_LEDGER", ledger_path)
    for field in ("WEB_SEARCH_ENABLED", "WEB_SEARCH_FREE_ONLY_VERIFIED"):
        monkeypatch.setenv(field, "true")
    monkeypatch.setenv("TAVILY_API_KEY", "fixture-key-hidden")
    monkeypatch.setattr(runtime_module, "open_llm_provider", lambda *_: pytest.fail("status opened Ollama"))
    monkeypatch.setattr(runtime_module, "create_market_data_provider", lambda *_: pytest.fail("status opened market data"))
    month = runtime_module.utc_now().strftime("%Y-%m")
    with sqlite3.connect(ledger_path) as db:
        db.execute("CREATE TABLE usage (month TEXT PRIMARY KEY, reserved INTEGER NOT NULL)")
        db.execute("INSERT INTO usage VALUES (?, 13)", (month,))
    runtime = ConfiguredRuntime()
    with TestClient(create_app(tmp_path / "api", runtime), base_url=BASE_URL) as client:
        status = client.get("/api/system/status")
        assert status.json()["credits"]["reserved"] == 13
        assert status.json()["web_search_ready"]
        assert status.json()["web_search"]["credentials_present"]
        assert status.json()["web_search"]["reachable"] is None
        assert status.json()["runtime"]["verified"] is None
        assert "fixture-key-hidden" not in status.text
        assert "credits.sqlite3" not in status.text


def test_service_is_usable_without_http(tmp_path):
    runtime = FixtureRuntime()
    repo = SessionRepository(tmp_path / "sessions.sqlite3")
    repo.initialize()
    service = LocalResearch(repo, RunArtifacts(tmp_path / "artifacts"), runtime.run)
    try:
        session_record = service.create_session("Standalone")
        run = service.submit(session_record.id, RETURN, None)
        deadline = monotonic() + 5
        while monotonic() < deadline and service.detail(run.id).status != ExecutionStatus.COMPLETED:
            sleep(0.01)
        assert service.detail(run.id).status == ExecutionStatus.COMPLETED
        assert service.overview().sufficient_sessions == 1
    finally:
        service.close()


def test_shutdown_waits_for_inflight_work_and_persists_cancel(tmp_path):
    entered, release = Event(), Event()

    def block():
        entered.set()
        assert release.wait(5)

    runtime = FixtureRuntime(block)
    repo = SessionRepository(tmp_path / "sessions.sqlite3")
    repo.initialize()
    service = LocalResearch(repo, RunArtifacts(tmp_path / "artifacts"), runtime.run)
    with ThreadPoolExecutor(max_workers=1) as executor:
        identifier = service.create_session("Shutdown").id
        run = service.submit(identifier, BLOCKING, None)
        assert entered.wait(3)
        closing = executor.submit(service.close)
        try:
            deadline = monotonic() + 3
            while monotonic() < deadline and repo.run(run.id)[0].status != ExecutionStatus.CANCELLATION_REQUESTED:
                sleep(0.01)
            assert repo.run(run.id)[0].status == ExecutionStatus.CANCELLATION_REQUESTED
            assert not closing.done()
            with pytest.raises(LocalError, match="shutting_down"):
                service.submit(identifier, RETURN, None)
        finally:
            release.set()
        closing.result(timeout=5)
    assert repo.run(run.id)[0].status == ExecutionStatus.CANCELLED
    assert repo.events(run.id, 0).events[-1].type == "run_cancelled"


def test_cancel_prevents_second_provider_call_during_benchmark_comparison():
    from datetime import date

    control = RunControl()
    requested = []

    class Prices(FixturePrices):
        def get_price_history(self, request):
            requested.append(request.ticker)
            control.cancelled.set()
            return super().get_price_history(request)

    with provider_control(control), pytest.raises(ResearchCancelled):
        MarketDataTool(Prices()).compare_performance(
            action_id="benchmark", ticker="GOOGL", benchmark="QQQ",
            start_date=date(2026, 8, 28), end_date=date(2026, 10, 12),
        )
    assert requested == ["GOOGL"]
