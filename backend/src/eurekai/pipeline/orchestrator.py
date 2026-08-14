import asyncio
import json
import logging
from datetime import datetime, timezone

from eurekai.db import SessionLocal
from eurekai.models import DimensionResult, ResearchRun
from eurekai.pipeline.agents import (
    INTAKE_TIMEOUT_S,
    SYNTHESIS_TIMEOUT_S,
    AgentRunner,
    ResearchConfig,
    get_runner,
)
from eurekai.pipeline.dimensions import DIMENSIONS, DIMENSIONS_BY_KEY, Dimension

logger = logging.getLogger(__name__)

# Keeps strong refs so tasks aren't GC'd; also blocks double-starting a run.
ACTIVE_TASKS: dict[str, asyncio.Task] = {}


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _update_dimension(run_id: str, key: str, **fields) -> None:
    with SessionLocal() as session:
        row = (
            session.query(DimensionResult)
            .filter_by(run_id=run_id, dimension=key)
            .one()
        )
        for name, value in fields.items():
            setattr(row, name, value)
        session.commit()


def _update_run(run_id: str, **fields) -> None:
    with SessionLocal() as session:
        run = session.get(ResearchRun, run_id)
        for name, value in fields.items():
            setattr(run, name, value)
        session.commit()


def _load_run(run_id: str) -> tuple[str, dict[str, str | None], ResearchConfig]:
    """Returns (research brief, {dimension_key: content_md or None}, per-run config)."""
    with SessionLocal() as session:
        run = session.get(ResearchRun, run_id)
        brief = run.brief_md or run.idea
        sections = {
            d.dimension: (d.content_md if d.status == "completed" else None)
            for d in run.dimensions
        }
        cfg = ResearchConfig(
            research_model=run.research_model,
            synthesis_model=run.synthesis_model,
            minutes=run.research_minutes,
            report_pages=run.report_pages,
        )
        return brief, sections, cfg


def _sum_costs(run_id: str, synthesis_cost: float | None) -> float | None:
    with SessionLocal() as session:
        dim_costs = [
            d.cost_usd
            for d in session.query(DimensionResult).filter_by(run_id=run_id)
            if d.cost_usd is not None
        ]
    costs = dim_costs + ([synthesis_cost] if synthesis_cost is not None else [])
    return round(sum(costs), 4) if costs else None


async def _run_one_dimension(runner: AgentRunner, run_id: str, idea: str,
                             dimension: Dimension, cfg: ResearchConfig) -> None:
    _update_dimension(run_id, dimension.key, status="running", started_at=_utcnow(), error=None)
    try:
        result = await asyncio.wait_for(
            runner.run_research(idea, dimension, cfg), timeout=cfg.timeout_s
        )
        if result.is_error:
            _update_dimension(
                run_id, dimension.key, status="failed",
                error=result.error or "unknown agent error", finished_at=_utcnow(),
                cost_usd=result.cost_usd,
            )
        else:
            _update_dimension(
                run_id, dimension.key, status="completed",
                content_md=result.text, finished_at=_utcnow(),
                cost_usd=result.cost_usd,
            )
    except asyncio.TimeoutError:
        _update_dimension(
            run_id, dimension.key, status="timeout",
            error=f"timed out after {cfg.timeout_s}s "
                  f"({cfg.minutes} min budget + grace)", finished_at=_utcnow(),
        )
    except Exception as exc:  # noqa: BLE001 — one crash must never kill sibling agents
        logger.exception("dimension %s crashed", dimension.key)
        _update_dimension(
            run_id, dimension.key, status="failed", error=str(exc), finished_at=_utcnow(),
        )


