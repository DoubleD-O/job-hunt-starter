"""Keyword-based discovery adapter via Adzuna's public job-search API.

Unlike greenhouse.py/lever.py (which require already knowing a company's
board token), Adzuna is queried by keyword (the `what` param) and location
(country code), so discovery isn't capped to a hand-picked company
allowlist - this is what replaces that allowlist for broad coverage.

Notes from testing against the real API:
- Default (relevance) sort is required - adding sort_by=date was observed
  to surface irrelevant-but-recent postings (a word in `what` merely
  appearing in the job description) ahead of genuinely on-target roles.

Credentials come from the environment (ADZUNA_APP_ID / ADZUNA_APP_KEY via
.env), never from config/sources.yaml - see app/config.py's secrets rule.
Query terms, country, and pagination live in config/sources.yaml's `search`
section, deliberately a short curated list rather than one query per
preferences.yaml target_titles entry - Adzuna's free tier is ~1,000 calls/
month (~33/day), and one call is spent per query per page per run.

Docs: https://api.adzuna.com/v1/api/jobs/{country}/search/{page}
"""
from __future__ import annotations

import html
import logging
import os
import re
from datetime import date, datetime

import requests

from app.discovery.base import JobSource, SourceUnavailableError
from app.models import Job

API_BASE = "https://api.adzuna.com/v1/api/jobs"
REQUEST_TIMEOUT_SECONDS = 15
DEFAULT_RESULTS_PER_PAGE = 50
DEFAULT_MAX_PAGES = 1
DEFAULT_COUNTRY = "sg"

logger = logging.getLogger("job_hunt.discovery.search")


def _strip_html(raw_html: str) -> str:
    text = re.sub(r"<[^>]+>", " ", raw_html or "")
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


class SearchSource(JobSource):
    """Keyword-based discovery via a permitted search API. Named "search"
    (not "adzuna") in config/sources.yaml and the registry so a future
    provider swap wouldn't require renaming the config section - there's
    only one implementation (Adzuna) today."""

    name = "search"

    def discover_jobs(self) -> list[Job]:
        app_id = os.environ.get("ADZUNA_APP_ID")
        app_key = os.environ.get("ADZUNA_APP_KEY")
        if not app_id or not app_key:
            raise SourceUnavailableError(
                "ADZUNA_APP_ID / ADZUNA_APP_KEY not set in the environment (.env) - "
                "the search source needs them"
            )

        queries: list[str] = self.config.get("queries", [])
        if not queries:
            raise SourceUnavailableError("no queries configured in config/sources.yaml (search.queries)")

        country = self.config.get("country", DEFAULT_COUNTRY)
        results_per_page = self.config.get("results_per_page", DEFAULT_RESULTS_PER_PAGE)
        max_pages = self.config.get("max_pages", DEFAULT_MAX_PAGES)

        jobs: list[Job] = []
        for query in queries:
            jobs.extend(
                self._discover_for_query(app_id, app_key, country, query, results_per_page, max_pages)
            )
        return jobs

    def _discover_for_query(
        self, app_id: str, app_key: str, country: str, query: str,
        results_per_page: int, max_pages: int,
    ) -> list[Job]:
        jobs: list[Job] = []
        for page in range(1, max_pages + 1):
            url = f"{API_BASE}/{country}/search/{page}"
            try:
                resp = requests.get(
                    url,
                    params={
                        "app_id": app_id,
                        "app_key": app_key,
                        "what": query,
                        "results_per_page": results_per_page,
                        "content-type": "application/json",
                    },
                    timeout=REQUEST_TIMEOUT_SECONDS,
                    headers={"User-Agent": "job-hunt/1.0 (legitimate public API use)"},
                )
            except requests.RequestException as e:
                raise SourceUnavailableError(
                    f"network error searching '{query}' page {page}: {e}"
                ) from e

            if resp.status_code != 200:
                raise SourceUnavailableError(
                    f"adzuna API returned {resp.status_code} for query '{query}' page {page}"
                )

            payload = resp.json()
            raw_jobs = payload.get("results", [])
            if not raw_jobs:
                break  # no more pages for this query
            jobs.extend(self._to_job(raw, query) for raw in raw_jobs)
        return jobs

    def _to_job(self, raw: dict, query: str) -> Job:
        company_obj = raw.get("company")
        company = (company_obj or {}).get("display_name") or "unknown"

        location_obj = raw.get("location")
        location = (location_obj or {}).get("display_name")

        posted_date = None
        created = raw.get("created")
        if created:
            try:
                posted_date = datetime.fromisoformat(created.replace("Z", "+00:00")).date()
            except ValueError:
                posted_date = None

        salary = None
        salary_min = raw.get("salary_min")
        salary_max = raw.get("salary_max")
        if salary_min or salary_max:
            salary = f"{salary_min or ''}-{salary_max or ''}".strip("-")

        return Job(
            source=self.name,
            source_id=str(raw.get("id")),
            source_url=raw.get("redirect_url", ""),
            title=(raw.get("title") or "").strip(),
            company=company,
            location=location,
            employment_type=raw.get("contract_time") or raw.get("contract_type"),
            description=_strip_html(raw.get("description", "")),
            salary=salary,
            posted_date=posted_date,
            discovered_date=date.today(),
        )
