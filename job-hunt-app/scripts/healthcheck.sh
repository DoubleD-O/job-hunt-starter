#!/usr/bin/env bash
# Verifies the environment is ready to run the pipeline. Never prints secret
# values - only whether they're set.
set -uo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_DIR"

fail=0
check() {
    local desc="$1"; shift
    if "$@" > /dev/null 2>&1; then
        echo "OK   - $desc"
    else
        echo "FAIL - $desc"
        fail=1
    fi
}

echo "=== Job Hunt health check ==="
echo

check "Docker available" command -v docker
check "Docker Compose available" docker compose version
check "Python 3 available" command -v python3
check "Git available" command -v git
check "Repository is a git repo" git -C "$PROJECT_DIR" rev-parse --git-dir

echo
echo "-- Required profile files --"
for f in career-history.md achievements.md skills.md target-roles.md preferences.md; do
    check "profile/$f exists" test -f "$PROJECT_DIR/profile/$f"
done

echo
echo "-- Required config files --"
for f in preferences.yaml scoring.yaml sources.yaml; do
    check "config/$f exists" test -f "$PROJECT_DIR/config/$f"
done

echo
echo "-- SQLite writable --"
python3 -c "
import sqlite3, tempfile, os
path = os.path.join('$PROJECT_DIR', 'data', '.healthcheck.db')
conn = sqlite3.connect(path)
conn.execute('CREATE TABLE IF NOT EXISTS t (x INTEGER)')
conn.close()
os.remove(path)
" && echo "OK   - SQLite writable in data/" || { echo "FAIL - SQLite not writable in data/"; fail=1; }

echo
echo "-- Environment variables (presence only, values never printed) --"
if [ -f "$PROJECT_DIR/.env" ]; then
    set -a; source "$PROJECT_DIR/.env"; set +a
fi
for var in GITHUB_REPO ANTHROPIC_API_KEY CLAUDE_PROVIDER; do
    if [ -n "${!var:-}" ]; then
        echo "OK   - $var is set"
    else
        echo "WARN - $var is not set (required for a real, non-dry-run run)"
    fi
done

echo
echo "-- Network connectivity --"
check "Can reach api.anthropic.com" curl -sS -m 5 -o /dev/null https://api.anthropic.com
check "Can reach boards-api.greenhouse.io" curl -sS -m 5 -o /dev/null https://boards-api.greenhouse.io

echo
if [ "$fail" -eq 0 ]; then
    echo "=== Health check PASSED ==="
else
    echo "=== Health check found problems (see FAIL/WARN above) ==="
fi
exit $fail
