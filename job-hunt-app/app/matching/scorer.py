"""Orchestrates the Job Fit Agent: loads profile files, evaluates jobs,
applies classification thresholds from config/scoring.yaml."""
from __future__ import annotations

import logging
from pathlib import Path

from app.claude_provider import ClaudeProvider
from app.matching.claude_matcher import evaluate_job
from app.models import FitAnalysis, Job

logger = logging.getLogger("job_hunt.matching.scorer")

PROFILE_FILES = [
    "career-history.md",
    "achievements.md",
    "skills.md",
    "target-roles.md",
    "preferences.md",
]


def load_profile_texts(profile_dir: Path) -> dict[str, str]:
    texts: dict[str, str] = {}
    for filename in PROFILE_FILES:
        path = profile_dir / filename
        if path.exists():
            texts[filename] = path.read_text(encoding="utf-8")
        else:
            logger.warning("profile file missing: %s", path)
    return texts


def score_jobs(
    provider: ClaudeProvider,
    jobs: list[Job],
    profile_texts: dict[str, str],
    scoring_config: dict,
) -> list[FitAnalysis]:
    thresholds = scoring_config["classification_thresholds"]

    analyses: list[FitAnalysis] = []
    for job in jobs:
        try:
            analysis = evaluate_job(provider, job, profile_texts, thresholds)
            analyses.append(analysis)
        except Exception as e:  # noqa: BLE001 - one bad analysis must not kill the run
            logger.error("fit analysis failed for job %s (%s at %s): %s",
                         job.dedup_key, job.title, job.company, e, exc_info=True)
    return analyses
