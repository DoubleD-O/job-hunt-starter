"""Greenhouse discovery adapter.

Uses Greenhouse's public, unauthenticated job-board API — this is the
documented, intended way to read a company's public job postings
programmatically (no login, no scraping, no bypassing anything):
https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs?content=true

`board_token` is the slug Greenhouse uses in a company's public job board
URL, e.g. for https://job-boards.greenhouse.io/anthropic the token is
"anthropic".
"""
from __future__ import annotations

import html
import re
from datetime import date, datetime

import requests

from app.discovery.base import JobSource, SourceUnavailableError
from app.models import Job

API_BASE = "https://boards-api.greenhouse.io/v1/boards"
REQUEST_TIMEOUT_SECONDS = 15


def _strip_html(raw_html: str) -> str:
    text = re.sub(r"<[^>]+>", " ", raw_html or "")
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


class GreenhouseSource(JobSource):
    name = "greenhouse"

    def discover_jobs(self) -> list[Job]:
        companies: list[str] = self.config.get("companies", [])
        if not companies:
            raise SourceUnavailableError("no companies configured in config/sources.yaml")

        jobs: list[Job] = []
        for board_token in companies:
            jobs.extend(self._discover_for_company(board_token))
        return jobs

    def _discover_for_company(self, board_token: str) -> list[Job]:
        url = f"{API_BASE}/{board_token}/jobs"
        try:
            resp = requests.get(
                url,
                params={"content": "true"},
                timeout=REQUEST_TIMEOUT_SECONDS,
                headers={"User-Agent": "job-hunt/1.0 (legitimate public API use)"},
            )
        except requests.RequestException as e:
            raise SourceUnavailableError(f"network error fetching {board_token}: {e}") from e

        if resp.status_code == 404:
            # Company has no public Greenhouse board under this token, or
            # the board is private. Not an error — just nothing to discover.
            return []
        if resp.status_code != 200:
            raise SourceUnavailableError(
                f"greenhouse API returned {resp.status_code} for {board_token}"
            )

        payload = resp.json()
        raw_jobs = payload.get("jobs", [])

        jobs: list[Job] = []
        for raw in raw_jobs:
            jobs.append(self._to_job(raw, board_token))
        return jobs

    def _to_job(self, raw: dict, board_token: str) -> Job:
        location = None
        loc_obj = raw.get("location")
        if isinstance(loc_obj, dict):
            location = loc_obj.get("name")

        posted_date = None
        updated_at = raw.get("updated_at")
        if updated_at:
            try:
                posted_date = datetime.fromisoformat(updated_at.replace("Z", "+00:00")).date()
            except ValueError:
                posted_date = None

        return Job(
            source=self.name,
            source_id=f"{board_token}:{raw['id']}",
            source_url=raw.get("absolute_url", ""),
            title=raw.get("title", "").strip(),
            company=board_token,
            location=location,
            employment_type=None,
            description=_strip_html(raw.get("content", "")),
            posted_date=posted_date,
            discovered_date=date.today(),
        )
