import pytest

from app import config as cfg


def test_settings_load_reads_real_config_files():
    settings = cfg.Settings.load()
    assert "greenhouse" in settings.sources
    assert settings.scoring["classification_thresholds"]["priority"] == 90
    assert settings.preferences["timezone"]


def test_scoring_weights_sum_to_100():
    settings = cfg.Settings.load()
    weights = settings.scoring["weights"]
    assert sum(weights.values()) == 100


def test_validate_for_run_flags_missing_secrets(monkeypatch):
    # Explicit provider="api" rather than relying on env absence - a real
    # .env on disk (e.g. CLAUDE_PROVIDER=claude_code for local interactive
    # testing) must not make this test's outcome environment-dependent.
    monkeypatch.setenv("CLAUDE_PROVIDER", "api")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("GITHUB_REPO", raising=False)
    settings = cfg.Settings.load()
    problems = settings.validate_for_run(dry_run=False)
    assert any("ANTHROPIC_API_KEY" in p for p in problems)
    assert any("GITHUB_REPO" in p for p in problems)


def test_validate_for_run_dry_run_ignores_missing_secrets(monkeypatch):
    monkeypatch.setenv("CLAUDE_PROVIDER", "api")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("GITHUB_REPO", raising=False)
    settings = cfg.Settings.load()
    problems = settings.validate_for_run(dry_run=True)
    assert problems == []


def test_validate_for_run_claude_code_provider_does_not_need_api_key(monkeypatch):
    monkeypatch.setenv("CLAUDE_PROVIDER", "claude_code")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setenv("GITHUB_REPO", "git@github.com:example/repo.git")
    monkeypatch.setenv("RESEND_API_KEY", "key")
    monkeypatch.setenv("EMAIL_TO", "you@example.com")
    settings = cfg.Settings.load()
    problems = settings.validate_for_run(dry_run=False)
    assert problems == []


def test_load_yaml_raises_on_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        cfg._load_yaml(tmp_path / "does-not-exist.yaml")


def test_git_push_false_drops_the_github_repo_warning(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    monkeypatch.setenv("RESEND_API_KEY", "key")
    monkeypatch.setenv("EMAIL_TO", "you@example.com")
    monkeypatch.delenv("GITHUB_REPO", raising=False)
    monkeypatch.setenv("GIT_PUSH", "false")
    settings = cfg.Settings.load()
    assert settings.git_push is False
    assert settings.validate_for_run(dry_run=False) == []
    monkeypatch.setenv("GIT_PUSH", "true")
    assert any("GITHUB_REPO" in p for p in cfg.Settings.load().validate_for_run(dry_run=False))
