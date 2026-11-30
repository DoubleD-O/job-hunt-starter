#!/usr/bin/env bash
# Shared setup for run.sh and send_digest.sh. Not meant to be run directly.
#
# Settings (environment variables, all optional):
#   RUNNER   docker | native   How to run the app. Default: docker if
#                              `docker compose` works, otherwise native.
#   DOCKER   Docker command. Default "docker". On a NAS where your user
#            needs sudo, use DOCKER="sudo -n docker".
#   PYTHON   Python for RUNNER=native. Default: .venv/bin/python if it
#            exists, otherwise python3.
#   GIT_PULL true | false      Pull the latest repo before running (run.sh
#                              only). Default true.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
REPO_DIR="${REPO_DIR:-$(dirname "$PROJECT_DIR")}"
DOCKER="${DOCKER:-docker}"

if [ -z "${RUNNER:-}" ]; then
  if $DOCKER compose version >/dev/null 2>&1; then RUNNER=docker; else RUNNER=native; fi
fi

if [ -z "${PYTHON:-}" ]; then
  if [ -x "$PROJECT_DIR/.venv/bin/python" ]; then PYTHON="$PROJECT_DIR/.venv/bin/python"
  else PYTHON=python3; fi
fi

log() { echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] $*"; }

# Pull the latest code/profile. Uses the host's git, or a throwaway
# alpine/git container if the host has none (e.g. Synology DSM).
pull_repo() {
  [ "${GIT_PULL:-true}" = "false" ] && return 0
  if command -v git >/dev/null 2>&1; then
    git -C "$REPO_DIR" pull --ff-only || log "git pull failed - running on the current checkout"
  elif [ "$RUNNER" = docker ]; then
    $DOCKER run --rm -v "$REPO_DIR:/repo" -w /repo --entrypoint sh alpine/git \
      -c 'git config --global --add safe.directory /repo && git pull --ff-only' \
      || log "git pull (container) failed - running on the current checkout"
  else
    log "no git on this machine - skipping pull"
  fi
}
