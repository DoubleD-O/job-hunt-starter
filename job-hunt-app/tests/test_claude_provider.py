from unittest.mock import Mock, patch

from app.claude_provider import ClaudeCodeProvider


@patch("app.claude_provider.subprocess.run")
@patch("app.claude_provider.shutil.which", return_value="/usr/local/bin/claude")
def test_complete_sends_prompt_via_stdin_not_argv(mock_which, mock_run):
    mock_run.return_value = Mock(returncode=0, stdout='{"ok": true}\n', stderr="")

    provider = ClaudeCodeProvider(model="claude-sonnet-5")
    result = provider.complete("system", "user with unicode: \u2192 arrow")

    assert result == '{"ok": true}'
    call_args, call_kwargs = mock_run.call_args
    command = call_args[0]

    # The prompt must never appear as a command-line argument (job
    # description text is semi-trusted external content - see module
    # docstring on why argv injection must be avoided).
    assert not any("system" in str(arg) and "user with unicode" in str(arg) for arg in command)
    assert call_kwargs["input"] == "system\n\nuser with unicode: \u2192 arrow"

    # Must explicitly force UTF-8 - Windows defaults text-mode subprocess
    # I/O to the legacy console codepage, which can't encode real Unicode
    # content (this broke a real run - see the arrow character above).
    assert call_kwargs["encoding"] == "utf-8"


@patch("app.claude_provider.subprocess.run")
@patch("app.claude_provider.shutil.which", return_value="C:\\npm\\claude.CMD")
@patch("app.claude_provider.os.name", "nt")
def test_windows_routes_through_cmd_wrapper(mock_which, mock_run):
    mock_run.return_value = Mock(returncode=0, stdout="ok", stderr="")

    provider = ClaudeCodeProvider(model="claude-sonnet-5")
    provider.complete("sys", "user")

    command = mock_run.call_args[0][0]
    # npm-installed CLIs resolve to a .CMD wrapper on Windows, which raw
    # CreateProcess (shell=False) cannot execute directly - see module
    # docstring. Must be routed through cmd.exe /c as separate argv tokens
    # (not a joined string, to keep argument quoting safe).
    assert command[:3] == ["cmd", "/c", "claude"]


@patch("app.claude_provider.subprocess.run")
@patch("app.claude_provider.shutil.which", return_value="/usr/local/bin/claude")
def test_complete_raises_on_nonzero_exit(mock_which, mock_run):
    mock_run.return_value = Mock(returncode=1, stdout="", stderr="auth error")

    provider = ClaudeCodeProvider(model="claude-sonnet-5")
    try:
        provider.complete("sys", "user")
        assert False, "expected RuntimeError"
    except RuntimeError as e:
        assert "auth error" in str(e)


@patch("app.claude_provider.shutil.which", return_value=None)
def test_missing_cli_raises_clear_error(mock_which):
    try:
        ClaudeCodeProvider()
        assert False, "expected RuntimeError"
    except RuntimeError as e:
        assert "claude" in str(e).lower()
