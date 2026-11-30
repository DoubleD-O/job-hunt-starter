"""Entry point: python -m app.send_digest

Sends TODAY's already-built email digest (written by app/runner.py's 1am
run via app/notifications/email.py's save_pending_digest) via Resend,
immediately.

Why this is a separate entry point rather than part of app/runner.py:
the pipeline can run overnight while the email should land in the
morning, and Resend's `scheduled_at` needs a verified sending domain. So
the pipeline run saves the digest to disk, and THIS script - run by a
second scheduled task (e.g. a cron entry calling scripts/send_digest.sh) -
reads it back and sends it immediately.

If no digest file exists for today (e.g. the 1am run hasn't happened yet,
or failed before reaching that step), this exits 0 - nothing to send,
not an error. If sending fails, the digest file is left in place (so a
manual re-run can retry) and this exits non-zero.
"""
from __future__ import annotations

import logging
import sys
from datetime import date

from app import config as cfg
from app.logging_config import configure_logging
from app.notifications.email import clear_pending_digest, load_pending_digest, send_email

logger = logging.getLogger("job_hunt.send_digest")


def main() -> int:
    cfg.ensure_directories()
    configure_logging(cfg.LOGS_DIR / "job-hunt.log")
    settings = cfg.Settings.load()

    today = date.today()
    digest = load_pending_digest(cfg.OUTPUT_DIR, today)
    if digest is None:
        logger.info("no pending digest for %s - nothing to send", today.isoformat())
        return 0

    sent = send_email(settings.resend_api_key, settings.email_to, settings.email_from,
                       digest["subject"], digest["html"])
    if not sent:
        logger.error("failed to send pending digest for %s - leaving it on disk for retry", today.isoformat())
        return 1

    clear_pending_digest(cfg.OUTPUT_DIR, today)
    logger.info("sent and cleared pending digest for %s", today.isoformat())
    return 0


if __name__ == "__main__":
    sys.exit(main())
