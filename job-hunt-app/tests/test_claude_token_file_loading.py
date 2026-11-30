import importlib
import os

from app import config as cfg


def test_claude_token_file_loaded_when_present_and_pointed_to(tmp_path, monkeypatch):
    token_file = tmp_path / "claude_token.env"
    token_file.write_text("CLAUDE_CODE_OAUTH_TOKEN=test-token-value\n", encoding="utf-8")

    monkeypatch.delenv("CLAUDE_CODE_OAUTH_TOKEN", raising=False)
    monkeypatch.setenv("CLAUDE_TOKEN_FILE", str(token_file))

    importlib.reload(cfg)

    assert os.environ.get("CLAUDE_CODE_OAUTH_TOKEN") == "test-token-value"


def test_missing_claude_token_file_is_a_no_op(monkeypatch, tmp_path):
    monkeypatch.delenv("CLAUDE_CODE_OAUTH_TOKEN", raising=False)
    monkeypatch.setenv("CLAUDE_TOKEN_FILE", str(tmp_path / "does-not-exist.env"))

    # Must not raise - CLAUDE_PROVIDER=api users never have this file.
    importlib.reload(cfg)

    assert os.environ.get("CLAUDE_CODE_OAUTH_TOKEN") is None


def test_unset_claude_token_file_var_is_a_no_op(monkeypatch):
    monkeypatch.delenv("CLAUDE_CODE_OAUTH_TOKEN", raising=False)
    monkeypatch.delenv("CLAUDE_TOKEN_FILE", raising=False)

    importlib.reload(cfg)

    assert os.environ.get("CLAUDE_CODE_OAUTH_TOKEN") is None
