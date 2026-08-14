from fastapi import APIRouter, HTTPException
from fastapi.responses import PlainTextResponse

from eurekai.db import SessionLocal
from eurekai.models import DimensionResult, ResearchRun
from eurekai.pipeline import orchestrator
from eurekai.pipeline.dimensions import DIMENSION_KEYS, DIMENSIONS_BY_KEY
from eurekai.config import settings
import json

from eurekai.schemas import (
    AppConfig,
    CreateRunRequest,
    DimensionDetail,
    RunDetail,
    RunSummary,
    SubmitAnswersRequest,
)
from eurekai.seeding import load_demo_seed

router = APIRouter(prefix="/api")


@router.get("/config", response_model=AppConfig)
def get_config():
    return AppConfig(
        available_models=[m.strip() for m in settings.available_models.split(",") if m.strip()],
        default_research_model=settings.research_model,
        default_synthesis_model=settings.synthesis_model,
        default_research_minutes=settings.default_research_minutes,
        min_research_minutes=settings.min_research_minutes,
        max_research_minutes=settings.max_research_minutes,
        default_report_pages=settings.default_report_pages,
        min_report_pages=settings.min_report_pages,
        max_report_pages=settings.max_report_pages,
        est_tokens_per_agent_minute=settings.est_tokens_per_agent_minute,
        est_synthesis_tokens=settings.est_synthesis_tokens,
        dimension_count=len(DIMENSION_KEYS),
    )


@router.post("/runs", response_model=RunSummary, status_code=201)
async def create_run(body: CreateRunRequest):
    minutes = body.research_minutes or settings.default_research_minutes
    minutes = max(settings.min_research_minutes, min(settings.max_research_minutes, minutes))
    pages = body.report_pages or settings.default_report_pages
    pages = max(settings.min_report_pages, min(settings.max_report_pages, pages))
    with SessionLocal() as session:
        run = ResearchRun(
            idea=body.idea.strip(),
            status="pending",
            research_model=body.research_model or settings.research_model,
            synthesis_model=body.synthesis_model or settings.synthesis_model,
            research_minutes=minutes,
            report_pages=pages,
        )
        session.add(run)
        session.flush()
        for key in DIMENSION_KEYS:
            session.add(DimensionResult(run_id=run.id, dimension=key))
        session.commit()
        run_id = run.id
        summary = RunSummary.model_validate(run)
    orchestrator.start_task(run_id, orchestrator.run_intake_stage(run_id))
    return summary


def _run_detail(run: ResearchRun) -> RunDetail:
    detail = RunDetail.model_validate(run)
    detail.questions = json.loads(run.questions_json or "[]")
    detail.answers = json.loads(run.answers_json) if run.answers_json else None
    return detail


@router.post("/runs/{run_id}/start", response_model=RunDetail)
async def start_research(run_id: str, body: SubmitAnswersRequest):
    """Submit clarification answers (or [] to skip) and launch the research agents."""
    with SessionLocal() as session:
        run = session.get(ResearchRun, run_id)
        if run is None:
            raise HTTPException(404, "run not found")
        if run.status != "awaiting_input":
            raise HTTPException(409, f"run is not awaiting input (status: {run.status})")
    orchestrator.apply_answers(run_id, body.answers)
    if not orchestrator.start_task(run_id, orchestrator.run_pipeline(run_id)):
        raise HTTPException(409, "run is already active")
    with SessionLocal() as session:
        return _run_detail(session.get(ResearchRun, run_id))


@router.get("/runs", response_model=list[RunSummary])
def list_runs():
    with SessionLocal() as session:
        runs = session.query(ResearchRun).order_by(ResearchRun.created_at.desc()).all()
        return [RunSummary.model_validate(r) for r in runs]


@router.get("/runs/{run_id}", response_model=RunDetail)
def get_run(run_id: str):
    with SessionLocal() as session:
        run = session.get(ResearchRun, run_id)
        if run is None:
            raise HTTPException(404, "run not found")
        return _run_detail(run)


