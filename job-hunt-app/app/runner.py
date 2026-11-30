"""Main entry point: python -m app.runner [--dry-run] [--test-source NAME]

Orchestrates: discovery -> normalization/dedup -> matching -> resume
generation -> resume QA -> daily report -> git commit/push.

Resilience: one source failing, one job's fit analysis failing, or one
resume's QA failing must not abort the whole run - only an infrastructure
failure that makes meaningful processing impossible should abort.
"""
from __future__ import annotations

import argparse
import logging
import sys
import time
from datetime import date, datetime, timezone

from app import config as cfg
from app.claude_provider import build_provider
from app.database import Database
from app.discovery.registry import discover_all
from app.github.git import GitError, commit_and_push, has_changes
from app.logging_config import configure_logging
from app.matching.scorer import load_profile_texts, score_jobs
from app.models import FitAnalysis, Job
from app.notifications.email import save_pending_digest
from app.reports.daily import RunSummary, write_daily_report
from app.resume.builder import build_resume
from app.resume.docx import render_cover_letter_docx, render_resume_docx
from app.resume.qa import check_resume

logger = logging.getLogger("job_hunt.runner")

# Applied when --limit isn't given at all (the unattended daily run via
# scripts/run.sh never passes it). Without SOME default, a run can end up
# trying to score every unscored job in the backlog in one go - observed
# for real: 1673 jobs backlogged after the first run against 8 companies,
# each scored via a real `claude -p` subprocess call taking ~20-45s, which
# would mean many HOURS for a single run. A limit keeps a daily run to a
# reasonable duration; a large one-time backlog works down steadily over
# several days rather than in one enormous run - see
# Database.get_unscored_jobs() for why that's safe (nothing scoring misses
# due to a limit is ever silently lost).
#
# With CLAUDE_PROVIDER=claude_code, calls share your Claude subscription's
# usage limit with everything else you run on it. In testing, roughly 57
# consecutive `claude -p` calls succeeded before the rest of the run failed
# instantly (usage limit hit). 30 stays comfortably under that. If you
# schedule the run, pick a time well away from your own Claude usage.
DEFAULT_SCORING_LIMIT = 30


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Job Hunt automated pipeline")
    parser.add_argument("--dry-run", action="store_true",
                         help="Discover, normalize, score, and write the daily report. "
                              "Do NOT generate resumes, push to GitHub, or modify production state.")
    parser.add_argument("--test-source", metavar="NAME",
                         help="Run discovery against a single named source only, and exit "
                              "after printing what it found (no scoring, no git).")
    parser.add_argument("--limit", type=int, metavar="N", default=DEFAULT_SCORING_LIMIT,
                         help=f"Only score/process the first N jobs from the unscored backlog "
                              f"this run (everything discovered is still stored regardless of "
                              f"this limit - see Database.get_unscored_jobs). Default: "
                              f"{DEFAULT_SCORING_LIMIT}. Pass 0 for no limit (scores the entire "
                              f"backlog in one run - only do this if you know it's small, or "
                              f"you're prepared for a long run).")
    return parser.parse_args(argv)


def run_test_source(source_name: str, settings: cfg.Settings) -> int:
    jobs = discover_all(settings.sources, only=source_name)
    print(f"Source '{source_name}' discovered {len(jobs)} job(s):")
    for job in jobs[:20]:
        print(f"  - {job.title} @ {job.company} ({job.source_url})")
    if len(jobs) > 20:
        print(f"  ... and {len(jobs) - 20} more")
    return 0


def select_jobs_to_build(summary: RunSummary, auto_build_threshold: int) -> list[tuple[Job, FitAnalysis]]:
    """Jobs that clear config/scoring.yaml's auto_build_threshold - matches
    the top-level CLAUDE.md standing rule (fit >= 70 auto-builds, see
    its CLAUDE.md section 6).

    Filtered on the actual score, not just the PRIORITY/APPLY classification
    tiers: CONSIDER's lower bound and auto_build_threshold are separate
    config values in scoring.yaml that happen to both be 70 today but aren't
    guaranteed to stay in sync. A job in PRIORITY/APPLY/CONSIDER but below
    auto_build_threshold (if someone raises the threshold above 70) is
    correctly excluded; STRETCH/IGNORE jobs are never candidates since
    they're never added to summary.priority/apply/consider in the first
    place.
    """
    candidates = summary.priority + summary.apply + summary.consider
    return [(job, analysis) for job, analysis in candidates if analysis.score >= auto_build_threshold]


