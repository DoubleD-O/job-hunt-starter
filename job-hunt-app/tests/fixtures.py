"""Sample fixture jobs covering the cases called out in the spec: an
obvious excellent match, a reasonable match, a poor match, a deceptive
keyword match, a role with missing salary, a duplicate job, and a role with
conflicting information."""
from __future__ import annotations

from datetime import date

from app.models import Job

EXCELLENT_MATCH = Job(
    source="greenhouse",
    source_id="acme:1001",
    source_url="https://boards.greenhouse.io/acme/jobs/1001",
    title="APAC Finance Director",
    company="acme",
    location="Singapore",
    employment_type="Full-time",
    description=(
        "Own the regional FP&A cycle across APAC markets, partner with the "
        "regional President, lead post-acquisition integration workstreams, "
        "and build Tableau/SQL-driven forecasting models."
    ),
    salary="SGD 220,000 - 260,000",
    currency="SGD",
    posted_date=date(2026, 9, 1),
)

REASONABLE_MATCH = Job(
    source="lever",
    source_id="beta:2002",
    source_url="https://jobs.lever.co/beta/2002",
    title="Senior FP&A Manager, Singapore",
    company="beta",
    location="Singapore",
    description="Support the regional forecasting cycle and management reporting for SEA.",
    posted_date=date(2026, 9, 2),
)

POOR_MATCH = Job(
    source="greenhouse",
    source_id="gamma:3003",
    source_url="https://boards.greenhouse.io/gamma/jobs/3003",
    title="Senior Software Engineer, Backend",
    company="gamma",
    location="Singapore",
    description="Design and build distributed systems in Go and Kubernetes.",
    posted_date=date(2026, 9, 3),
)

DECEPTIVE_KEYWORD_MATCH = Job(
    source="greenhouse",
    source_id="delta:4004",
    source_url="https://boards.greenhouse.io/delta/jobs/4004",
    title="Finance Data Entry Clerk",
    company="delta",
    location="Singapore",
    description=(
        "Entry-level role. Keywords: finance, APAC, strategy, forecasting, "
        "leadership, director. Responsibilities: manual invoice data entry."
    ),
    posted_date=date(2026, 9, 4),
)

MISSING_SALARY = Job(
    source="lever",
    source_id="epsilon:5005",
    source_url="https://jobs.lever.co/epsilon/5005",
    title="Commercial Finance Senior Manager",
    company="epsilon",
    location="Singapore",
    description="Commercial finance partnering for the regional sales org.",
    salary=None,
    posted_date=date(2026, 9, 5),
)

DUPLICATE_OF_EXCELLENT_MATCH = Job(
    source="greenhouse",
    source_id="acme:1001",  # same source+source_id as EXCELLENT_MATCH
    source_url="https://boards.greenhouse.io/acme/jobs/1001",
    title="APAC Finance Director",
    company="acme",
    location="Singapore",
    description="Duplicate fetch of the same posting on a later run.",
    posted_date=date(2026, 9, 1),
)

CONFLICTING_INFORMATION = Job(
    source="lever",
    source_id="zeta:6006",
    source_url="https://jobs.lever.co/zeta/6006",
    title="Regional Finance Director (Remote, Singapore-based)",
    company="zeta",
    location="Hong Kong",  # title says Singapore-based, location field says Hong Kong
    description="Regional Finance Director role, Singapore-based per the title but "
                 "location metadata says Hong Kong - a scoring/fit agent should flag "
                 "this inconsistency as a risk rather than silently picking one.",
    posted_date=date(2026, 9, 6),
)

ALL_FIXTURE_JOBS = [
    EXCELLENT_MATCH,
    REASONABLE_MATCH,
    POOR_MATCH,
    DECEPTIVE_KEYWORD_MATCH,
    MISSING_SALARY,
    DUPLICATE_OF_EXCELLENT_MATCH,
    CONFLICTING_INFORMATION,
]
