#!/usr/bin/env bash
# Entry point for a SECOND scheduled task that emails the digest saved by
# the main run (scripts/run.sh). It exists so the pipeline can run
# overnight while the email lands in the morning: Resend's own scheduled
# sending needs a verified domain, so the main run saves the digest to
# output/pending-email/ and this sends it immediately. See
# app/send_digest.py.
#
# Example crontab line (07:00 every day):
#   0 7 * * * bash /path/to/job-hunt-starter/job-hunt-app/scripts/send_digest.sh
#
# Needs RESEND_API_KEY and EMAIL_TO in .env.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
DOCKER="${DOCKER:-docker}"

echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] send_digest.sh starting, project dir $PROJECT_DIR"

cd "$PROJECT_DIR"
set +e
$DOCKER compose run --rm --entrypoint python job-hunt -m app.send_digest
exit_code=$?
set -e

echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] send_digest.sh finished, exit code $exit_code"
exit $exit_code