def run(dry_run: bool, limit: int | None = None) -> int:
    cfg.ensure_directories()
    settings = cfg.Settings.load()

    log = configure_logging(cfg.LOGS_DIR / "job-hunt.log")

    problems = settings.validate_for_run(dry_run=dry_run)
    for problem in problems:
        log.warning("configuration issue: %s", problem)
    if not dry_run and any("ANTHROPIC_API_KEY" in p for p in problems):
        log.error("cannot proceed without ANTHROPIC_API_KEY for a real (non-dry-run) run")
        return 2

    started_at = datetime.now(timezone.utc)
    db = Database(cfg.DATA_DIR / "job_hunt.db")
    summary = RunSummary(
        run_date=date.today(),
        started_at=started_at.isoformat(),
        finished_at="",
    )
    t0 = time.monotonic()

    # --- Discovery ---
    log.info("starting discovery")
    discovered = discover_all(settings.sources)
    summary.jobs_discovered = len(discovered)

    new_jobs, duplicate_count = db.dedupe_and_insert(discovered)
    summary.duplicates = duplicate_count
    summary.new_jobs = len(new_jobs)
    log.info("discovery: %d total, %d new, %d duplicates",
              summary.jobs_discovered, summary.new_jobs, summary.duplicates)

    # Scoring pulls from the real backlog (every unscored job in the DB),
    # not just what was newly discovered this run - see
    # Database.get_unscored_jobs for why. `limit=0` means unlimited.
    #
    # title_keywords (config/preferences.yaml target_titles) pre-filters the
    # backlog before it ever reaches Claude scoring - see get_unscored_jobs
    # docstring. Without this, a discovery source scoped to whole company
    # job boards (e.g. Greenhouse's "every open req") buries the handful of
    # relevant titles under hundreds of engineering/product/support roles
    # that would otherwise each cost a real scoring call only to score near
    # zero (observed for real: 2026-09-21, 240 jobs scored, highest score 62).
    title_keywords = settings.preferences.get("target_titles") or None
    # exclude_titles (config/preferences.yaml) vetoes a target_titles match
    # when the title also looks like an engineering/technical role that
    # merely supports the target function rather than performs it - see
    # get_unscored_jobs docstring.
    exclude_keywords = settings.preferences.get("exclude_titles") or None
    effective_limit = None if not limit else limit
    backlog_size = db.count_unscored_jobs(title_keywords=title_keywords, exclude_keywords=exclude_keywords)
    jobs_to_score = db.get_unscored_jobs(
        limit=effective_limit, title_keywords=title_keywords, exclude_keywords=exclude_keywords
    )
    if effective_limit is not None and backlog_size > len(jobs_to_score):
        log.info("--limit %d: scoring %d of %d jobs in the title-filtered unscored backlog (rest carry over to a future run)",
                  limit, len(jobs_to_score), backlog_size)
    else:
        log.info("scoring all %d jobs in the title-filtered unscored backlog", len(jobs_to_score))

    # --- Matching / scoring ---
    analyses: list[FitAnalysis] = []
    job_by_key = {j.dedup_key: j for j in jobs_to_score}

    # Built once and reused for both scoring and resume generation below -
    # both need the same Claude provider and the same profile texts, and
    # building/reading either twice per run is wasted work.
    provider = None
    profile_texts: dict[str, str] = {}
    if not dry_run:
        provider = build_provider(settings.claude_provider, settings.anthropic_api_key)
        profile_texts = load_profile_texts(cfg.PROFILE_DIR)

    if jobs_to_score and not dry_run:
        analyses = score_jobs(provider, jobs_to_score, profile_texts, settings.scoring)
        for analysis in analyses:
            db.save_fit_analysis(analysis)
    elif jobs_to_score and dry_run:
        log.info("dry-run: skipping Claude-based scoring (%d backlog jobs would be scored)", len(jobs_to_score))

    summary.jobs_scored = len(analyses)
    for analysis in analyses:
        job = job_by_key[analysis.job_dedup_key]
        if analysis.classification == "PRIORITY":
            summary.priority.append((job, analysis))
        elif analysis.classification == "APPLY":
            summary.apply.append((job, analysis))
        elif analysis.classification == "CONSIDER":
            summary.consider.append((job, analysis))

    # --- Resume generation (score >= auto_build_threshold, not in dry-run) ---
    changed_paths: list[str] = []
    if not dry_run:
        auto_build_threshold = settings.scoring.get("auto_build_threshold", 70)
        for job, analysis in select_jobs_to_build(summary, auto_build_threshold):
            try:
                paths = _generate_resume_for_job(provider, job, analysis, profile_texts, log, db)
                changed_paths.extend(paths)
                summary.resumes_generated += 1
            except Exception as e:  # noqa: BLE001
                log.error("resume generation failed for %s @ %s: %s", job.title, job.company, e, exc_info=True)
                summary.qa_failures += 1

    # --- Daily report ---
    finished_at = datetime.now(timezone.utc)
    summary.finished_at = finished_at.isoformat()
    summary.duration_seconds = time.monotonic() - t0
    report_path = write_daily_report(summary, cfg.OUTPUT_DIR)
    log.info("wrote daily report: %s", report_path)
    if report_path.exists():
        changed_paths.append(str(report_path.relative_to(cfg.PROJECT_ROOT)))

    db.record_run(started_at.isoformat(), finished_at.isoformat(), dry_run, summary.as_dict())

    # --- Daily email digest --- saved to disk, not sent here: the actual
    # send is a separate 7am scheduled task (app/send_digest.py) so the
    # email lands at 7am regardless of this run's own 1am schedule - see
    # app/notifications/email.py's module docstring. Never in dry-run:
    # same category as a git push - see --dry-run's help text "Do NOT ...
    # modify production state."
    if dry_run:
        log.info("dry-run: not saving daily email digest")
    else:
        digest_path = save_pending_digest(summary, cfg.OUTPUT_DIR, settings.tracker_url)
        log.info("saved pending email digest: %s", digest_path)

    # --- Git commit/push ---
    if dry_run:
        log.info("dry-run: not committing or pushing to git")
    elif not settings.git_push:
        log.info("GIT_PUSH=false: results kept locally, not committing or pushing")
    elif not changed_paths:
        log.info("no meaningful changes this run - not committing")
    else:
        try:
            if has_changes(cfg.PROJECT_ROOT):
                commit_and_push(
                    cfg.PROJECT_ROOT,
                    changed_paths,
                    f"job-hunt: {summary.run_date.isoformat()} daily run",
                )
        except GitError as e:
            log.error("git operation failed - all generated output preserved locally: %s", e)
            return 3

    log.info("run complete: %s", summary.as_dict())
    return 0


