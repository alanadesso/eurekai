import asyncio
import tempfile
from dataclasses import dataclass
from typing import Protocol

from eurekai.config import settings
from eurekai.pipeline.dimensions import Dimension
from eurekai.pipeline.prompts import (
    INTAKE_SYSTEM_PROMPT,
    RESEARCH_SYSTEM_PROMPT,
    SYNTHESIS_SYSTEM_PROMPT,
    intake_prompt,
    research_prompt,
    synthesis_prompt,
)


@dataclass
class AgentResult:
    text: str
    is_error: bool
    error: str | None = None
    cost_usd: float | None = None


SYNTHESIS_TIMEOUT_S = 900
INTAKE_TIMEOUT_S = 180


@dataclass
class IntakeResult:
    brief_md: str
    questions: list[str]
    is_error: bool = False
    error: str | None = None


def parse_intake_json(text: str) -> IntakeResult:
    """Parses the intake agent's JSON (tolerating stray code fences)."""
    import json

    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        cleaned = cleaned.removeprefix("json").strip()
    try:
        data = json.loads(cleaned)
        questions = [str(q) for q in data.get("questions", [])][:4]
        brief = str(data.get("brief_md", "")).strip()
        if not brief:
            raise ValueError("empty brief_md")
        return IntakeResult(brief_md=brief, questions=questions)
    except (ValueError, TypeError) as exc:
        return IntakeResult(brief_md="", questions=[], is_error=True,
                            error=f"could not parse intake output: {exc}")


@dataclass(frozen=True)
class ResearchConfig:
    """Per-run knobs, derived from the user's research-time budget."""

    research_model: str
    synthesis_model: str
    minutes: int
    report_pages: int = 5

    @property
    def effort(self) -> str:
        return "high" if self.minutes <= 5 else "xhigh"

    @property
    def max_turns(self) -> int:
        return max(12, min(60, self.minutes * 4))

    @property
    def min_searches(self) -> int:
        return max(3, min(12, self.minutes * 2))

    @property
    def timeout_s(self) -> int:
        # Stated budget plus grace so near-finished agents aren't killed mid-write.
        return self.minutes * 60 + 120


class AgentRunner(Protocol):
    async def run_intake(self, idea: str) -> IntakeResult: ...

    async def run_research(
        self, idea: str, dimension: Dimension, cfg: ResearchConfig
    ) -> AgentResult: ...

    async def run_synthesis(
        self, idea: str, sections: dict[str, str | None], cfg: ResearchConfig
    ) -> AgentResult: ...


class ClaudeAgentRunner:
    """Runs agents through the Claude Agent SDK (subscription-authed local claude CLI)."""

    def __init__(self) -> None:
        self._scratch = tempfile.mkdtemp(prefix="eurekai-agents-")

    async def _run(self, prompt: str, *, model: str, effort: str, system_prompt: str,
                   allowed_tools: list[str], max_turns: int) -> AgentResult:
        from claude_agent_sdk import ClaudeAgentOptions, ResultMessage, query

        options = ClaudeAgentOptions(
            model=model,
            effort=effort,
            system_prompt=system_prompt,
            allowed_tools=allowed_tools,
            disallowed_tools=["Bash", "Read", "Write", "Edit", "Glob", "Grep", "Task", "Skill"],
            permission_mode="bypassPermissions",
            max_turns=max_turns,
            setting_sources=[],
            env={"ANTHROPIC_API_KEY": ""},  # force subscription auth via CLI login
            cwd=self._scratch,
        )
        result = AgentResult(text="", is_error=True, error="no ResultMessage received")
        async for message in query(prompt=prompt, options=options):
            if isinstance(message, ResultMessage):
                text = message.result or ""
                result = AgentResult(
                    text=text,
                    is_error=message.is_error,
                    error=text if message.is_error else None,
                    cost_usd=message.total_cost_usd,
                )
        return result

    async def run_intake(self, idea: str) -> IntakeResult:
        result = await self._run(
            intake_prompt(idea),
            model=settings.intake_model,
            effort="low",
            system_prompt=INTAKE_SYSTEM_PROMPT,
            allowed_tools=[],
            max_turns=1,
        )
        if result.is_error:
            return IntakeResult(brief_md="", questions=[], is_error=True, error=result.error)
        return parse_intake_json(result.text)

    async def run_research(
        self, idea: str, dimension: Dimension, cfg: ResearchConfig
    ) -> AgentResult:
        return await self._run(
            research_prompt(idea, dimension, cfg.minutes, cfg.min_searches),
            model=cfg.research_model,
            effort=cfg.effort,
            system_prompt=RESEARCH_SYSTEM_PROMPT,
            allowed_tools=["WebSearch", "WebFetch"],
            max_turns=cfg.max_turns,
        )

    async def run_synthesis(
        self, idea: str, sections: dict[str, str | None], cfg: ResearchConfig
    ) -> AgentResult:
        return await self._run(
            synthesis_prompt(idea, sections, cfg.report_pages),
            model=cfg.synthesis_model,
            effort=settings.synthesis_effort,
            system_prompt=SYNTHESIS_SYSTEM_PROMPT,
            allowed_tools=[],
            max_turns=1,
        )


class MockAgentRunner:
    """Zero-cost stand-in: canned markdown after a short delay, with failure injection."""

    def __init__(self, fail_dimensions: set[str] | None = None, delay_s: float = 0.05) -> None:
        fail_env = {k.strip() for k in settings.eurekai_mock_fail.split(",") if k.strip()}
        self.fail_dimensions = fail_dimensions if fail_dimensions is not None else fail_env
        self.delay_s = delay_s

    async def run_intake(self, idea: str) -> IntakeResult:
        await asyncio.sleep(self.delay_s)
        if "intake" in self.fail_dimensions:
            return IntakeResult(brief_md="", questions=[], is_error=True,
                                error="mock intake failure")
        return IntakeResult(
            brief_md=f"**Refined brief:** {idea}",
            questions=["Who is the target customer?", "Which geography first?"],
        )

    async def run_research(
        self, idea: str, dimension: Dimension, cfg: ResearchConfig
    ) -> AgentResult:
        await asyncio.sleep(self.delay_s)
        if dimension.key in self.fail_dimensions:
            return AgentResult(text="", is_error=True, error=f"mock failure for {dimension.key}")
        return AgentResult(
            text=(
                f"- Mock research finding for **{dimension.label}** on idea: {idea[:60]}\n"
                f"- Budget: {cfg.minutes} min, model {cfg.research_model}\n"
                f"- Another bullet with a source [example.com](https://example.com)\n"
                f"#### Sources\n- [example.com](https://example.com)"
            ),
            is_error=False,
            cost_usd=0.01,
        )

    async def run_synthesis(
        self, idea: str, sections: dict[str, str | None], cfg: ResearchConfig
    ) -> AgentResult:
        await asyncio.sleep(self.delay_s)
        missing = [k for k, v in sections.items() if not v]
        note = f"\n\n> Missing briefs: {', '.join(missing)}" if missing else ""
        return AgentResult(
            text=(
                f"# eurekai Report: {idea[:40]}\n\n## Executive Summary\n- Mock verdict: pursue"
                f"{note}\n\n## Verdict\n| Dimension | Score |\n|---|---|\n| Overall | 7 |"
            ),
            is_error=False,
        )


def get_runner() -> AgentRunner:
    if settings.eurekai_mock_agents:
        return MockAgentRunner()
    return ClaudeAgentRunner()
