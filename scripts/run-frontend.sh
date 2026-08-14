#!/bin/zsh
# eurekai frontend — run by launchd (com.alankohler.eurekai-frontend)
export PATH="/opt/homebrew/bin:/usr/bin:/bin"
cd /Users/alan.kohler/claude_projects/eurekai/frontend
# Production server; build first if no build output exists yet.
[ -d .next ] || npm run build
exec npm run start