def _generate_resume_for_job(
    provider, job: Job, analysis: FitAnalysis, profile_texts: dict, log, db: Database
) -> list[str]:
    resume_content = build_resume(provider, job, analysis, profile_texts)
    qa_result = check_resume(provider, resume_content, profile_texts)

    job_dir = (
        cfg.OUTPUT_DIR / "jobs" / f"{job.discovered_date:%Y}" / f"{job.discovered_date:%m}"
        / f"{job.discovered_date.isoformat()}" / job.slug
    )
    job_dir.mkdir(parents=True, exist_ok=True)

    (job_dir / "job.md").write_text(
        f"# {job.title} @ {job.company}\n\nSource: {job.source}\nURL: {job.source_url}\n"
        f"Location: {job.location}\n\n## Description\n\n{job.description}\n",
        encoding="utf-8",
    )
    (job_dir / "fit-analysis.md").write_text(
        f"# Fit Analysis\n\nScore: {analysis.score} ({analysis.classification})\n"
        f"Confidence: {analysis.confidence}\n\n## Strengths\n" +
        "\n".join(f"- {s}" for s in analysis.strengths) +
        "\n\n## Gaps\n" + "\n".join(f"- {g}" for g in analysis.gaps) +
        f"\n\n## Interview Story\n\n{analysis.interview_story}\n"
        f"\n## Recommendation\n\n{analysis.recommendation}\n",
        encoding="utf-8",
    )
    (job_dir / "qa.md").write_text(
        f"# Resume QA\n\nResult: {'PASS' if qa_result.passed else 'FAIL'}\n\n"
        + "\n".join(f"- {issue}" for issue in qa_result.issues),
        encoding="utf-8",
    )

    written: list[str] = [
        str((job_dir / "job.md").relative_to(cfg.PROJECT_ROOT)),
        str((job_dir / "fit-analysis.md").relative_to(cfg.PROJECT_ROOT)),
        str((job_dir / "qa.md").relative_to(cfg.PROJECT_ROOT)),
    ]

    if qa_result.passed:
        resume_path = job_dir / "resume.docx"
        render_resume_docx(resume_content, resume_path)
        written.append(str(resume_path.relative_to(cfg.PROJECT_ROOT)))

        cover_letter = resume_content.get("cover_letter")
        if cover_letter:
            cl_path = job_dir / "cover-letter.docx"
            render_cover_letter_docx(cover_letter, cl_path)
            written.append(str(cl_path.relative_to(cfg.PROJECT_ROOT)))
    else:
        log.warning("resume QA FAILED for %s @ %s: %s", job.title, job.company, qa_result.issues)
        # Per spec: do not label approved, do not overwrite anything, but
        # preserve the failed artifact (job.md/fit-analysis.md/qa.md above)
        # for debugging. No resume.docx is written.

    db.save_resume_record(
        job.dedup_key, str(job_dir), qa_result.passed, qa_result.issues,
        datetime.now(timezone.utc).isoformat(),
    )

    return written


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    if args.test_source:
        settings = cfg.Settings.load()
        return run_test_source(args.test_source, settings)

    return run(dry_run=args.dry_run, limit=args.limit)


if __name__ == "__main__":
    sys.exit(main())
