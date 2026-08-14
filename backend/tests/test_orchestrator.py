from unittest.mock import patch

from eurekai.pipeline.agents import MockAgentRunner
from tests.test_api import IDEA, wait_for_terminal


def _failing_runner():
    return MockAgentRunner(fail_dimensions={"competitors"})


def test_partial_failure_produces_partial_report(client):
    with patch("eurekai.pipeline.orchestrator.get_runner", _failing_runner):
        run_id = client.post("/api/runs", json={"idea": IDEA}).json()["id"]
        run = wait_for_terminal(client, run_id)
    assert run["status"] == "partial"
    assert run["report_md"] is not None
    by_dim = {d["dimension"]: d for d in run["dimensions"]}
    assert by_dim["competitors"]["status"] == "failed"
    assert "mock failure" in by_dim["competitors"]["error"]
    assert by_dim["feasibility"]["status"] == "completed"


def test_retry_failed_dimension_completes_run(client):
    with patch("eurekai.pipeline.orchestrator.get_runner", _failing_runner):
        run_id = client.post("/api/runs", json={"idea": IDEA}).json()["id"]
        wait_for_terminal(client, run_id)

    # retry with a healthy runner
    resp = client.post(f"/api/runs/{run_id}/dimensions/competitors/retry")
    assert resp.status_code == 200
    run = wait_for_terminal(client, run_id)
    assert run["status"] == "completed"
    by_dim = {d["dimension"]: d for d in run["dimensions"]}
    assert by_dim["competitors"]["status"] == "completed"


def test_retry_rejects_completed_dimension(client):
    run_id = client.post("/api/runs", json={"idea": IDEA}).json()["id"]
    wait_for_terminal(client, run_id)
    resp = client.post(f"/api/runs/{run_id}/dimensions/feasibility/retry")
    assert resp.status_code == 400


def test_all_dimensions_failed_run_fails(client):
    def all_fail():
        return MockAgentRunner(
            fail_dimensions={
                "feasibility", "competitors", "market_state",
                "technical_challenges", "revenue_potential", "business_model",
            }
        )

    with patch("eurekai.pipeline.orchestrator.get_runner", all_fail):
        run_id = client.post("/api/runs", json={"idea": IDEA}).json()["id"]
        run = wait_for_terminal(client, run_id)
    assert run["status"] == "failed"
    assert run["report_md"] is None
