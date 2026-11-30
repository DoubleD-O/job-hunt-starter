"""Loads enabled sources from config and runs discovery across all of them."""
from __future__ import annotations

import logging

from app.discovery.ashby import AshbySource
from app.discovery.base import JobSource
from app.discovery.greenhouse import GreenhouseSource
from app.discovery.lever import LeverSource
from app.discovery.search import SearchSource
from app.discovery.workday import WorkdaySource
from app.models import Job

logger = logging.getLogger("job_hunt.discovery.registry")

SOURCE_CLASSES: dict[str, type[JobSource]] = {
    "greenhouse": GreenhouseSource,
    "lever": LeverSource,
    "ashby": AshbySource,
    "workday": WorkdaySource,
    "search": SearchSource,
}


def build_enabled_sources(sources_config: dict) -> list[JobSource]:
    sources: list[JobSource] = []
    for name, cls in SOURCE_CLASSES.items():
        cfg = sources_config.get(name, {})
        if not cfg.get("enabled", False):
            continue
        sources.append(cls(cfg))
    return sources


def discover_all(sources_config: dict, only: str | None = None) -> list[Job]:
    """Run discovery across all enabled sources (or just `only`, for
    --test-source). Each source's failure is isolated — see
    JobSource.safe_discover."""
    sources = build_enabled_sources(sources_config)
    if only:
        sources = [s for s in sources if s.name == only]
        if not sources:
            # allow testing a source even if it's disabled in config
            cls = SOURCE_CLASSES.get(only)
            if cls is None:
                raise ValueError(f"unknown source: {only}")
            sources = [cls(sources_config.get(only, {}))]

    all_jobs: list[Job] = []
    for source in sources:
        all_jobs.extend(source.safe_discover())
    logger.info("discovery complete: %d total jobs across %d sources", len(all_jobs), len(sources))
    return all_jobs
