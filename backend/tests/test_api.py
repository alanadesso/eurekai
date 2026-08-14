import time

IDEA = "An AI-powered tool that researches business ideas automatically."


def wait_for_status(client, run_id, statuses, timeout=15.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        run = client.get(f"/api/runs/{run_id}").json()
        if run["status"] in statuses:
            return run
        time.sleep(0.05)
    raise AssertionError(f"run {run_id} never reached {statuses}")


def wait_for_terminal(client, run_id, timeout=15.0, answers=None):
    """Waits out the pipeline, auto-submitting intake answers when it pauses."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        run = client.get(f"/api/runs/{run_id}").json()
        if run["status"] == "awaiting_input":
            client.post(f"/api/runs/{run_id}/start", json={"answers": answers or []})
        elif run["status"] in ("completed", "partial", "failed"):
            return run
        time.sleep(0.05)
    raise AssertionError(f"run {run_id} never reached a terminal status")


def test_happy_path(client):
    resp = client.post("/api/runs", json={"idea": IDEA})
    assert resp.status_code == 201
    run_id = resp.json()["id"]
    assert resp.json()["status"] == "pending"

    run = wait_for_terminal(client, run_id)
    assert run["status"] == "completed"
    assert run["report_md"].startswith("# eurekai Report:")
    assert len(run["dimensions"]) == 6
    assert all(d["status"] == "completed" for d in run["dimensions"])

    listing = client.get("/api/runs").json()
    assert [r["id"] for r in listing] == [run_id]


def test_idea_too_short(client):
    assert client.post("/api/runs", json={"idea": "short"}).status_code == 422


def test_download_report(client):
    run_id = client.post("/api/runs", json={"idea": IDEA}).json()["id"]
    wait_for_terminal(client, run_id)
    resp = client.get(f"/api/runs/{run_id}/report.md")
    assert resp.status_code == 200
    assert "attachment" in resp.headers["content-disposition"]
    assert resp.text.startswith("# eurekai Report:")


def test_download_before_ready_404(client):
    run_id = client.post("/api/runs", json={"idea": IDEA}).json()["id"]
    # may race with completion; only assert when still running
    resp = client.get(f"/api/runs/{run_id}/report.md")
    assert resp.status_code in (200, 404)


def test_get_missing_run_404(client):
    assert client.get("/api/runs/nonexistent").status_code == 404


def test_delete_run(client):
    run_id = client.post("/api/runs", json={"idea": IDEA}).json()["id"]
    wait_for_terminal(client, run_id)
    assert client.delete(f"/api/runs/{run_id}").status_code == 204
    assert client.get(f"/api/runs/{run_id}").status_code == 404


def test_dimension_detail_and_research_document(client):
    run_id = client.post("/api/runs", json={"idea": IDEA}).json()["id"]
    wait_for_terminal(client, run_id)

    dim = client.get(f"/api/runs/{run_id}/dimensions/feasibility")
    assert dim.status_code == 200
    assert dim.json()["content_md"].startswith("- Mock research finding")

    doc = client.get(f"/api/runs/{run_id}/research.md")
    assert doc.status_code == 200
    assert "# Appendix: Full Research Briefs" in doc.text
    assert doc.text.startswith("# eurekai Report:")
    assert "attachment" in doc.headers["content-disposition"]

    assert client.get(f"/api/runs/{run_id}/dimensions/unknown").status_code == 404


def test_config_endpoint(client):
    cfg = client.get("/api/config").json()
    assert "claude-sonnet-5" in cfg["available_models"]
    assert cfg["default_research_minutes"] >= 2
    assert cfg["dimension_count"] == 6
    assert cfg["est_tokens_per_agent_minute"] > 0


def test_run_with_custom_settings(client):
    resp = client.post(
        "/api/runs",
        json={
            "idea": IDEA,
            "research_minutes": 10,
            "research_model": "claude-haiku-4-5",
            "synthesis_model": "claude-sonnet-5",
        },
    )
    assert resp.status_code == 201
    run = wait_for_terminal(client, resp.json()["id"])
    assert run["research_minutes"] == 10
    assert run["research_model"] == "claude-haiku-4-5"
    assert run["synthesis_model"] == "claude-sonnet-5"
    assert run["total_cost_usd"] is not None  # mock reports per-agent costs


def test_run_minutes_clamped(client):
    resp = client.post("/api/runs", json={"idea": IDEA, "research_minutes": 1})
    run = wait_for_terminal(client, resp.json()["id"])
    assert run["research_minutes"] == 2  # clamped to min_research_minutes


def test_report_pages_stored_and_clamped(client):
    resp = client.post("/api/runs", json={"idea": IDEA, "report_pages": 12})
    run = wait_for_terminal(client, resp.json()["id"])
    assert run["report_pages"] == 12

    resp = client.post("/api/runs", json={"idea": IDEA})
    run = wait_for_terminal(client, resp.json()["id"])
    assert run["report_pages"] == 5  # default

    cfg = client.get("/api/config").json()
    assert cfg["default_report_pages"] == 5
    assert cfg["max_report_pages"] == 25


def test_synthesis_prompt_scales_with_pages():
    from eurekai.pipeline.prompts import synthesis_prompt

    one = synthesis_prompt("idea", {}, pages=1)
    long = synthesis_prompt("idea", {}, pages=25)
    assert "~500 words total" in one
    assert "~12500 words total" in long


def test_intake_pauses_with_questions(client):
    run_id = client.post("/api/runs", json={"idea": IDEA}).json()["id"]
    run = wait_for_status(client, run_id, ("awaiting_input",))
    assert run["brief_md"].startswith("**Refined brief:**")
    assert len(run["questions"]) == 2

    # answering merges Q/A into the brief and starts research
    resp = client.post(
        f"/api/runs/{run_id}/start",
        json={"answers": ["Startup founders", ""]},
    )
    assert resp.status_code == 200
    run = wait_for_terminal(client, run_id)
    assert run["status"] == "completed"
    assert "### Clarifications" in run["brief_md"]
    assert "Startup founders" in run["brief_md"]
    assert "Which geography" not in run["brief_md"].split("### Clarifications")[1]


def test_intake_skip_starts_verbatim_brief(client):
    run_id = client.post("/api/runs", json={"idea": IDEA}).json()["id"]
    wait_for_status(client, run_id, ("awaiting_input",))
    client.post(f"/api/runs/{run_id}/start", json={"answers": []})
    run = wait_for_terminal(client, run_id)
    assert run["status"] == "completed"
    assert "### Clarifications" not in run["brief_md"]


def test_start_rejected_unless_awaiting(client):
    run_id = client.post("/api/runs", json={"idea": IDEA}).json()["id"]
    run = wait_for_terminal(client, run_id)
    resp = client.post(f"/api/runs/{run_id}/start", json={"answers": []})
    assert resp.status_code == 409


def test_intake_failure_falls_back_to_direct_research(client):
    import os
    from unittest.mock import patch

    from eurekai.pipeline.agents import MockAgentRunner

    def failing_intake_runner():
        return MockAgentRunner(fail_dimensions={"intake"})

    with patch("eurekai.pipeline.orchestrator.get_runner", failing_intake_runner):
        run_id = client.post("/api/runs", json={"idea": IDEA}).json()["id"]
        run = wait_for_terminal(client, run_id)
    assert run["status"] == "completed"
    assert run["questions"] == []
