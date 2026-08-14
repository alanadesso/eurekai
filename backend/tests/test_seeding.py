import json
from unittest.mock import patch

from tests.test_api import IDEA, wait_for_terminal


def _make_seed(tmp_path):
    seed = {
        "run": {
            "id": "demo-run-0001",
            "idea": "Demo: " + IDEA,
            "status": "completed",
            "report_md": "# eurekai Report: Demo\n\n## Executive Summary\n- demo",
            "research_model": "claude-sonnet-5",
            "synthesis_model": "claude-opus-5",
            "created_at": "2026-08-14T10:00:00+00:00",
            "completed_at": "2026-08-14T10:20:00+00:00",
        },
        "dimensions": [
            {"dimension": key, "status": "completed", "content_md": f"- demo brief {key}"}
            for key in (
                "feasibility", "competitors", "market_state",
                "technical_challenges", "revenue_potential", "business_model",
            )
        ],
    }
    path = tmp_path / "demo.json"
    path.write_text(json.dumps(seed))
    return path


def test_seed_endpoint_idempotent(client, tmp_path):
    seed_path = _make_seed(tmp_path)
    with patch("eurekai.seeding.SEED_FILE", seed_path):
        first = client.post("/api/seed/demo")
        second = client.post("/api/seed/demo")
    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["id"] == second.json()["id"] == "demo-run-0001"
    assert first.json()["is_demo"] is True

    run = client.get("/api/runs/demo-run-0001").json()
    assert run["status"] == "completed"
    assert len(run["dimensions"]) == 6


def test_seed_endpoint_404_without_file(client, tmp_path):
    with patch("eurekai.seeding.SEED_FILE", tmp_path / "missing.json"):
        assert client.post("/api/seed/demo").status_code == 404


def test_demo_run_not_retryable(client, tmp_path):
    seed_path = _make_seed(tmp_path)
    with patch("eurekai.seeding.SEED_FILE", seed_path):
        client.post("/api/seed/demo")
    resp = client.post("/api/runs/demo-run-0001/dimensions/feasibility/retry")
    assert resp.status_code == 400
