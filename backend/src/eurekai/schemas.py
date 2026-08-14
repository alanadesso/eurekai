from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CreateRunRequest(BaseModel):
    idea: str = Field(min_length=10, max_length=5000)
    research_minutes: int | None = Field(default=None, ge=1, le=60)
    report_pages: int | None = Field(default=None, ge=1, le=25)
    research_model: str | None = Field(default=None, max_length=64)
    synthesis_model: str | None = Field(default=None, max_length=64)


class AppConfig(BaseModel):
    available_models: list[str]
    default_research_model: str
    default_synthesis_model: str
    default_research_minutes: int
    min_research_minutes: int
    max_research_minutes: int
    default_report_pages: int
    min_report_pages: int
    max_report_pages: int
    est_tokens_per_agent_minute: int
    est_synthesis_tokens: int
    dimension_count: int


class DimensionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    dimension: str
    status: str
    error: str | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None


class DimensionDetail(DimensionOut):
    content_md: str | None = None


class RunSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    idea: str
    status: str
    is_demo: bool
    created_at: datetime
    completed_at: datetime | None = None


class SubmitAnswersRequest(BaseModel):
    # One entry per question, same order; empty strings = unanswered. [] = skip all.
    answers: list[str] = Field(default_factory=list, max_length=8)


class RunDetail(RunSummary):
    error: str | None = None
    brief_md: str | None = None
    questions: list[str] = []
    answers: list[str] | None = None
    report_md: str | None = None
    research_model: str
    synthesis_model: str
    research_minutes: int
    report_pages: int
    total_cost_usd: float | None = None
    dimensions: list[DimensionOut] = []
