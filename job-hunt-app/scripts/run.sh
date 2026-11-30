#!/usr/bin/env bash
# Daily entry point for a scheduler (cron, Synology DSM Task Scheduler,
# systemd timer, ...). Pulls the latest repo, then runs the pipeline once
# in Docker. Run it by hand first to see what the scheduler will do.
#
# Example crontab line (01:00 every day):
#   0 1 * * * bash /path/to/job-hunt-starter/job-hunt-app/scripts/run.sh >> /path/to/job-hunt-starter/job-hunt-app/logs/cron.log 2>&1
#
# Override the defaults with environment variables if needed:
#   REPO_DIR  - the repo root (default: two levels above this script)
#   DOCKER    - docker command (default: "docker"; e.g. "sudo -n docker")
#
# Does not embed credentials - .env and secrets/ hold those.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
REPO_DIR="${REPO_DIR:-$(dirname "$PROJECT_DIR")}"
DOCKER="${DOCKER:-docker}"

echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] run.sh starting, project dir $PROJECT_DIR"

git -C "$REPO_DIR" pull --ff-only || echo "git pull failed - running on the current checkout"

cd "$PROJECT_DIR"
set +e
$DOCKER compose run --rm job-hunt
exit_code=$?
set -e

echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] run.sh finished, exit code $exit_code"
exit $exit_code
