import os
from unittest.mock import Mock, patch

from app.discovery.ashby import AshbySource
from app.discovery.base import SourceUnavailableError
from app.discovery.greenhouse import GreenhouseSource
from app.discovery.lever import LeverSource
from app.discovery.registry import build_enabled_sources, discover_all
from app.discovery.search import SearchSource


def _mock_response(status_code: int, json_data):
    resp = Mock()
    resp.status_code = status_code
    resp.json.return_value = json_data
    return resp


@patch("app.discovery.greenhouse.requests.get")
def test_greenhouse_parses_real_shaped_response(mock_get):
    mock_get.return_value = _mock_response(200, {
        "jobs": [
            {
                "id": 12345,
                "title": "APAC Finance Director",
                "absolute_url": "https://job-boards.greenhouse.io/acme/jobs/12345",
                "location": {"name": "Singapore"},
                "content": "<p>Own the <b>regional</b> FP&amp;A cycle.</p>",
                "updated_at": "2026-09-01T10:00:00-00:00",
            }
        ]
    })
    source = GreenhouseSource({"companies": ["acme"]})
    jobs = source.discover_jobs()

    assert len(jobs) == 1
    job = jobs[0]
    assert job.title == "APAC Finance Director"
    assert job.source == "greenhouse"
    assert job.source_id == "acme:12345"
    assert "regional FP&A cycle" in job.description
    assert "<p>" not in job.description
    assert job.location == "Singapore"


@patch("app.discovery.greenhouse.requests.get")
def test_greenhouse_404_returns_empty_not_error(mock_get):
    mock_get.return_value = _mock_response(404, {})
    source = GreenhouseSource({"companies": ["nonexistent-company"]})
    assert source.discover_jobs() == []


def test_greenhouse_no_companies_configured_raises_unavailable():
    source = GreenhouseSource({"companies": []})
    try:
        source.discover_jobs()
        assert False, "expected SourceUnavailableError"
    except SourceUnavailableError:
        pass


@patch("app.discovery.lever.requests.get")
def test_lever_parses_real_shaped_response(mock_get):
    mock_get.return_value = _mock_response(200, [
        {
            "id": "abc-123",
            "text": "Senior FP&A Manager",
            "hostedUrl": "https://jobs.lever.co/beta/abc-123",
            "categories": {"location": "Singapore", "commitment": "Full-time"},
            "descriptionPlain": "Support the regional forecasting cycle.",
            "createdAt": 1756713600000,
        }
    ])
    source = LeverSource({"companies": ["beta"]})
    jobs = source.discover_jobs()

    assert len(jobs) == 1
    assert jobs[0].source_id == "abc-123"
    assert jobs[0].location == "Singapore"


def test_ashby_reports_unavailable_not_a_crash():
    source = AshbySource({})
    try:
        source.discover_jobs()
        assert False, "expected SourceUnavailableError"
    except SourceUnavailableError:
        pass
    # safe_discover() must convert this to an empty list, not propagate
    assert source.safe_discover() == []


@patch.dict(os.environ, {"ADZUNA_APP_ID": "test-id", "ADZUNA_APP_KEY": "test-key"})
@patch("app.discovery.search.requests.get")
def test_search_parses_real_shaped_adzuna_response(mock_get):
    mock_get.return_value = _mock_response(200, {
        "results": [
            {
                "id": 5897961618,
                "title": "Finance Director (Manufacturing Finance)",
                "redirect_url": "https://www.adzuna.sg/details/5897961618",
                "company": {"display_name": "HRnetOne"},
                "location": {"display_name": "Singapore"},
                "description": "Lead finance across multiple manufacturing sites.",
                "created": "2026-09-25T13:53:41Z",
                "salary_min": 2160,
                "salary_max": 3120,
                "contract_time": "full_time",
            }
        ]
    })
    source = SearchSource({"country": "sg", "queries": ["finance director"], "max_pages": 1})
    jobs = source.discover_jobs()

    assert len(jobs) == 1
    job = jobs[0]
    assert job.source == "search"
    assert job.source_id == "5897961618"
    assert job.title == "Finance Director (Manufacturing Finance)"
    assert job.company == "HRnetOne"
    assert job.location == "Singapore"
    assert job.salary == "2160-3120"


@patch.dict(os.environ, {}, clear=True)
def test_search_missing_credentials_raises_unavailable():
    source = SearchSource({"queries": ["finance director"]})
    try:
        source.discover_jobs()
        assert False, "expected SourceUnavailableError"
    except SourceUnavailableError:
        pass


@patch.dict(os.environ, {"ADZUNA_APP_ID": "test-id", "ADZUNA_APP_KEY": "test-key"})
def test_search_no_queries_configured_raises_unavailable():
    source = SearchSource({"queries": []})
    try:
        source.discover_jobs()
        assert False, "expected SourceUnavailableError"
    except SourceUnavailableError:
        pass


@patch.dict(os.environ, {"ADZUNA_APP_ID": "test-id", "ADZUNA_APP_KEY": "test-key"})
@patch("app.discovery.search.requests.get")
def test_search_stops_paginating_on_empty_page(mock_get):
    mock_get.side_effect = [
        _mock_response(200, {"results": [{
            "id": 1, "title": "Finance Director", "redirect_url": "https://x",
            "company": {"display_name": "Acme"}, "location": {"display_name": "Singapore"},
            "description": "...", "created": "2026-09-25T13:53:41Z",
        }]}),
        _mock_response(200, {"results": []}),
    ]
    source = SearchSource({"country": "sg", "queries": ["finance director"], "max_pages": 3})
    jobs = source.discover_jobs()

    assert len(jobs) == 1
    assert mock_get.call_count == 2  # page 1 (1 result), page 2 (empty -> stop, no page 3 call)


def test_build_enabled_sources_respects_config():
    sources = build_enabled_sources({
        "greenhouse": {"enabled": True, "companies": ["acme"]},
        "lever": {"enabled": False},
        "ashby": {"enabled": False},
        "search": {"enabled": False},
    })
    names = {s.name for s in sources}
    assert names == {"greenhouse"}


@patch("app.discovery.greenhouse.requests.get")
def test_discover_all_one_source_failing_does_not_break_others(mock_get):
    mock_get.side_effect = Exception("network is down")
    jobs = discover_all({
        "greenhouse": {"enabled": True, "companies": ["acme"]},
    })
    # Should not raise - source failure is isolated and logged.
    assert jobs == []
