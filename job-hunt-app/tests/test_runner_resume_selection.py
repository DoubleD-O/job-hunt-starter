from datetime import date

from app.models import FitAnalysis, Job
from app.reports.daily import RunSummary
from app.runner import select_jobs_to_build


def _job(company: str) -> Job:
    return Job(
        source="greenhouse",
        source_id=company,
        source_url=f"https://example.com/{company}",
        title="Some Role",
        company=company,
    )


def _analysis(job: Job, score: int, classification: str) -> FitAnalysis:
    return FitAnalysis(
        job_dedup_key=job.dedup_key,
        score=score,
        confidence="HIGH",
        classification=classification,
    )


def _summary_with(*scored: tuple[str, int, str]) -> RunSummary:
    summary = RunSummary(run_date=date.today(), started_at="", finished_at="")
    for company, score, classification in scored:
        job = _job(company)
        pair = (job, _analysis(job, score, classification))
        if classification == "PRIORITY":
            summary.priority.append(pair)
        elif classification == "APPLY":
            summary.apply.append(pair)
        elif classification == "CONSIDER":
            summary.consider.append(pair)
    return summary


def test_consider_tier_job_above_threshold_is_selected():
    # Real bug fixed 2026-09-16: CONSIDER-tier jobs (70-79) were never
    # selected for resume generation even though config/scoring.yaml's
    # auto_build_threshold (70) - matching the top-level CLAUDE.md
    # standing fit >= 70 rule - says they should be.
    summary = _summary_with(("Acme", 72, "CONSIDER"))
    selected = select_jobs_to_build(summary, auto_build_threshold=70)
    assert [job.company for job, _ in selected] == ["Acme"]


def test_consider_tier_job_below_threshold_is_excluded():
    summary = _summary_with(("Acme", 65, "CONSIDER"))
    # 65 shouldn't actually land in .consider given real classify() bounds,
    # but the selector itself should still filter on the raw score, not
    # trust the caller's tier bucket.
    selected = select_jobs_to_build(summary, auto_build_threshold=70)
    assert selected == []


def test_priority_and_apply_still_selected():
    summary = _summary_with(
        ("Priority Co", 95, "PRIORITY"),
        ("Apply Co", 85, "APPLY"),
    )
    selected = select_jobs_to_build(summary, auto_build_threshold=70)
    assert {job.company for job, _ in selected} == {"Priority Co", "Apply Co"}


def test_raising_threshold_above_consider_excludes_consider_tier():
    # If auto_build_threshold is ever raised above CONSIDER's lower bound,
    # CONSIDER jobs below the new threshold must drop out even though
    # they're still nominally "in" the CONSIDER tier list.
    summary = _summary_with(("Acme", 75, "CONSIDER"))
    selected = select_jobs_to_build(summary, auto_build_threshold=80)
    assert selected == []
