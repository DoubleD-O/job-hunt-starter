"""Pydantic data models shared across the job-hunt pipeline."""
from __future__ import annotations

import hashlib
import re
from datetime import date, datetime, timezone
from typing import Optional
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic import BaseModel, Field


def slugify(value: str) -> str:
    value = value.strip().lower()
    value = re.sub(r"[^a-z0-9]+", "-", value)
    return re.sub(r"-+", "-", value).strip("-")


# Query params known to be tracking noise, not part of a job's identity -
# stripped from canonical_url_key. Deliberately NOT the whole query string:
# some job boards put the actual unique job identifier in the query rather
# than the path (e.g. Greenhouse-hosted Stripe/Fireblocks career pages use
# https://stripe.com/jobs/search?gh_jid=8172487, where gh_jid *is* the job).
# Stripping the entire query string there made every job at that company
# hash to the same canonical_url_key, so dedupe_and_insert's
# "OR canonical_url_key = ?" check treated all-but-the-first as duplicates -
# found 2026-09-21: Stripe and Fireblocks had 1 job stored each despite 664
# and 72 genuinely open reqs respectively.
_TRACKING_PARAM_RE = re.compile(r"^utm(_\w+)?$|^(ref|gh_src|source)$", re.IGNORECASE)


class Job(BaseModel):
    """A single job posting, normalized across sources."""

    source: str
    source_id: str
    source_url: str
    title: str
    company: str
    location: Optional[str] = None
    remote_status: Optional[str] = None
    employment_type: Optional[str] = None
    description: str = ""
    salary: Optional[str] = None
    currency: Optional[str] = None
    posted_date: Optional[date] = None
    discovered_date: date = Field(default_factory=date.today)

    @property
    def dedup_key(self) -> str:
        """Stable hash for deduplication: source + source_id first, since
        that's the strongest signal a source can give us."""
        raw = f"{self.source}:{self.source_id}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    @property
    def canonical_url_key(self) -> str:
        """Normalizes a job URL for cross-source dedup: strips known
        tracking params (see _TRACKING_PARAM_RE) but keeps any other query
        param, since some job boards encode the actual job identity there."""
        parts = urlsplit(self.source_url)
        kept_params = sorted(
            (k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
            if not _TRACKING_PARAM_RE.match(k)
        )
        normalized = urlunsplit((
            parts.scheme, parts.netloc, parts.path.rstrip("/"),
            urlencode(kept_params), "",
        ))
        return hashlib.sha256(normalized.encode("utf-8")).hexdigest()

    @property
    def fuzzy_key(self) -> str:
        """Secondary safeguard dedup key: normalized company + title +
        location. Deliberately coarse — used only as a fallback, never to
        silently discard a role that might genuinely be distinct."""
        norm = lambda s: re.sub(r"[^a-z0-9]+", "", (s or "").lower())
        raw = f"{norm(self.company)}|{norm(self.title)}|{norm(self.location)}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    @property
    def slug(self) -> str:
        return slugify(f"{self.company}-{self.title}")


class FitAnalysis(BaseModel):
    """Structured output of the Job Fit Agent."""

    job_dedup_key: str
    score: int = Field(ge=0, le=100)
    confidence: str  # "HIGH" | "MEDIUM" | "LOW"
    classification: str  # PRIORITY | APPLY | CONSIDER | STRETCH | IGNORE
    strengths: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    interview_story: str = ""
    resume_emphasis: list[str] = Field(default_factory=list)
    recommendation: str = ""
    analyzed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @staticmethod
    def classify(score: int, thresholds: dict[str, int]) -> str:
        if score >= thresholds["priority"]:
            return "PRIORITY"
        if score >= thresholds["apply"]:
            return "APPLY"
        if score >= thresholds["consider"]:
            return "CONSIDER"
        if score >= thresholds["stretch"]:
            return "STRETCH"
        return "IGNORE"


class QAResult(BaseModel):
    """Output of the Resume QA Agent."""

    passed: bool
    issues: list[str] = Field(default_factory=list)
    checked_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
