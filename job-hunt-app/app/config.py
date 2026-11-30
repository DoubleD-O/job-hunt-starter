"""Configuration loading: YAML config files + environment variables.

Never put secrets in the YAML files under config/ (those are committed to
git). Secrets come only from environment variables / a mounted .env file.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Loads PROJECT_ROOT/.env into the real process environment if present (a
# no-op if it doesn't exist, e.g. inside Docker where env_file already did
# this, or in CI where real env vars are set directly). Does NOT override
# variables already set in the environment - explicit env vars win.
load_dotenv(PROJECT_ROOT / ".env", override=False)

# Only relevant for CLAUDE_PROVIDER=claude_code (subscription-based - see
# app/claude_provider.py). CLAUDE_TOKEN_FILE, if set, points at a file
# containing CLAUDE_CODE_OAUTH_TOKEN=... (from `claude setup-token`) -
# mounted in separately from .env since it's a distinct secret with its own
# lifecycle. A no-op if the env var isn't set or the file doesn't exist.
_claude_token_file = os.environ.get("CLAUDE_TOKEN_FILE")
if _claude_token_file and Path(_claude_token_file).exists():
    load_dotenv(_claude_token_file, override=False)
CONFIG_DIR = PROJECT_ROOT / "config"
PROFILE_DIR = PROJECT_ROOT / "profile"
DATA_DIR = PROJECT_ROOT / "data"
OUTPUT_DIR = PROJECT_ROOT / "output"
LOGS_DIR = PROJECT_ROOT / "logs"
TEMPLATES_DIR = PROJECT_ROOT / "templates"

# Resend's sandbox sender (see app/notifications/email.py) - only deliverable
# to the email address the Resend account itself was signed up with, which
# is exactly the desired recipient here, so no custom domain verification
# is needed. Overridable via EMAIL_FROM if a verified domain is added later.
DEFAULT_EMAIL_FROM = "Job Hunt <onboarding@resend.dev>"


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Required config file missing: {path}")
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


@dataclass
class Settings:
    sources: dict[str, Any] = field(default_factory=dict)
    scoring: dict[str, Any] = field(default_factory=dict)
    preferences: dict[str, Any] = field(default_factory=dict)

    # Secrets / environment
    github_repo: str | None = None
    github_ssh_key: str | None = None
    anthropic_api_key: str | None = None
    claude_provider: str = "api"
    timezone: str = "Asia/Singapore"

    # Daily email digest (see app/notifications/email.py) - optional: a
    # missing RESEND_API_KEY/EMAIL_TO just skips sending (logged, not
    # fatal), same philosophy as a failed discovery source not aborting
    # the run.
    resend_api_key: str | None = None
    email_to: str | None = None
    email_from: str = DEFAULT_EMAIL_FROM
    tracker_url: str | None = None
    git_push: bool = True

    @classmethod
    def load(cls) -> "Settings":
        sources = _load_yaml(CONFIG_DIR / "sources.yaml")
        scoring = _load_yaml(CONFIG_DIR / "scoring.yaml")
        preferences = _load_yaml(CONFIG_DIR / "preferences.yaml")

        return cls(
            sources=sources.get("sources", {}),
            scoring=scoring,
            preferences=preferences,
            github_repo=os.environ.get("GITHUB_REPO"),
            github_ssh_key=os.environ.get("GITHUB_SSH_KEY"),
            anthropic_api_key=os.environ.get("ANTHROPIC_API_KEY"),
            claude_provider=os.environ.get("CLAUDE_PROVIDER", "api"),
            timezone=os.environ.get("TZ", preferences.get("timezone", "Asia/Singapore")),
            resend_api_key=os.environ.get("RESEND_API_KEY"),
            email_to=os.environ.get("EMAIL_TO"),
            email_from=os.environ.get("EMAIL_FROM", DEFAULT_EMAIL_FROM),
            tracker_url=os.environ.get("TRACKER_URL") or None,
            git_push=os.environ.get("GIT_PUSH", "true").strip().lower() not in ("false", "0", "no", "off"),
        )

    def validate_for_run(self, dry_run: bool = False) -> list[str]:
        """Return a list of missing-configuration problems. Does not raise —
        callers decide whether a given problem blocks the run."""
        problems: list[str] = []
        if not dry_run and self.claude_provider == "api" and not self.anthropic_api_key:
            problems.append("ANTHROPIC_API_KEY is not set (required for job "
                             "matching / resume generation via the API provider)")
        if not dry_run and self.git_push and not self.github_repo:
            problems.append("GITHUB_REPO is not set (required to push results)")
        if not dry_run and not (self.resend_api_key and self.email_to):
            problems.append("RESEND_API_KEY / EMAIL_TO not set - daily email digest will be skipped")
        return problems


def ensure_directories() -> None:
    for d in (DATA_DIR, OUTPUT_DIR, LOGS_DIR):
        d.mkdir(parents=True, exist_ok=True)
