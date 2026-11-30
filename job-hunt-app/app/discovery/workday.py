"""Workday discovery adapter — NOT YET IMPLEMENTED.

Workday public career-site JSON endpoints vary per-tenant and require
per-company reverse-engineering of their public (but undocumented) CXS API.
Rather than guess at a fragile implementation, this stub honestly reports
itself unavailable. Implement per-company when a real target company on
Workday is identified, verifying the specific endpoint is intended for
public/anonymous read access (no auth bypass) before relying on it.
"""
from __future__ import annotations

from app.discovery.base import JobSource, SourceUnavailableError
from app.models import Job


class WorkdaySource(JobSource):
    name = "workday"

    def discover_jobs(self) -> list[Job]:
        raise SourceUnavailableError("workday adapter not yet implemented")
