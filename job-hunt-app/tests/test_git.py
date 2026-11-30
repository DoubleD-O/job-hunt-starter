import subprocess

import pytest

from app.github.git import GitError, commit_and_push, has_changes


def _run(args, cwd):
    result = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    return result


@pytest.fixture()
def repo_with_remote(tmp_path):
    remote = tmp_path / "remote.git"
    remote.mkdir()
    _run(["init", "--bare"], remote)

    work = tmp_path / "work"
    work.mkdir()
    _run(["init"], work)
    _run(["config", "user.email", "test@example.com"], work)
    _run(["config", "user.name", "Test"], work)
    _run(["remote", "add", "origin", str(remote)], work)

    (work / "README.md").write_text("initial\n", encoding="utf-8")
    _run(["add", "README.md"], work)
    _run(["commit", "-m", "initial commit"], work)
    _run(["push", "-u", "origin", "master"], work)

    return work


def test_has_changes_false_on_clean_repo(repo_with_remote):
    assert has_changes(repo_with_remote) is False


def test_has_changes_true_after_edit(repo_with_remote):
    (repo_with_remote / "README.md").write_text("changed\n", encoding="utf-8")
    assert has_changes(repo_with_remote) is True


def test_commit_and_push_creates_commit_and_pushes(repo_with_remote):
    (repo_with_remote / "output.md").write_text("report\n", encoding="utf-8")
    committed = commit_and_push(repo_with_remote, ["output.md"], "test commit")
    assert committed is True

    log = _run(["log", "-1", "--pretty=%s"], repo_with_remote)
    assert log.stdout.strip() == "test commit"

    remote_log = _run(["log", "-1", "--pretty=%s", "origin/master"], repo_with_remote)
    assert remote_log.stdout.strip() == "test commit"


def test_commit_and_push_no_op_when_nothing_changed(repo_with_remote):
    committed = commit_and_push(repo_with_remote, ["README.md"], "should not happen")
    assert committed is False

    log = _run(["log", "-1", "--pretty=%s"], repo_with_remote)
    assert log.stdout.strip() == "initial commit"


def test_ignores_sibling_files_missing_outside_the_project_subdirectory(tmp_path):
    # Simulates the Docker deployment: this project lives as a
    # subdirectory of a larger repo (see CLAUDE.md), and in that container
    # only the subdirectory + .git are mounted - sibling files elsewhere in
    # the repo are absent from disk entirely, which un-scoped `git status`
    # would misreport as deletions. This bit a real run on 2026-09-15.
    remote = tmp_path / "remote.git"
    remote.mkdir()
    _run(["init", "--bare"], remote)

    work = tmp_path / "work"
    work.mkdir()
    (work / "subproject").mkdir()
    _run(["init"], work)
    _run(["config", "user.email", "test@example.com"], work)
    _run(["config", "user.name", "Test"], work)
    _run(["remote", "add", "origin", str(remote)], work)

    (work / "sibling.md").write_text("outside the subproject\n", encoding="utf-8")
    (work / "subproject" / "file.md").write_text("inside\n", encoding="utf-8")
    _run(["add", "-A"], work)
    _run(["commit", "-m", "initial commit"], work)
    _run(["push", "-u", "origin", "master"], work)

    # Simulate the container's partial mount: the sibling file is simply
    # absent from disk (never staged as a deletion).
    (work / "sibling.md").unlink()

    assert has_changes(work / "subproject") is False

    committed = commit_and_push(work / "subproject", ["file.md"], "should be a no-op")
    assert committed is False
    log = _run(["log", "-1", "--pretty=%s"], work)
    assert log.stdout.strip() == "initial commit"


def test_commit_and_push_raises_gits_error_for_bad_remote(tmp_path):
    work = tmp_path / "work-no-remote"
    work.mkdir()
    _run(["init"], work)
    _run(["config", "user.email", "test@example.com"], work)
    _run(["config", "user.name", "Test"], work)
    (work / "a.md").write_text("x\n", encoding="utf-8")
    _run(["add", "a.md"], work)
    _run(["commit", "-m", "seed"], work)

    (work / "b.md").write_text("y\n", encoding="utf-8")
    with pytest.raises(GitError):
        commit_and_push(work, ["b.md"], "will fail on push, no remote configured")

    # The commit itself should still have happened locally even though push failed -
    # generated work is never lost on a push failure.
    log = _run(["log", "-1", "--pretty=%s"], work)
    assert log.stdout.strip() == "will fail on push, no remote configured"
