"""Demo-data seeding: load committed fixtures so demos never trigger LLM calls."""

import json
import logging
import sys
from datetime import datetime
from pathlib import Path

from eurekai.db import SessionLocal
from eurekai.models import DimensionResult, ResearchRun

logger = logging.getLogger(__name__)

SEED_FILE = Path(__file__).resolve().parents[3] / "seed" / "demo.json"


def _parse_dt(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


def load_demo_seed() -> str | None:
    """Idempotently load seed/demo.json. Returns the demo run id, or None if unavailable."""
    if not SEED_FILE.exists():
        logger.info("no seed file at %s — skipping demo seed", SEED_FILE)
        return None
    data = json.loads(SEED_FILE.read_text())
    run_data = data["run"]
    with SessionLocal() as session:
        if session.get(ResearchRun, run_data["id"]):
            return run_data["id"]
        run = ResearchRun(
            id=run_data["id"],
            idea=run_data["idea"],
            status=run_data["status"],
            report_md=run_data.get("report_md"),
            is_demo=True,
            research_model=run_data.get("research_model", ""),
            synthesis_model=run_data.get("synthesis_model", ""),
            research_minutes=run_data.get("research_minutes", 5),
            report_pages=run_data.get("report_pages", 5),
            total_cost_usd=run_data.get("total_cost_usd"),
            created_at=_parse_dt(run_data.get("created_at")),
            completed_at=_parse_dt(run_data.get("completed_at")),
        )
        session.add(run)
        for d in data["dimensions"]:
            session.add(
                DimensionResult(
                    run_id=run.id,
                    dimension=d["dimension"],
                    status=d["status"],
                    content_md=d.get("content_md"),
                    error=d.get("error"),
                    cost_usd=d.get("cost_usd"),
                    started_at=_parse_dt(d.get("started_at")),
                    finished_at=_parse_dt(d.get("finished_at")),
                )
            )
        session.commit()
        logger.info("seeded demo run %s", run.id)
        return run.id


def auto_seed_if_empty() -> None:
    with SessionLocal() as session:
        if session.query(ResearchRun.id).first() is not None:
            return
    load_demo_seed()


def dump_run(run_id: str, out_path: Path = SEED_FILE) -> None:
    """Serialize a run to the seed file (used once, after the first real run)."""
    with SessionLocal() as session:
        run = session.get(ResearchRun, run_id)
        if run is None:
            raise SystemExit(f"run {run_id} not found")
        payload = {
            "run": {
                "id": run.id,
                "idea": run.idea,
                "status": run.status,
                "report_md": run.report_md,
                "research_model": run.research_model,
                "synthesis_model": run.synthesis_model,
                "research_minutes": run.research_minutes,
                "report_pages": run.report_pages,
                "total_cost_usd": run.total_cost_usd,
                "created_at": run.created_at.isoformat() if run.created_at else None,
                "completed_at": run.completed_at.isoformat() if run.completed_at else None,
            },
            "dimensions": [
                {
                    "dimension": d.dimension,
                    "status": d.status,
                    "content_md": d.content_md,
                    "error": d.error,
                    "cost_usd": d.cost_usd,
                    "started_at": d.started_at.isoformat() if d.started_at else None,
                    "finished_at": d.finished_at.isoformat() if d.finished_at else None,
                }
                for d in run.dimensions
            ],
        }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False))
    print(f"dumped run {run_id} to {out_path}")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "dump":
        dump_run(sys.argv[2])
    else:
        print("usage: python -m eurekai.seeding dump <run_id>")
