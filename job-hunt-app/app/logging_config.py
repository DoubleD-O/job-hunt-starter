"""Structured logging setup. Never log secret values.

The primary protection is code discipline: nowhere in this codebase should
a secret's actual value be interpolated into a log message (see
scripts/healthcheck.sh and app/config.py, which only ever log whether a
variable is *set*, never its value). RedactSecretsFilter below is a narrow
safety net for the specific accident of a secret value being logged as
`NAME=value` / `NAME: value` - it deliberately does NOT flag every message
that merely *mentions* a secret-like variable name (e.g. "ANTHROPIC_API_KEY
is not set" is a legitimate, useful diagnostic and must not be hidden).
"""
from __future__ import annotations

import logging
import re
import sys
from pathlib import Path

_SECRET_MARKERS = ("API_KEY", "SSH_KEY", "TOKEN", "PASSWORD", "SECRET")
# Matches e.g. "ANTHROPIC_API_KEY=sk-abc123..." or "GITHUB_SSH_KEY: -----BEGIN"
# but not a plain sentence mentioning the variable name with no value attached.
_VALUE_PATTERN = re.compile(
    r"(" + "|".join(_SECRET_MARKERS) + r")\w*\s*[=:]\s*\S{4,}",
    re.IGNORECASE,
)


class RedactSecretsFilter(logging.Filter):
    """Redacts a message only when it looks like NAME=value/NAME: value for
    a secret-like variable - not merely because the variable's name appears
    in prose."""

    def filter(self, record: logging.LogRecord) -> bool:
        msg = record.getMessage()
        if _VALUE_PATTERN.search(msg):
            record.msg = "[redacted: message appeared to contain a secret value]"
            record.args = ()
        return True


def configure_logging(log_file: Path, level: int = logging.INFO) -> logging.Logger:
    log_file.parent.mkdir(parents=True, exist_ok=True)

    formatter = logging.Formatter(
        fmt="%(asctime)s %(levelname)s %(name)s: %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S%z",
    )

    root = logging.getLogger("job_hunt")
    root.setLevel(level)
    root.handlers.clear()

    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setFormatter(formatter)
    file_handler.addFilter(RedactSecretsFilter())
    root.addHandler(file_handler)

    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(formatter)
    stream_handler.addFilter(RedactSecretsFilter())
    root.addHandler(stream_handler)

    return root
