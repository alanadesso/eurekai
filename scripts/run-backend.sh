#!/bin/zsh
# eurekai backend — run by launchd (com.alankohler.eurekai-backend)
# PATH must include uv and the claude CLI (agents shell out to it).
export PATH="/Users/alan.kohler/.local/bin:/opt/homebrew/bin:/usr/bin:/bin"
cd /Users/alan.kohler/claude_projects/eurekai/backend
exec uv run uvicorn eurekai.main:app --host 127.0.0.1 --port 8050
