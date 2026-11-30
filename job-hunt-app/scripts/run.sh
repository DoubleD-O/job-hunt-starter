#!/usr/bin/env bash
# Runs the job-hunt pipeline once: pull latest repo, then discover, score,
# draft resumes, write the report and save the email digest.
# Point your scheduler at this script - see SCHEDULING.md.
# Options (RUNNER, DOCKER, PYTHON, GIT_PULL) are described in _common.sh.
set -uo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/_common.sh"

log "run.sh starting ($RUNNER), project dir $PROJECT_DIR"
pull_repo
cd "$PROJECT_DIR"
if [ "$RUNNER" = docker ]; then
  $DOCKER compose run --rm job-hunt "$@"
else
  "$PYTHON" -m app.runner "$@"
fi
exit_code=$?
log "run.sh finished, exit code $exit_code"
exit $exit_code
