"""Git commit/push wrapper. Uses conventional `git` via subprocess - not an
autonomous agent with broad tool access, just the application running a
fixed, narrow set of git commands it needs.
"""
from __future__ import annotations

import logging
import subprocess
from pathlib import Path

logger = logging.getLogger("job_hunt.github")


class GitError(Exception):
    pass


def _run_git(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    result = subprocess.run(
        ["git", *args], cwd=str(cwd), capture_output=True, text=True, timeout=60,
    )
    return result


def has_changes(repo_dir: Path) -> bool:
    # Scoped to `.` (repo_dir itself), not the whole repository - this
    # project can live as a subdirectory of a larger repo (see
    # CLAUDE.md "What this is") where, in
    # the Docker deployment, only this subdirectory + .git are mounted
    # into the container. An unscoped `git status` would report every file
    # elsewhere in the parent repo as "deleted" purely because they're not
    # visible in this container's filesystem - not a real change.
    result = _run_git(["status", "--porcelain", "--", "."], repo_dir)
    if result.returncode != 0:
        raise GitError(f"git status failed: {result.stderr}")
    return bool(result.stdout.strip())


def commit_and_push(repo_dir: Path, paths: list[str], message: str) -> bool:
    """Stages the given paths, commits, and pushes. Returns True if a commit
    was made (False if there was nothing to commit — never creates an empty
    commit). Raises GitError on failure; the caller is responsible for
    preserving local output and not deleting anything if this raises."""
    add_result = _run_git(["add", *paths], repo_dir)
    if add_result.returncode != 0:
        raise GitError(f"git add failed: {add_result.stderr}")

    status_result = _run_git(["status", "--porcelain", "--", "."], repo_dir)
    if not status_result.stdout.strip():
        logger.info("no changes to commit")
        return False

    commit_result = _run_git(["commit", "-m", message], repo_dir)
    if commit_result.returncode != 0:
        raise GitError(f"git commit failed: {commit_result.stderr}")

    push_result = _run_git(["push"], repo_dir)
    if push_result.returncode != 0:
        # Per spec: preserve output locally, record the failure, don't delete
        # anything, exit with a useful error. The commit itself already
        # happened locally, so nothing generated is lost.
        raise GitError(f"git push failed (commit succeeded locally): {push_result.stderr}")

    logger.info("committed and pushed: %s", message)
    return True
