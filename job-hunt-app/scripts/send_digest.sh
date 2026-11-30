#!/usr/bin/env bash
# Sends today's email digest saved by run.sh. Schedule it a few hours after
# run.sh so the email lands when you want it - see SCHEDULING.md.
# Pass --test to send a test email instead.
# Options (RUNNER, DOCKER, PYTHON) are described in _common.sh.
set -uo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/_common.sh"

log "send_digest.sh starting ($RUNNER), project dir $PROJECT_DIR"
cd "$PROJECT_DIR"
if [ "$RUNNER" = docker ]; then
  $DOCKER compose run --rm --entrypoint python job-hunt -m app.send_digest "$@"
else
  "$PYTHON" -m app.send_digest "$@"
fi
exit_code=$?
log "send_digest.sh finished, exit code $exit_code"
exit $exit_code
