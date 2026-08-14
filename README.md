# eurekai

AI-powered deep research for business ideas. Input an idea, answer a couple of
clarifying questions, and six parallel Claude agents research feasibility,
competitors, market, technical challenges, revenue potential, and business model
on the live web — condensed by a synthesis agent into a tunable 1–25-page report.

- UI: `http://eurekai.localhost` (Caddy → Next.js :3050, API rewrite → FastAPI :8050)
- How it works: `http://eurekai.localhost/how-it-works`
- Runs on the local Claude subscription via the Claude Agent SDK — no API key.
