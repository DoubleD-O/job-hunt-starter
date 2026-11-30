from datetime import date
from unittest.mock import Mock, patch

from app.models import FitAnalysis, Job
from app.notifications.email import (
    clear_pending_digest,
    load_pending_digest,
    render_email_html,
    render_email_subject,
    save_pending_digest,
    send_email,
)
from app.reports.daily import RunSummary


def _job(title: str, company: str) -> Job:
    return Job(
        source="search",
        source_id=title,
        source_url=f"https://example.com/{title}",
        title=title,
        company=company,
    )


def _analysis(score: int, classification: str) -> FitAnalysis:
    return FitAnalysis(
        job_dedup_key="x",
        score=score,
        confidence="HIGH",
        classification=classification,
    )


def _mock_response(status_code: int, text: str = ""):
    resp = Mock()
    resp.status_code = status_code
    resp.text = text
    return resp


def test_render_email_subject_with_opportunities():
    summary = RunSummary(run_date=date(2026, 10, 9), started_at="", finished_at="")
    summary.priority = [(_job("Finance Director", "Acme"), _analysis(85, "PRIORITY"))]
    summary.apply = [(_job("FP&A Manager", "Beta"), _analysis(72, "APPLY"))]
    subject = render_email_subject(summary)
    assert "1 Priority" in subject
    assert "1 Apply" in subject
    assert "0 Consider" in subject


def test_render_email_subject_nothing_new():
    summary = RunSummary(run_date=date(2026, 10, 9), started_at="", finished_at="")
    assert render_email_subject(summary) == "Job Hunt 2026-10-09: nothing new today"


def test_render_email_html_includes_job_links_and_scores():
    summary = RunSummary(run_date=date(2026, 10, 9), started_at="", finished_at="")
    summary.priority = [(_job("Finance Director", "Acme"), _analysis(85, "PRIORITY"))]
    html = render_email_html(summary)
    assert "Finance Director" in html
    assert "Acme" in html
    assert "score 85" in html
    assert "https://example.com/Finance Director" in html


def test_render_email_html_empty_summary_says_nothing_found():
    summary = RunSummary(run_date=date(2026, 10, 9), started_at="", finished_at="")
    html = render_email_html(summary)
    assert "No Priority/Apply/Consider opportunities" in html


@patch("app.notifications.email.requests.post")
def test_send_email_success(mock_post):
    mock_post.return_value = _mock_response(200)
    result = send_email(api_key="key", email_to="you@example.com", email_from="x", subject="s", html="<p>h</p>")
    assert result is True
    mock_post.assert_called_once()
    _, kwargs = mock_post.call_args
    assert kwargs["json"] == {"from": "x", "to": "you@example.com", "subject": "s", "html": "<p>h</p>"}
    assert kwargs["headers"]["Authorization"] == "Bearer key"


def test_send_email_missing_credentials_skips_without_raising():
    assert send_email(api_key=None, email_to=None, email_from="x", subject="s", html="h") is False
    assert send_email(api_key="key", email_to=None, email_from="x", subject="s", html="h") is False


@patch("app.notifications.email.requests.post")
def test_send_email_api_error_returns_false_not_raise(mock_post):
    mock_post.return_value = _mock_response(403, "forbidden")
    result = send_email(api_key="key", email_to="you@example.com", email_from="x", subject="s", html="h")
    assert result is False


@patch("app.notifications.email.requests.post")
def test_send_email_network_error_returns_false_not_raise(mock_post):
    import requests
    mock_post.side_effect = requests.RequestException("network down")
    result = send_email(api_key="key", email_to="you@example.com", email_from="x", subject="s", html="h")
    assert result is False


def test_save_load_clear_pending_digest_roundtrip(tmp_path):
    summary = RunSummary(run_date=date(2026, 10, 9), started_at="", finished_at="")
    summary.priority = [(_job("Finance Director", "Acme"), _analysis(85, "PRIORITY"))]

    path = save_pending_digest(summary, tmp_path)
    assert path.exists()

    loaded = load_pending_digest(tmp_path, date(2026, 10, 9))
    assert loaded is not None
    assert loaded["run_date"] == "2026-10-09"
    assert "Finance Director" in loaded["html"]
    assert loaded["subject"] == render_email_subject(summary)

    clear_pending_digest(tmp_path, date(2026, 10, 9))
    assert load_pending_digest(tmp_path, date(2026, 10, 9)) is None


def test_load_pending_digest_missing_returns_none(tmp_path):
    assert load_pending_digest(tmp_path, date(2026, 10, 9)) is None


def test_clear_pending_digest_missing_file_does_not_raise(tmp_path):
    clear_pending_digest(tmp_path, date(2026, 10, 9))  # must not raise


def test_render_email_html_links_tracker_only_when_configured():
    summary = RunSummary(run_date=date(2026, 10, 9), started_at="", finished_at="")
    assert "tracker" not in render_email_html(summary).lower()
    html = render_email_html(summary, tracker_url="https://claude.ai/artifact/abc")
    assert '<a href="https://claude.ai/artifact/abc">' in html


def test_save_pending_digest_carries_tracker_link(tmp_path):
    summary = RunSummary(run_date=date(2026, 10, 9), started_at="", finished_at="")
    save_pending_digest(summary, tmp_path, tracker_url="https://claude.ai/artifact/abc")
    assert "https://claude.ai/artifact/abc" in load_pending_digest(tmp_path, date(2026, 10, 9))["html"]
