"""Builds and sends the daily run summary by email via the Resend API
(https://resend.com) - a scored/prioritized digest of that run's Priority/
Apply/Consider opportunities, not a raw dump of everything discovered
(most discovered jobs score low and never reach those buckets).

Credentials/config come from the environment (RESEND_API_KEY, EMAIL_TO,
EMAIL_FROM via .env), never from a config/*.yaml file - see
app/config.py's secrets rule. A missing RESEND_API_KEY or EMAIL_TO just
skips sending (logged, not fatal) - same philosophy as a failed discovery
source not aborting the run (see app/discovery/base.py).

Delivery timing: the pipeline run (app/runner.py) can happen overnight
while the digest email should land in the morning. Resend's
`scheduled_at` would do that in one step, but it needs a verified sending
domain; the free sandbox sender (onboarding@resend.dev) can only send
immediately. So the flow is SPLIT: `save_pending_digest` (called by
app/runner.py) renders and writes today's digest to disk, and
`app/send_digest.py` (run by a second scheduled task) reads it back and
sends it immediately via `send_email`.
"""
from __future__ import annotations

import json
import logging
from datetime import date
from pathlib import Path

import requests

from app.models import FitAnalysis, Job
from app.reports.daily import RunSummary

RESEND_API_URL = "https://api.resend.com/emails"
REQUEST_TIMEOUT_SECONDS = 15
PENDING_DIGEST_SUBDIR = "pending-email"

logger = logging.getLogger("job_hunt.notifications.email")


def _job_row_html(job: Job, analysis: FitAnalysis) -> str:
    return (
        "<li>"
        f"<a href=\"{job.source_url}\">{job.title}</a> at <b>{job.company}</b> "
        f"&mdash; score {analysis.score} ({analysis.classification})"
        "</li>"
    )


def render_email_subject(summary: RunSummary) -> str:
    total_actionable = len(summary.priority) + len(summary.apply) + len(summary.consider)
    if total_actionable == 0:
        return f"Job Hunt {summary.run_date.isoformat()}: nothing new today"
    return (
        f"Job Hunt {summary.run_date.isoformat()}: "
        f"{len(summary.priority)} Priority, {len(summary.apply)} Apply, "
        f"{len(summary.consider)} Consider"
    )


def render_email_html(summary: RunSummary, tracker_url: str | None = None) -> str:
    sections: list[str] = [
        f"<h2>Job Hunt &mdash; {summary.run_date.isoformat()}</h2>",
        "<p>"
        f"Discovered: {summary.jobs_discovered} &middot; "
        f"New: {summary.new_jobs} &middot; "
        f"Scored: {summary.jobs_scored} &middot; "
        f"Resumes generated: {summary.resumes_generated}"
        "</p>",
    ]

    for label, bucket in (("Priority Opportunities", summary.priority),
                           ("Apply Opportunities", summary.apply),
                           ("Consider Opportunities", summary.consider)):
        if not bucket:
            continue
        sections.append(f"<h3>{label}</h3>")
        sections.append("<ul>" + "".join(_job_row_html(job, analysis) for job, analysis in bucket) + "</ul>")

    if not (summary.priority or summary.apply or summary.consider):
        sections.append("<p>No Priority/Apply/Consider opportunities from this run.</p>")

    if tracker_url:
        sections.append(f"<p><a href=\"{tracker_url}\">Open your Job Hunt HQ tracker</a></p>")

    return "\n".join(sections)


def send_email(api_key: str | None, email_to: str | None, email_from: str, subject: str, html: str) -> bool:
    """Best-effort immediate send: returns True on a confirmed send, False
    otherwise. Never raises - a failed or skipped email must not take down
    whatever called it, the same way a failed discovery source or a failed
    single resume build doesn't (see app/discovery/base.py, app/runner.py)."""
    if not api_key or not email_to:
        logger.info("skipping email send: RESEND_API_KEY / EMAIL_TO not configured")
        return False

    try:
        resp = requests.post(
            RESEND_API_URL,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={"from": email_from, "to": email_to, "subject": subject, "html": html},
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
    except requests.RequestException as e:
        logger.error("email failed to send (network error): %s", e)
        return False

    if resp.status_code != 200:
        logger.error("email failed to send: resend API returned %s: %s", resp.status_code, resp.text)
        return False

    logger.info("email sent to %s", email_to)
    return True


def _pending_digest_path(output_dir: Path, run_date: date) -> Path:
    return output_dir / PENDING_DIGEST_SUBDIR / f"{run_date.isoformat()}.json"


def save_pending_digest(summary: RunSummary, output_dir: Path, tracker_url: str | None = None) -> Path:
    """Renders today's digest and writes it to disk for app/send_digest.py
    (run by a separate, later-in-the-day scheduled task) to pick up and
    send - see this module's docstring for why sending is split from the
    1am pipeline run rather than done here directly."""
    path = _pending_digest_path(output_dir, summary.run_date)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({
            "run_date": summary.run_date.isoformat(),
            "subject": render_email_subject(summary),
            "html": render_email_html(summary, tracker_url),
        }),
        encoding="utf-8",
    )
    return path


def load_pending_digest(output_dir: Path, run_date: date) -> dict | None:
    path = _pending_digest_path(output_dir, run_date)
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def clear_pending_digest(output_dir: Path, run_date: date) -> None:
    """Removes today's saved digest after it's been sent, so re-running
    app/send_digest.py the same day (e.g. a manual retry) doesn't re-send
    it. Safe to call even if the file is already gone."""
    _pending_digest_path(output_dir, run_date).unlink(missing_ok=True)
