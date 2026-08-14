"""One cheap real Sonnet call verifying: subscription auth, WebSearch enablement, effort.

Run from backend/:  uv run python scripts/smoke_agent_sdk.py
"""

import anyio
from claude_agent_sdk import ClaudeAgentOptions, ResultMessage, query


async def main() -> None:
    options = ClaudeAgentOptions(
        model="claude-sonnet-5",
        effort="low",
        system_prompt="Answer in one short sentence.",
        allowed_tools=["WebSearch"],
        disallowed_tools=["Bash", "Read", "Write", "Edit", "Glob", "Grep", "Task", "Skill"],
        permission_mode="bypassPermissions",
        max_turns=5,
        setting_sources=[],
        env={"ANTHROPIC_API_KEY": ""},
    )
    prompt = (
        "Use WebSearch once to find the current stable major version of PostgreSQL, "
        "then answer with just that version number and the source domain."
    )
    async for message in query(prompt=prompt, options=options):
        if isinstance(message, ResultMessage):
            print("subtype:      ", message.subtype)
            print("is_error:     ", message.is_error)
            print("cost_usd:     ", message.total_cost_usd)
            print("result:       ", (message.result or "")[:300])


anyio.run(main)