async def _synthesize(runner: AgentRunner, run_id: str) -> None:
    idea, sections, cfg = _load_run(run_id)
    completed = {k: v for k, v in sections.items() if v}
    if not completed:
        _update_run(run_id, status="failed", error="all research dimensions failed",
                    completed_at=_utcnow(), total_cost_usd=_sum_costs(run_id, None))
        return
    _update_run(run_id, status="synthesizing")
    try:
        result = await asyncio.wait_for(
            runner.run_synthesis(idea, sections, cfg), timeout=SYNTHESIS_TIMEOUT_S
        )
    except asyncio.TimeoutError:
        _update_run(run_id, status="partial", error="synthesis timed out",
                    completed_at=_utcnow(), total_cost_usd=_sum_costs(run_id, None))
        return
    except Exception as exc:  # noqa: BLE001
        logger.exception("synthesis crashed")
        _update_run(run_id, status="partial", error=f"synthesis crashed: {exc}",
                    completed_at=_utcnow(), total_cost_usd=_sum_costs(run_id, None))
        return
    if result.is_error:
        _update_run(run_id, status="partial", error=result.error, completed_at=_utcnow(),
                    total_cost_usd=_sum_costs(run_id, result.cost_usd))
        return
    status = "completed" if len(completed) == len(DIMENSIONS) else "partial"
    _update_run(run_id, status=status, report_md=result.text, error=None,
                completed_at=_utcnow(),
                total_cost_usd=_sum_costs(run_id, result.cost_usd))


async def run_intake_stage(run_id: str) -> None:
    """Reformulate the idea and generate clarifying questions, then pause for input.

    On intake failure the run degrades gracefully: research starts directly on the
    verbatim idea instead of blocking the user.
    """
    runner = get_runner()
    fallback = False
    try:
        _update_run(run_id, status="clarifying")
        with SessionLocal() as session:
            idea = session.get(ResearchRun, run_id).idea
        try:
            intake = await asyncio.wait_for(runner.run_intake(idea), timeout=INTAKE_TIMEOUT_S)
        except (asyncio.TimeoutError, Exception) as exc:  # noqa: BLE001
            logger.warning("intake failed (%s) — starting research on verbatim idea", exc)
            intake = None
        if intake is None or intake.is_error:
            if intake is not None:
                logger.warning("intake error: %s", intake.error)
            fallback = True
        else:
            _update_run(
                run_id,
                brief_md=intake.brief_md,
                questions_json=json.dumps(intake.questions),
                status="awaiting_input",
            )
    finally:
        ACTIVE_TASKS.pop(run_id, None)
    if fallback:
        start_task(run_id, run_pipeline(run_id))


def apply_answers(run_id: str, answers: list[str]) -> None:
    """Merges the user's answers into the research brief (call before run_pipeline)."""
    with SessionLocal() as session:
        run = session.get(ResearchRun, run_id)
        questions = json.loads(run.questions_json or "[]")
        qa_pairs = [
            (q, a.strip())
            for q, a in zip(questions, answers)
            if a and a.strip()
        ]
        run.answers_json = json.dumps(answers)
        if qa_pairs:
            clarifications = "\n".join(f"- **{q}** {a}" for q, a in qa_pairs)
            run.brief_md = f"{run.brief_md}\n\n### Clarifications\n{clarifications}"
        session.commit()


async def run_pipeline(run_id: str) -> None:
    runner = get_runner()
    try:
        _update_run(run_id, status="researching")
        idea, _, cfg = _load_run(run_id)
        await asyncio.gather(
            *[_run_one_dimension(runner, run_id, idea, dim, cfg) for dim in DIMENSIONS],
            return_exceptions=True,
        )
        await _synthesize(runner, run_id)
    finally:
        ACTIVE_TASKS.pop(run_id, None)


async def retry_dimension(run_id: str, dimension_key: str) -> None:
    """Re-run one failed dimension, then re-synthesize over all completed briefs."""
    runner = get_runner()
    try:
        _update_run(run_id, status="researching")
        idea, _, cfg = _load_run(run_id)
        await _run_one_dimension(
            runner, run_id, idea, DIMENSIONS_BY_KEY[dimension_key], cfg
        )
        await _synthesize(runner, run_id)
    finally:
        ACTIVE_TASKS.pop(run_id, None)


def start_task(run_id: str, coro) -> bool:
    """Registers and starts a pipeline task. Returns False if the run is already active."""
    if run_id in ACTIVE_TASKS:
        return False
    ACTIVE_TASKS[run_id] = asyncio.get_running_loop().create_task(coro)
    return True
