"""Lever discovery adapter.

Uses Lever's public, unauthenticated postings API:
https://api.lever.co/v0/postings/{company}?mode=json
`company` is the slug Lever uses in a company's public job board URL.
"""
from __future__ import annotations

from datetime import date, datetime

import requests

from app.discovery.base import JobSource, SourceUnavailableError
from app.models import Job

API_BASE = "https://api.lever.co/v0/postings"
REQUEST_TIMEOUT_SECONDS = 15


class LeverSource(JobSource):
    name = "lever"

    def discover_jobs(self) -> list[Job]:
        companies: list[str] = self.config.get("companies", [])
        if not companies:
            raise SourceUnavailableError("no companies configured in config/sources.yaml")

        jobs: list[Job] = []
        for company in companies:
            jobs.extend(self._discover_for_company(company))
        return jobs

    def _discover_for_company(self, company: str) -> list[Job]:
        try:
            resp = requests.get(
                f"{API_BASE}/{company}",
                params={"mode": "json"},
                timeout=REQUEST_TIMEOUT_SECONDS,
                headers={"User-Agent": "job-hunt/1.0 (legitimate public API use)"},
            )
        except requests.RequestException as e:
            raise SourceUnavailableError(f"network error fetching {company}: {e}") from e

        if resp.status_code == 404:
            return []
        if resp.status_code != 200:
            raise SourceUnavailableError(f"lever API returned {resp.status_code} for {company}")

        raw_jobs = resp.json()
        if not isinstance(raw_jobs, list):
            return []
        return [self._to_job(raw, company) for raw in raw_jobs]

    def _to_job(self, raw: dict, company: str) -> Job:
        categories = raw.get("categories", {}) or {}
        posted_date = None
        created_at = raw.get("createdAt")
        if created_at:
            try:
                posted_date = datetime.fromtimestamp(created_at / 1000).date()
            except (ValueError, OSError, OverflowError):
                posted_date = None

        return Job(
            source=self.name,
            source_id=str(raw.get("id")),
            source_url=raw.get("hostedUrl", ""),
            title=raw.get("text", "").strip(),
            company=company,
            location=categories.get("location"),
            employment_type=categories.get("commitment"),
            description=raw.get("descriptionPlain", "") or "",
            posted_date=posted_date,
            discovered_date=date.today(),
        )
