"""Abstraction over how the application talks to Claude for reasoning tasks
(job fit scoring, resume tailoring, QA, market analysis).

Two providers are supported (CLAUDE_PROVIDER env var):
- "api": call the Anthropic API directly with ANTHROPIC_API_KEY.
- "claude_code": shell out to the `claude` CLI once per completion, using
  your Claude subscription (via `claude setup-token` ->
  CLAUDE_CODE_OAUTH_TOKEN) instead of separate API billing.

SCOPE LIMIT on "claude_code": running Claude Code *unattended* (a
background process, no human present, permission checks bypassed) was
blocked by Anthropic's safety/policy layer when this was tried. A single,
foreground, tool-free `claude -p "<prompt>"` call made interactively (a
human present, no `--permission-mode`/`--dangerously-skip-permissions`
flags) works fine - that's what ClaudeCodeProvider does below.

**Do not use CLAUDE_PROVIDER=claude_code for the unattended daily run.**
It needs a live, logged-in `claude` CLI session and a human able to notice
if something goes wrong. Use it only for interactive, supervised runs
(e.g. a human watching `python -m app.runner --limit N`). Point the
scheduled run at CLAUDE_PROVIDER=api instead.
"""
from __future__ import annotations

import logging
import os
import shutil
import subprocess
from abc import ABC, abstractmethod

logger = logging.getLogger("job_hunt.claude_provider")

DEFAULT_MODEL = "claude-sonnet-5"


class ClaudeProvider(ABC):
    @abstractmethod
    def complete(self, system_prompt: str, user_prompt: str, max_tokens: int = 4096) -> str:
        """Return the model's text response for a single-turn prompt."""
        raise NotImplementedError


class AnthropicAPIProvider(ClaudeProvider):
    def __init__(self, api_key: str, model: str = DEFAULT_MODEL):
        try:
            import anthropic
        except ImportError as e:
            raise RuntimeError(
                "The 'anthropic' package is required for CLAUDE_PROVIDER=api. "
                "Install it via requirements.txt."
            ) from e
        self._client = anthropic.Anthropic(api_key=api_key)
        self._model = model

    def complete(self, system_prompt: str, user_prompt: str, max_tokens: int = 4096) -> str:
        response = self._client.messages.create(
            model=self._model,
            max_tokens=max_tokens,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )
        return "".join(block.text for block in response.content if hasattr(block, "text"))


class ClaudeCodeProvider(ClaudeProvider):
    """Shells out to a single, foreground, tool-free `claude -p` call per
    completion. See module docstring for the scope limit — interactive/
    supervised use only, never the unattended scheduled run.

    The prompt is sent via stdin, never as a command-line argument. Job
    description text comes from external, semi-trusted sources (scraped
    job postings) - passing it as an argv element risks Windows cmd.exe
    metacharacter interpretation (e.g. a literal "&" in "Sales & Marketing"
    could be parsed as a command separator) when routed through the cmd.exe
    wrapper Windows needs for npm-installed .CMD shims. Stdin content is
    never parsed by any shell, so this is safe regardless of platform or
    the executable's install mechanism.
    """

    def __init__(self, model: str = DEFAULT_MODEL, timeout_seconds: int = 120):
        resolved = shutil.which("claude")
        if resolved is None:
            raise RuntimeError(
                "CLAUDE_PROVIDER=claude_code requires the `claude` CLI to be "
                "installed and logged in (see `claude setup-token` / `claude login`), "
                "but no `claude` executable was found on PATH."
            )
        self._model = model
        self._timeout_seconds = timeout_seconds
        # On Windows, npm-installed CLIs resolve to a .CMD wrapper script,
        # which raw CreateProcess (what subprocess uses with shell=False)
        # cannot execute directly - it needs to go through cmd.exe /c.
        # Passing this as a list (not a joined string) with shell=False
        # keeps argument quoting safe; only the fixed, trusted argv tokens
        # below ever go through cmd.exe - never the prompt itself (stdin).
        if os.name == "nt":
            self._base_command = ["cmd", "/c", "claude"]
        else:
            self._base_command = [resolved]

    def complete(self, system_prompt: str, user_prompt: str, max_tokens: int = 4096) -> str:
        full_prompt = f"{system_prompt}\n\n{user_prompt}"
        result = subprocess.run(
            [*self._base_command, "-p", "--model", self._model, "--output-format", "text"],
            input=full_prompt,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=self._timeout_seconds,
        )
        if result.returncode != 0:
            raise RuntimeError(f"`claude -p` failed (exit {result.returncode}): {result.stderr.strip()}")
        return result.stdout.strip()


def build_provider(provider_name: str, api_key: str | None, model: str = DEFAULT_MODEL) -> ClaudeProvider:
    if provider_name == "api":
        if not api_key:
            raise RuntimeError("ANTHROPIC_API_KEY is required for CLAUDE_PROVIDER=api")
        return AnthropicAPIProvider(api_key=api_key, model=model)
    if provider_name == "claude_code":
        return ClaudeCodeProvider(model=model)
    raise ValueError(f"unknown CLAUDE_PROVIDER: {provider_name}")
