"""Generates the daily run report: output/reports/daily/YYYY-MM-DD.md"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from app.models import FitAnalysis, Job


@dataclass
class RunSummary:
    run_date: date
    started_at: str
    finished_at: str
    jobs_discovered: int = 0
    new_jobs: int = 0
    duplicates: int = 0
    jobs_scored: int = 0
    priority: list[tuple[Job, FitAnalysis]] = field(default_factory=list)
    apply: list[tuple[Job, FitAnalysis]] = field(default_factory=list)
    consider: list[tuple[Job, FitAnalysis]] = field(default_factory=list)
    resumes_generated: int = 0
    qa_failures: int = 0
    source_failures: list[str] = field(default_factory=list)
    duration_seconds: float = 0.0

    def as_dict(self) -> dict:
        return {
            "run_date": self.run_date.isoformat(),
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "jobs_discovered": self.jobs_discovered,
            "new_jobs": self.new_jobs,
            "duplicates": self.duplicates,
            "jobs_scored": self.jobs_scored,
            "priority_count": len(self.priority),
            "apply_count": len(self.apply),
            "consider_count": len(self.consider),
            "resumes_generated": self.resumes_generated,
            "qa_failures": self.qa_failures,
            "source_failures": self.source_failures,
            "duration_seconds": self.duration_seconds,
        }


def _job_line(job: Job, analysis: FitAnalysis) -> str:
    return f"- **{job.title}** at **{job.company}** — score {analysis.score} ({job.source_url})"


def render_daily_report(summary: RunSummary) -> str:
    lines = [
        f"# Job Hunt — {summary.run_date.isoformat()}",
        "",
        "## Summary",
        "",
        f"Run: {summary.started_at} → {summary.finished_at} ({summary.duration_seconds:.1f}s)",
        "",
        f"Jobs discovered: {summary.jobs_discovered}",
        f"New: {summary.new_jobs}",
        f"Duplicates: {summary.duplicates}",
        f"Jobs scored: {summary.jobs_scored}",
        f"Priority: {len(summary.priority)}",
        f"Apply: {len(summary.apply)}",
        f"Consider: {len(summary.consider)}",
        f"Resumes generated: {summary.resumes_generated}",
        f"QA failures: {summary.qa_failures}",
    ]

    if summary.source_failures:
        lines.append(f"Source failures: {', '.join(summary.source_failures)}")

    lines.append("")

    for label, bucket in (("Priority Opportunities", summary.priority),
                           ("Apply Opportunities", summary.apply),
                           ("Consider Opportunities", summary.consider)):
        if not bucket:
            continue
        lines.append(f"## {label}")
        lines.append("")
        for job, analysis in bucket:
            lines.append(_job_line(job, analysis))
        lines.append("")

    return "\n".join(lines)


def write_daily_report(summary: RunSummary, output_dir: Path) -> Path:
    reports_dir = output_dir / "reports" / "daily"
    reports_dir.mkdir(parents=True, exist_ok=True)
    path = reports_dir / f"{summary.run_date.isoformat()}.md"
    path.write_text(render_daily_report(summary), encoding="utf-8")
    return path
