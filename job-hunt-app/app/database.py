"""SQLite persistence: jobs, fit analyses, dedup lookups."""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from app.models import FitAnalysis, Job

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    dedup_key TEXT PRIMARY KEY,
    canonical_url_key TEXT NOT NULL,
    fuzzy_key TEXT NOT NULL,
    source TEXT NOT NULL,
    source_id TEXT NOT NULL,
    source_url TEXT NOT NULL,
    title TEXT NOT NULL,
    company TEXT NOT NULL,
    location TEXT,
    remote_status TEXT,
    employment_type TEXT,
    description TEXT,
    salary TEXT,
    currency TEXT,
    posted_date TEXT,
    discovered_date TEXT NOT NULL,
    raw_json TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_jobs_canonical_url ON jobs(canonical_url_key);
CREATE INDEX IF NOT EXISTS idx_jobs_fuzzy ON jobs(fuzzy_key);

CREATE TABLE IF NOT EXISTS fit_analyses (
    job_dedup_key TEXT PRIMARY KEY REFERENCES jobs(dedup_key),
    score INTEGER NOT NULL,
    confidence TEXT NOT NULL,
    classification TEXT NOT NULL,
    raw_json TEXT NOT NULL,
    analyzed_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS resumes (
    job_dedup_key TEXT PRIMARY KEY REFERENCES jobs(dedup_key),
    output_dir TEXT NOT NULL,
    qa_passed INTEGER NOT NULL,
    qa_issues TEXT,
    generated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS run_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    dry_run INTEGER NOT NULL,
    summary_json TEXT
);
"""


def _escape_like(value: str) -> str:
    """Escapes SQLite LIKE wildcards in a keyword before wrapping it in
    %...% - keywords come from a trusted YAML config, not external input,
    but a literal '%' in a future keyword shouldn't silently become a
    wildcard."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class Database:
    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(SCHEMA)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def job_exists(self, job: Job) -> bool:
        """Dedup check per the hierarchy: source+source_id, then canonical
        URL, then normalized company+title+location. Never uses fuzzy
        similarity alone to discard a role — fuzzy_key is available for the
        caller to inspect/warn on, not to auto-reject."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT 1 FROM jobs WHERE dedup_key = ? OR canonical_url_key = ?",
                (job.dedup_key, job.canonical_url_key),
            ).fetchone()
            return row is not None

    def fuzzy_match_exists(self, job: Job) -> bool:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT 1 FROM jobs WHERE fuzzy_key = ?", (job.fuzzy_key,)
            ).fetchone()
            return row is not None

    def dedupe_and_insert(self, jobs: list[Job]) -> tuple[list[Job], int]:
        """Checks each job against existing rows and inserts genuinely new
        ones, all within a SINGLE connection/transaction.

        Deliberately not a loop of job_exists()+insert_job() calls (each of
        which opens its own connection and commits) - that was a real,
        observed performance bug: discovering ~2400 jobs meant ~4800
        individual commits (one fsync each), which was fast enough on local
        Windows NTFS to go unnoticed but took many minutes on a slower NAS
        filesystem. Returns (new_jobs, duplicate_count)."""
        new_jobs: list[Job] = []
        duplicates = 0
        with self._connect() as conn:
            for job in jobs:
                row = conn.execute(
                    "SELECT 1 FROM jobs WHERE dedup_key = ? OR canonical_url_key = ?",
                    (job.dedup_key, job.canonical_url_key),
                ).fetchone()
                if row is not None:
                    duplicates += 1
                    continue
                conn.execute(
                    """INSERT OR IGNORE INTO jobs
                    (dedup_key, canonical_url_key, fuzzy_key, source, source_id,
                     source_url, title, company, location, remote_status,
                     employment_type, description, salary, currency,
                     posted_date, discovered_date, raw_json)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (
                        job.dedup_key,
                        job.canonical_url_key,
                        job.fuzzy_key,
                        job.source,
                        job.source_id,
                        job.source_url,
                        job.title,
                        job.company,
                        job.location,
                        job.remote_status,
                        job.employment_type,
                        job.description,
                        job.salary,
                        job.currency,
                        job.posted_date.isoformat() if job.posted_date else None,
                        job.discovered_date.isoformat(),
                        job.model_dump_json(),
                    ),
                )
                new_jobs.append(job)
        return new_jobs, duplicates

    def insert_job(self, job: Job) -> None:
        with self._connect() as conn:
            conn.execute(
                """INSERT OR IGNORE INTO jobs
                (dedup_key, canonical_url_key, fuzzy_key, source, source_id,
                 source_url, title, company, location, remote_status,
                 employment_type, description, salary, currency,
                 posted_date, discovered_date, raw_json)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    job.dedup_key,
                    job.canonical_url_key,
                    job.fuzzy_key,
                    job.source,
                    job.source_id,
                    job.source_url,
                    job.title,
                    job.company,
                    job.location,
                    job.remote_status,
                    job.employment_type,
                    job.description,
                    job.salary,
                    job.currency,
                    job.posted_date.isoformat() if job.posted_date else None,
                    job.discovered_date.isoformat(),
                    job.model_dump_json(),
                ),
            )

    def get_unscored_jobs(
        self,
        limit: int | None = None,
        title_keywords: list[str] | None = None,
        exclude_keywords: list[str] | None = None,
    ) -> list[Job]:
        """Jobs that exist in the DB but have no fit_analyses row yet -
        the real backlog to score, not just "discovered in this run".

        This distinction matters: --limit bounds how many jobs get scored
        per run (see app/runner.py), but discovery/dedup always inserts
        every job it finds regardless of that limit. If scoring candidates
        were taken from "this run's new jobs" rather than this backlog
        query, anything beyond the limit would be marked as "seen" (dedup
        would treat it as a duplicate forever after) without ever actually
        being scored - a silent permanent gap. Querying the real backlog
        instead means a run that hits its limit just leaves the rest for
        next time, correctly, rather than losing them.

        Ordered oldest-discovered-first (FIFO), so a large one-time backlog
        (e.g. the first run against a new source) gets worked through
        steadily across multiple runs rather than always re-trying the same
        newest jobs while older ones starve.

        `title_keywords` (from config/preferences.yaml's target_titles) is a
        cheap, free, pre-Claude relevance filter: a job whose title doesn't
        contain ANY of these substrings (case-insensitive) never enters the
        scored backlog at all. This is a deliberate permanent exclusion, not
        a "comes back later" limit like `limit` above - unlike the --limit
        gap this docstring warns about, a title that will never plausibly
        match the target roles (e.g. "Senior Software Engineer,
        Backend") isn't worth spending a Claude API call to confirm that.
        Pass None/empty to disable filtering (score everything, the original
        behavior).

        `exclude_keywords` (config/preferences.yaml's exclude_titles) is
        applied on top of a title_keywords match, not instead of it: a job
        can satisfy target_titles and still get excluded here. Needed
        because a target_titles keyword like "FP&A" or "Revenue Operations"
        also matches engineering/technical titles that support that
        function rather than perform it - confirmed real false positives
        2026-09-22: "Senior Engineer - Business Systems (FP&A)",
        "Technical Program Manager, Revenue Operations". Checked after the
        target_titles match, so it can veto but never rescue a job that
        target_titles already excluded.
        """
        query = """
            SELECT j.raw_json FROM jobs j
            LEFT JOIN fit_analyses f ON j.dedup_key = f.job_dedup_key
            WHERE f.job_dedup_key IS NULL
        """
        params: list = []
        if title_keywords:
            query += " AND (" + " OR ".join("j.title LIKE ? ESCAPE '\\'" for _ in title_keywords) + ")"
            params.extend(f"%{_escape_like(kw)}%" for kw in title_keywords)
        if exclude_keywords:
            query += " AND NOT (" + " OR ".join("j.title LIKE ? ESCAPE '\\'" for _ in exclude_keywords) + ")"
            params.extend(f"%{_escape_like(kw)}%" for kw in exclude_keywords)
        query += " ORDER BY j.discovered_date ASC, j.dedup_key ASC"
        if limit is not None:
            query += " LIMIT ?"
            params.append(limit)
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [Job.model_validate_json(row["raw_json"]) for row in rows]

    def count_unscored_jobs(
        self,
        title_keywords: list[str] | None = None,
        exclude_keywords: list[str] | None = None,
    ) -> int:
        query = """SELECT COUNT(*) c FROM jobs j
                   LEFT JOIN fit_analyses f ON j.dedup_key = f.job_dedup_key
                   WHERE f.job_dedup_key IS NULL"""
        params: list = []
        if title_keywords:
            query += " AND (" + " OR ".join("j.title LIKE ? ESCAPE '\\'" for _ in title_keywords) + ")"
            params.extend(f"%{_escape_like(kw)}%" for kw in title_keywords)
        if exclude_keywords:
            query += " AND NOT (" + " OR ".join("j.title LIKE ? ESCAPE '\\'" for _ in exclude_keywords) + ")"
            params.extend(f"%{_escape_like(kw)}%" for kw in exclude_keywords)
        with self._connect() as conn:
            row = conn.execute(query, params).fetchone()
            return row["c"]

    def save_fit_analysis(self, analysis: FitAnalysis) -> None:
        with self._connect() as conn:
            conn.execute(
                """INSERT OR REPLACE INTO fit_analyses
                (job_dedup_key, score, confidence, classification, raw_json, analyzed_at)
                VALUES (?,?,?,?,?,?)""",
                (
                    analysis.job_dedup_key,
                    analysis.score,
                    analysis.confidence,
                    analysis.classification,
                    analysis.model_dump_json(),
                    analysis.analyzed_at.isoformat(),
                ),
            )

    def save_resume_record(
        self, job_dedup_key: str, output_dir: str, qa_passed: bool,
        qa_issues: list[str], generated_at: str,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """INSERT OR REPLACE INTO resumes
                (job_dedup_key, output_dir, qa_passed, qa_issues, generated_at)
                VALUES (?,?,?,?,?)""",
                (job_dedup_key, output_dir, int(qa_passed), json.dumps(qa_issues), generated_at),
            )

    def record_run(self, started_at: str, finished_at: str, dry_run: bool, summary: dict) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO run_log (started_at, finished_at, dry_run, summary_json) VALUES (?,?,?,?)",
                (started_at, finished_at, int(dry_run), json.dumps(summary)),
            )

    def count_jobs_for_run(self, discovered_date_iso: str) -> dict[str, int]:
        with self._connect() as conn:
            total = conn.execute(
                "SELECT COUNT(*) c FROM jobs WHERE discovered_date = ?", (discovered_date_iso,)
            ).fetchone()["c"]
            return {"new_today": total}
