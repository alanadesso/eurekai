from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# .env lives at the repo root; the backend runs from backend/
_REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(_REPO_ROOT / ".env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str | None = None
    eurekai_mock_agents: bool = False
    eurekai_mock_fail: str = ""  # comma-separated dimension keys the mock should fail
    research_model: str = "claude-sonnet-5"
    synthesis_model: str = "claude-opus-5"
    # Comma-separated; extend when new Claude models are deployed.
    available_models: str = "claude-sonnet-5,claude-opus-5,claude-haiku-4-5-20251001"
    # Fast model for the intake step (reformulate idea + clarifying questions).
    intake_model: str = "claude-haiku-4-5-20251001"
    synthesis_effort: str = "high"
    # Per-run research time budget (minutes); UI-tunable per run within [min, max].
    default_research_minutes: int = 5
    min_research_minutes: int = 2
    max_research_minutes: int = 30
    # Report length target in pages (~500 words/page); UI-tunable per run.
    default_report_pages: int = 5
    min_report_pages: int = 1
    max_report_pages: int = 25
    # Token-estimate heuristics surfaced to the UI (rough, for expectation-setting).
    est_tokens_per_agent_minute: int = 12000
    est_synthesis_tokens: int = 30000


settings = Settings()
