import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from eurekai.db import Base

RUN_STATUSES = (
    "pending", "clarifying", "awaiting_input",
    "researching", "synthesizing", "completed", "partial", "failed",
)
DIMENSION_STATUSES = ("pending", "running", "completed", "failed", "timeout")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid() -> str:
    return str(uuid.uuid4())


class ResearchRun(Base):
    __tablename__ = "research_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    idea: Mapped[str] = mapped_column(Text)
    brief_md: Mapped[str | None] = mapped_column(Text, nullable=True)  # enriched research brief
    questions_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    answers_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="pending")
    report_md: Mapped[str | None] = mapped_column(Text, nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    research_model: Mapped[str] = mapped_column(String(64), default="")
    synthesis_model: Mapped[str] = mapped_column(String(64), default="")
    research_minutes: Mapped[int] = mapped_column(default=5)
    report_pages: Mapped[int] = mapped_column(default=5)
    total_cost_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    dimensions: Mapped[list["DimensionResult"]] = relationship(
        back_populates="run", cascade="all, delete-orphan", order_by="DimensionResult.dimension"
    )


class DimensionResult(Base):
    __tablename__ = "dimension_results"
    __table_args__ = (UniqueConstraint("run_id", "dimension"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    run_id: Mapped[str] = mapped_column(ForeignKey("research_runs.id", ondelete="CASCADE"))
    dimension: Mapped[str] = mapped_column(String(32))
    status: Mapped[str] = mapped_column(String(20), default="pending")
    content_md: Mapped[str | None] = mapped_column(Text, nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    cost_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    run: Mapped[ResearchRun] = relationship(back_populates="dimensions")
