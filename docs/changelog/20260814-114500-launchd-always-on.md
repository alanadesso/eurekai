# 20260814-114500 — Always-on services via launchd

- **Branch:** main
- **Since commit:** 74be1d7 Initial eurekai: multi-agent deep-research tool for business ideas
- **Generated:** 20260814-114500 UTC by /documentation-md-writer

## What changed
- Added `scripts/run-backend.sh` and `scripts/run-frontend.sh` (zsh, explicit PATH incl.
  the claude CLI, exec uvicorn :8050 / next start :3050; frontend builds if .next missing).
- Two launchd agents (`com.alankohler.eurekai-{backend,frontend}`, KeepAlive + RunAtLoad,
  logs to `logs/`) keep http://eurekai.localhost available at login — same pattern as
  pssa/toolmonitor. Plists live in ~/Library/LaunchAgents (machine-local, not in repo).
- Project moved from ~/Documents/claude_projects/eurekai to ~/claude_projects/eurekai
  (launchd cannot read ~/Documents due to macOS TCC); symlink left at the old path.
- `.gitignore`: added `logs/`.

## Files touched
scripts/run-backend.sh, scripts/run-frontend.sh, .gitignore

## Docs updated
None needed — README/CLAUDE.md unaffected by service wiring (paths in CLAUDE.md remain
valid via the symlink).