@router.get("/runs/{run_id}/report.md")
def download_report(run_id: str):
    with SessionLocal() as session:
        run = session.get(ResearchRun, run_id)
        if run is None:
            raise HTTPException(404, "run not found")
        if not run.report_md:
            raise HTTPException(404, "report not ready")
        return PlainTextResponse(
            run.report_md,
            media_type="text/markdown; charset=utf-8",
            headers={
                "Content-Disposition": f"attachment; filename=eurekai-report-{run_id}.md"
            },
        )


@router.get("/runs/{run_id}/dimensions/{dimension}", response_model=DimensionDetail)
def get_dimension(run_id: str, dimension: str):
    with SessionLocal() as session:
        row = (
            session.query(DimensionResult)
            .filter_by(run_id=run_id, dimension=dimension)
            .one_or_none()
        )
        if row is None:
            raise HTTPException(404, "dimension not found")
        return DimensionDetail.model_validate(row)


@router.get("/runs/{run_id}/research.md")
def download_research_document(run_id: str):
    """Full research document: synthesized report plus all research briefs as appendix."""
    with SessionLocal() as session:
        run = session.get(ResearchRun, run_id)
        if run is None:
            raise HTTPException(404, "run not found")
        briefs = [d for d in run.dimensions if d.content_md]
        if not run.report_md and not briefs:
            raise HTTPException(404, "no research content yet")
        parts = []
        if run.report_md:
            parts.append(run.report_md)
        parts.append("\n\n---\n\n# Appendix: Full Research Briefs\n")
        for d in run.dimensions:
            label = DIMENSIONS_BY_KEY[d.dimension].label
            parts.append(f"\n## {label}\n\n")
            parts.append(d.content_md or f"_MISSING — {d.status}: {d.error or 'no content'}_")
        return PlainTextResponse(
            "".join(parts),
            media_type="text/markdown; charset=utf-8",
            headers={
                "Content-Disposition": f"attachment; filename=eurekai-research-{run_id}.md"
            },
        )


@router.post("/runs/{run_id}/dimensions/{dimension}/retry", response_model=RunDetail)
async def retry_dimension(run_id: str, dimension: str):
    if dimension not in DIMENSION_KEYS:
        raise HTTPException(404, "unknown dimension")
    with SessionLocal() as session:
        run = session.get(ResearchRun, run_id)
        if run is None:
            raise HTTPException(404, "run not found")
        if run.is_demo:
            raise HTTPException(400, "demo runs cannot be retried")
        if run.status in ("pending", "clarifying", "awaiting_input",
                          "researching", "synthesizing"):
            raise HTTPException(409, "run is still in progress")
        row = next((d for d in run.dimensions if d.dimension == dimension), None)
        if row is None or row.status not in ("failed", "timeout"):
            raise HTTPException(400, "dimension is not in a retryable state")
    started = orchestrator.start_task(
        run_id, orchestrator.retry_dimension(run_id, dimension)
    )
    if not started:
        raise HTTPException(409, "run is already active")
    with SessionLocal() as session:
        return _run_detail(session.get(ResearchRun, run_id))


@router.delete("/runs/{run_id}", status_code=204)
def delete_run(run_id: str):
    if run_id in orchestrator.ACTIVE_TASKS:
        raise HTTPException(409, "run is still in progress")
    with SessionLocal() as session:
        run = session.get(ResearchRun, run_id)
        if run is None:
            raise HTTPException(404, "run not found")
        session.delete(run)
        session.commit()


@router.post("/seed/demo", response_model=RunSummary | None)
def seed_demo():
    run_id = load_demo_seed()
    if run_id is None:
        raise HTTPException(404, "no seed file available (seed/demo.json missing)")
    with SessionLocal() as session:
        return RunSummary.model_validate(session.get(ResearchRun, run_id))
