from datetime import date
from unittest.mock import patch

from app import config as cfg
from app import send_digest
from app.models import Job, FitAnalysis
from app.notifications.email import load_pending_digest, save_pending_digest
from app.reports.daily import RunSummary


def _summary(run_date: date) -> RunSummary:
    summary = RunSummary(run_date=run_date, started_at="", finished_at="")
    summary.priority = [(
        Job(source="search", source_id="1", source_url="https://example.com/1",
            title="Finance Director", company="Acme"),
        FitAnalysis(job_dedup_key="x", score=90, confidence="HIGH", classification="PRIORITY"),
    )]
    return summary


def _setup(tmp_path, monkeypatch, resend_key="key", email_to="you@example.com"):
    monkeypatch.setattr(cfg, "OUTPUT_DIR", tmp_path / "output")
    monkeypatch.setattr(cfg, "LOGS_DIR", tmp_path / "logs")
    monkeypatch.setenv("RESEND_API_KEY", resend_key or "")
    monkeypatch.setenv("EMAIL_TO", email_to or "")
    monkeypatch.setenv("GITHUB_REPO", "git@github.com:example/repo.git")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")


@patch("app.send_digest.send_email")
def test_main_sends_and_clears_pending_digest(mock_send_email, tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    mock_send_email.return_value = True
    today = date.today()
    save_pending_digest(_summary(today), tmp_path / "output")

    exit_code = send_digest.main()

    assert exit_code == 0
    mock_send_email.assert_called_once()
    assert load_pending_digest(tmp_path / "output", today) is None


@patch("app.send_digest.send_email")
def test_main_no_pending_digest_is_a_noop(mock_send_email, tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    exit_code = send_digest.main()
    assert exit_code == 0
    mock_send_email.assert_not_called()


@patch("app.send_digest.send_email")
def test_main_send_failure_keeps_digest_for_retry(mock_send_email, tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    mock_send_email.return_value = False
    today = date.today()
    save_pending_digest(_summary(today), tmp_path / "output")

    exit_code = send_digest.main()

    assert exit_code == 1
    assert load_pending_digest(tmp_path / "output", today) is not None


@patch("app.send_digest.send_email")
def test_test_flag_sends_test_email_without_a_pending_digest(mock_send_email, tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    monkeypatch.setenv("TRACKER_URL", "https://claude.ai/artifact/abc")
    mock_send_email.return_value = True
    assert send_digest.main(["--test"]) == 0
    _, _, _, subject, html = mock_send_email.call_args.args
    assert subject == "Job Hunt: test email"
    assert "https://claude.ai/artifact/abc" in html


@patch("app.send_digest.send_email")
def test_test_flag_reports_failure(mock_send_email, tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    mock_send_email.return_value = False
    assert send_digest.main(["--test"]) == 1
