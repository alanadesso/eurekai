# CLAUDE.md

This file provides guidance to Claude Code when working with code in this repository.

## What this project is

**eurekai** — AI-powered idea and research discovery assistant.

## Layout

- `backend/` — FastAPI + SQLAlchemy (uv project, `src/eurekai/`): research pipeline in
  `pipeline/` (intake → 6 parallel research agents → synthesis), API in `api/routes.py`,
  tests in `tests/` (`uv run pytest`, all agents mocked).
- `frontend/` — Next.js app router: idea form with tunables, run page with clarify step,
  progress, report + full-research views, `/how-it-works` documentation page.
- `seed/demo.json` — committed demo fixture (fictional "fridge recipe maker" content,
  clearly labeled); auto-seeds an empty DB. Demos never trigger LLM calls.
- Run locally: backend `uv run uvicorn eurekai.main:app --port 8050` (from `backend/`),
  frontend `npm run dev` (port 3050), both behind `http://eurekai.localhost`.

## LLM exception (deliberate deviation from the ai-hub rule)

This project's agents run on the **Claude Agent SDK** (`claude-agent-sdk`), which drives
the locally installed, logged-in `claude` CLI → **user's Claude subscription, no API
key**. Reason: deep research needs live WebSearch/WebFetch and Claude models; AI Hub
offers neither. Consequences: works only where the CLI is logged in; an Azure deploy
would need an `ANTHROPIC_API_KEY` swap in `pipeline/agents.py`. Set `EUREKAI_MOCK_AGENTS=1`
during development — never test against the real pipeline when mocks suffice.

## Working conventions

- **Backend**: Python in `backend/`, dependencies managed with **uv** (bootstrap with `uv init --package` inside `backend/`, giving a `src/eurekai/` layout), FastAPI for APIs; tests in `backend/tests/` (`uv run pytest`).
- **Database**: SQLAlchemy, **Postgres by default from day one** — `DATABASE_URL` from `.env`, on this machine pointing at the native Postgres.app (`createdb eurekai`, no Docker needed); hosted deploys need Postgres anyway (ephemeral disk on Container Apps). SQLite fallback with a logged warning when `DATABASE_URL` is unset — acceptable only for throwaway tools that will never be deployed.
- **Frontend**: Next.js / React in `frontend/`. Stack, styling, and layout come from the **`adesso-custom-frontend` skill** — always invoke it for UI work (including the initial app creation); never restate or fork its conventions here. Dev ports: frontend :3050, backend :8050, reached via **`http://eurekai.localhost`** (Caddy gateway, `/opt/homebrew/etc/Caddyfile`) — use that URL in docs, links, and browser tests, not raw ports.
- **LLM calls**: only via the **`ai-hub` skill** (Adesso AI Hub through the LangChain wrapper) — never call other LLM providers directly. Default model: `deepseek-v4-flash-sovereign` (`AIHUB_MODEL` in `.env`). When tracing/observability is needed, use the **`langfuse` skill**.
- **Demo data (LLM cost saver)**: any feature involving LLM calls gets a seed path — run the expensive pipeline once for real, persist the outputs as committed fixtures under `seed/` (e.g. `seed/demo.json`), then load them via auto-seed on an empty DB and/or a "Load demo data" button in the UI. Demos and repeat dev runs must never re-trigger paid LLM calls. Plan this into every feature; generate the fixtures on the first real run.
- **Networking/exposure**: any endpoint that gets IP protection whitelists the adesso egress IPs via the **`adesso-ip` skill** — never hand-maintain IP lists here.
- **Hosting**: on demand only, via the **`adesso-azure-sandbox-deploy` skill** (shared ACR + own project resource group, scale-to-zero). No infra files in this repo until a deploy is requested.
- **Secrets**: everything in `.env` (gitignored); `.env.example` documents the expected names. Never commit tokens or put them in `git config`/remote URLs.
- **GitLab**: for every push/fetch requiring auth, use the `GITLAB_TOKEN` from `.env` via a one-off URL — `TOKEN=$(grep '^GITLAB_TOKEN=' .env | cut -d= -f2-) && git push "https://oauth2:${TOKEN}@<gitlab-host>/<group>/eurekai.git" main` — masking the token in any printed output (`sed "s/${TOKEN}/***/g"`).
- **Commits**: run the **`documentation-md-writer` skill** before every commit — `docs/changelog/` exists from day one, so the commit-gate hook blocks any commit without a staged changelog. Stage the changelog in its own Bash call before the `git commit` call.
- **Language**: code, comments, and internal notes in English; stakeholder-facing deliverables in the project's stakeholder language.
