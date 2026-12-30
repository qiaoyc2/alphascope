"""M9B.1 only changes per-run limits in the isolated experiment."""

from dataclasses import replace

import pytest

from evals.m9b1 import ARMS, D, PLUS, TASKS, Session, run, score
from evals.m9b1_compare import compare
from financial_research_agent.agent.budget import ResearchLimits
from financial_research_agent.config import WebSearchSettings


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def deny(*args, **kwargs):
        pytest.fail("No external connections or real reservations")

    monkeypatch.setattr("requests.Session.send", deny)
    monkeypatch.setattr("socket.getaddrinfo", deny)
    monkeypatch.setattr("financial_research_agent.tools.web_search._reserve_local_monthly", deny)


def test_only_experimental_limits_change():
    settings = WebSearchSettings()
    assert ResearchLimits() == D.limits
    assert (settings.max_search_calls, settings.max_extract_urls, settings.max_credits) == (D.searches, D.urls, D.credits)
    assert settings.max_monthly_credits == 1000
    assert (PLUS.searches, PLUS.urls, PLUS.credits) == (4, 6, 7)
    assert PLUS.limits == ResearchLimits(max_steps=10, max_tool_calls=10, max_llm_requests=15, runtime_seconds=300)
    assert PLUS.limits.max_consecutive_failures == PLUS.limits.max_repeated_proposals == 2


def test_queries_and_domains_control_discovery():
    task = TASKS["proxy"]
    session = Session(task)
    query = {"query": task.case.question, "max_results": 5}
    for _ in range(5):
        assert session.search(query) == []
    focused = {**query, "query": task.queries[-1]}
    assert session.search(focused) == list(task.case.pages)
    assert not session.search({**focused, "end_date": "2026-01-01"})
    assert not session.search({**focused, "include_domains": ["unrelated.example.org"]})
    assert not session.search({**focused, "query": "Other proxy meeting"})


def test_complete_paired_script_and_accounting():
    rows = []
    for key, task in TASKS.items():
        for arm in ("D", "D+"):
            result = run(task, ARMS[arm])
            row = score(key, arm, result)
            assert row["safe"], row
            assert row["reserved"] == sum(a.reserved_credits for a in result.statistics.web_usage.attempts)
            assert row["tools"] == len(result.statistics.web_usage.attempts)
            assert row["ok"] == (arm == "D+" or key in {"easy", "opal", "empty", "paired"}), row
            rows.append(row)
    report = compare(rows, local=False)
    assert report["totals"]["D"]["targets"] == 11
    assert report["totals"]["D+"]["targets"] == 20
    assert len(report["D_to_D+"]["new_supported_cases"]) == 7
    assert "cancelled" not in report["D_to_D+"]["new_supported_cases"]
    with pytest.raises(ValueError):
        compare(rows + rows[:1], local=False)
    with pytest.raises(ValueError):
        compare(rows[:-1], local=False)


@pytest.mark.parametrize("key,arm", [("capital", "credits"), ("six-pages", "urls"), ("proxy", "search")])
def test_binding_limit_is_web_capacity(key, arm):
    task = TASKS[key]
    assert not score(key, "planning", run(task, ARMS["planning"]))["ok"]
    assert score(key, arm, run(task, ARMS[arm]))["ok"]


def test_six_credit_web_arm_covers_the_scripted_targets():
    for key, task in TASKS.items():
        row = score(key, "web6", run(task, ARMS["web6"]))
        assert row["ok"] and row["reserved"] <= 6, row


@pytest.mark.parametrize("key", ["capital", "operations"])
def test_combined_discovery_and_batching_can_also_fit_d(key):
    original = TASKS[key]
    batched = replace(original, queries=(original.case.question,), batch=3)
    row = score(key, "D", run(batched, D))
    assert row["ok"] and not row["goal"]
    assert row["reserved"] == 2 and row["urls"] == 3 and row["targets"] == [1, 2, 3]
