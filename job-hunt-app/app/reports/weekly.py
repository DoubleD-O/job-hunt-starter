"""Career Strategist Agent: runs weekly, analyzes the past week's jobs and
scores to surface market trends. Does not present speculative conclusions
as facts - the prompt explicitly requires hedging language for anything not
directly evidenced by the week's data.
"""
from __future__ import annotations

import json
import logging
import sqlite3
from datetime import date, timedelta
from pathlib import Path

from app.claude_provider import ClaudeProvider

logger = logging.getLogger("job_hunt.reports.weekly")

SYSTEM_PROMPT = """You are the Career Strategist Agent in an automated job-hunt pipeline for \
a job seeker (the candidate). You are given a week's worth of discovered jobs and their fit scores. Identify patterns \
useful for the candidate's job search strategy:
- strongest recurring role types
- strongest industries
- emerging role categories
- recurring skill gaps
- recurring profile strengths
- market trends visible in this data
- companies repeatedly appearing
- opportunities the candidate may be under-targeting

Be careful to distinguish what the data actually shows from speculation. If a pattern is based \
on only 1-2 data points, say so explicitly rather than presenting it as an established trend. \
Do not present speculative conclusions as facts.

Respond with a markdown report, not JSON."""


def _fetch_week_data(db_path: Path, since: date) -> list[dict]:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            """SELECT j.title, j.company, j.source, j.location, f.score, f.classification
               FROM jobs j JOIN fit_analyses f ON j.dedup_key = f.job_dedup_key
               WHERE j.discovered_date >= ?""",
            (since.isoformat(),),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def generate_weekly_report(provider: ClaudeProvider, db_path: Path, output_dir: Path) -> Path | None:
    since = date.today() - timedelta(days=7)
    data = _fetch_week_data(db_path, since)

    if not data:
        logger.info("no scored jobs in the past week - skipping weekly report")
        return None

    user_prompt = f"Jobs discovered and scored in the past 7 days ({since.isoformat()} onward):\n\n{json.dumps(data, indent=2)}"
    report_text = provider.complete(SYSTEM_PROMPT, user_prompt, max_tokens=2048)

    reports_dir = output_dir / "reports" / "weekly"
    reports_dir.mkdir(parents=True, exist_ok=True)
    path = reports_dir / f"{date.today().isoformat()}.md"
    path.write_text(report_text, encoding="utf-8")
    return path
