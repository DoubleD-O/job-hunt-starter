#!/usr/bin/env bash
# Adds, shows or removes the daily schedule in your user crontab
# (Linux, macOS, or a NAS/server with cron). See SCHEDULING.md.
#
#   bash scripts/schedule.sh install [--run 01:00] [--email 07:00]
#   bash scripts/schedule.sh show
#   bash scripts/schedule.sh remove
#
# --email none   schedules the pipeline only (no digest email).
# RUNNER / DOCKER / PYTHON set when you run `install` are saved into the
# cron lines, e.g.  RUNNER=native bash scripts/schedule.sh install
#
# On Synology DSM use the Task Scheduler in the web UI instead (DSM rewrites
# /etc/crontab) - see SCHEDULING.md.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
TAG="# job-hunt-app"
RUN_AT="01:00"
EMAIL_AT="07:00"

usage() { sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'; exit 1; }

cron_fields() {  # "HH:MM" -> "M H"
  local t="$1"
  [[ "$t" =~ ^([01]?[0-9]|2[0-3]):([0-5][0-9])$ ]] || { echo "bad time: $t (use HH:MM)" >&2; exit 1; }
  echo "$((10#${BASH_REMATCH[2]})) $((10#${BASH_REMATCH[1]}))"
}

current() { crontab -l 2>/dev/null || true; }
others() { current | grep -vF "$TAG" || true; }  # every line except ours

cmd="${1:-}"; shift || true
while [ $# -gt 0 ]; do
  case "$1" in
    --run) RUN_AT="$2"; shift 2 ;;
    --email) EMAIL_AT="$2"; shift 2 ;;
    *) usage ;;
  esac
done

command -v crontab >/dev/null 2>&1 || { echo "crontab not found on this machine - see SCHEDULING.md for other options" >&2; exit 1; }

case "$cmd" in
  show)
    current | grep -F "$TAG" || echo "No job-hunt schedule installed."
    ;;
  remove)
    others | crontab -
    echo "Removed job-hunt schedule."
    ;;
  install)
    envs=""
    for v in RUNNER DOCKER PYTHON; do
      [ -n "${!v:-}" ] && envs="$envs $v=\"${!v}\""
    done
    mkdir -p "$PROJECT_DIR/logs"
    logf="$PROJECT_DIR/logs/schedule.log"
    lines="$(cron_fields "$RUN_AT") * * *${envs} bash \"$SCRIPT_DIR/run.sh\" >> \"$logf\" 2>&1 $TAG"
    if [ "$EMAIL_AT" != "none" ]; then
      lines="$lines
$(cron_fields "$EMAIL_AT") * * *${envs} bash \"$SCRIPT_DIR/send_digest.sh\" >> \"$logf\" 2>&1 $TAG"
    fi
    { others; echo "$lines"; } | crontab -
    echo "Installed (times are this machine's local time):"
    echo "$lines"
    echo "Logs: $logf"
    ;;
  *) usage ;;
esac
