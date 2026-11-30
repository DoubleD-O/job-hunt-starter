"""Common interface every discovery source adapter must implement.

Sources must only use legitimate, permitted access methods: official APIs,
public job-board APIs, RSS feeds, or other access methods that explicitly
permit automation. A source must never attempt to bypass CAPTCHAs,
authentication, anti-bot systems, robots restrictions, rate limits,
paywalls, or other access controls. If a source can't be accessed
legitimately, it should mark itself unavailable and the pipeline continues
with the remaining sources.
"""
from __future__ import annotations

import logging
from abc import ABC, abstractmethod

from app.models import Job

logger = logging.getLogger("job_hunt.discovery")


class SourceUnavailableError(Exception):
    """Raised by a source to signal it could not run (legitimately) this
    time — the registry catches this, logs it, and continues with other
    sources rather than failing the whole run."""


class JobSource(ABC):
    """Base class for a discovery source adapter."""

    name: str = "base"

    def __init__(self, config: dict):
        self.config = config

    @abstractmethod
    def discover_jobs(self) -> list[Job]:
        """Return normalized Job objects. Raise SourceUnavailableError (not
        a bare exception) if this source legitimately can't be reached this
        run (e.g. network failure, API returning an error) so the caller
        can log-and-continue rather than crash the whole pipeline."""
        raise NotImplementedError

    def safe_discover(self) -> list[Job]:
        """Wrapper the registry calls: never lets one source's failure take
        down the run."""
        try:
            jobs = self.discover_jobs()
            logger.info("source=%s discovered=%d", self.name, len(jobs))
            return jobs
        except SourceUnavailableError as e:
            logger.warning("source=%s unavailable: %s", self.name, e)
            return []
        except Exception as e:  # noqa: BLE001 - deliberate: one bad source must not kill the run
            logger.error("source=%s failed unexpectedly: %s", self.name, e, exc_info=True)
            return []
