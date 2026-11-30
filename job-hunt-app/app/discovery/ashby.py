"""Ashby discovery adapter — NOT YET IMPLEMENTED.

Honest stub: rather than faking functionality, this adapter always reports
itself unavailable so the pipeline logs it and continues, per the "mark
unavailable and continue" requirement. Ashby does expose a public job-board
API (https://jobs.ashbyhq.com/{company} + an API endpoint); implement this
the same way as greenhouse.py / lever.py when a real target company on
Ashby is identified and this is prioritized.
"""
from __future__ import annotations

from app.discovery.base import JobSource, SourceUnavailableError
from app.models import Job


class AshbySource(JobSource):
    name = "ashby"

    def discover_jobs(self) -> list[Job]:
        raise SourceUnavailableError("ashby adapter not yet implemented")
