"""Safety-sensitive Git facts from real indexes and HEAD trees."""

import os
from pathlib import Path
import subprocess

import pytest

from pup_core.base.errors import GitInspectionError
from pup_core.inspect import git_strict
from pup_core.inspect.git import inspect_git
from pup_core.inspect.git_strict import inspect_repository, inspect_tracked_paths
from tests.conftest import git


def test_empty_and_invalid(repository: Path, tmp_path: Path) -> None:
    result = inspect_tracked_paths(repository)
    assert result.index_paths == result.head_paths == frozenset()
    child = tmp_path / "child"
    child.mkdir()
    with pytest.raises(GitInspectionError, match="Expected repository root"):
        inspect_repository(child)
    with pytest.raises(GitInspectionError):
        inspect_repository(tmp_path / "missing")


def test_index_head_and_ignored_states(repository: Path) -> None:
    for name in ("changed", "removed", "ignored"):
        (repository / name).write_text("original")
    git(repository, "add", ".")
    git(repository, "commit", "-qm", "initial")
    (repository / "changed").write_text("modified")
    (repository / ".gitignore").write_text("ignored\nnot-tracked\n")
    (repository / "not-tracked").write_text("ignored")
    (repository / "untracked").write_text("untracked")
    git(repository, "rm", "--cached", "removed")
    (repository / "added").write_text("staged")
    git(repository, "add", "added")
    result = inspect_tracked_paths(repository)
    assert result.is_tracked("ignored")
    assert result.is_tracked("changed")
    assert result.is_tracked("added")
    assert not result.is_tracked("removed")
    assert result.intersects("removed")  # HEAD covers staged deletion.
    assert not result.intersects("not-tracked")
    assert not result.intersects("untracked")


def test_exact_names_and_components(repository: Path) -> None:
    names = ["folder/ spaced ünicode.txt", "folder/prefix", "quote'file"]
    if os.name != "nt":
        names += ['quote"file', "trailing ", "line\nbreak", "back\\slash"]
    for name in names:
        path = repository / name
        path.parent.mkdir(exist_ok=True)
        path.write_text("data")
    git(repository, "add", ".")
    result = inspect_tracked_paths(repository)
    assert result.index_paths == frozenset(names)
    assert inspect_git(repository).tracked_files == frozenset(names)
    assert result.contains_tracked("folder")
    assert result.intersects("folder")
    assert not result.intersects("fold")
    assert not result.intersects("folder/prefix-extra")
    assert result.contains_tracked(".")
    assert result.intersects("FOLDER/PREFIX")
    assert not inspect_tracked_paths(repository, case_sensitive=True).intersects(
        "FOLDER/PREFIX"
    )
    with pytest.raises(ValueError):
        result.intersects("../outside")


def test_missing_git_and_command_failure(repository: Path, monkeypatch) -> None:
    with monkeypatch.context() as patch:
        patch.setattr(git_strict.shutil, "which", lambda _: None)
        with pytest.raises(GitInspectionError, match="unavailable"):
            inspect_tracked_paths(repository)

    def fail(*args, **kwargs):
        return subprocess.CompletedProcess(args, 128, b"", b"index unreadable")

    monkeypatch.setattr(git_strict.subprocess, "run", fail)
    with pytest.raises(GitInspectionError, match="index unreadable"):
        inspect_tracked_paths(repository)


def test_environment_cannot_redirect(
    repository: Path, tmp_path: Path, monkeypatch
) -> None:
    (repository / "mine").write_text("data")
    git(repository, "add", "mine")
    other = tmp_path / "other"
    other.mkdir()
    git(other, "init", "-q")
    monkeypatch.setenv("GIT_DIR", str(other / ".git"))
    monkeypatch.setenv("GIT_WORK_TREE", str(other))
    monkeypatch.setenv("GIT_INDEX_FILE", str(other / ".git" / "index"))
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "core.worktree")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", str(other))
    assert inspect_tracked_paths(repository).is_tracked("mine")


def test_worktree_and_submodule(repository: Path, tmp_path: Path) -> None:
    (repository / "file").write_text("data")
    git(repository, "add", "file")
    git(repository, "commit", "-qm", "initial")
    oid = git(repository, "rev-parse", "HEAD").strip()
    git(repository, "update-index", "--add", "--cacheinfo", f"160000,{oid},module")
    result = inspect_tracked_paths(repository)
    assert result.submodules == frozenset({"module"})
    assert result.intersects("module/child")
    assert not result.intersects("modules")
    worktree = tmp_path / "linked worktree"
    git(repository, "worktree", "add", "--detach", str(worktree))
    result = inspect_tracked_paths(worktree)
    assert result.repository.is_worktree
    assert result.repository.root == worktree.resolve()
    assert result.is_tracked("file")


def test_corrupt_head_fails(repository: Path) -> None:
    (repository / ".git" / "HEAD").write_text("broken\n")
    with pytest.raises(GitInspectionError):
        inspect_tracked_paths(repository)


def test_missing_index_is_not_confused_with_missing_head_protection(
    repository: Path,
) -> None:
    (repository / "file").write_text("data")
    git(repository, "add", "file")
    git(repository, "commit", "-qm", "initial")
    (repository / ".git" / "index").unlink()
    result = inspect_tracked_paths(repository)
    assert not result.index_paths
    assert result.intersects("file")


def test_corrupt_index_fails(repository: Path) -> None:
    (repository / ".git" / "index").write_bytes(b"invalid index")
    with pytest.raises(GitInspectionError):
        inspect_tracked_paths(repository)


def test_timeout_is_failure(repository: Path, monkeypatch) -> None:
    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired("git", 30)

    monkeypatch.setattr(git_strict.subprocess, "run", timeout)
    with pytest.raises(GitInspectionError, match="timed out"):
        inspect_repository(repository)


def test_unusual_filename_bytes_are_not_normalized() -> None:
    names = [b" leading", b"trailing ", b"a\rb", b"a\nb", b'quote"name']
    data = b"".join(b"100644 " + b"a" * 40 + b" 0\t" + name + b"\0" for name in names)
    paths, _ = git_strict._entries(data, index=True)
    assert paths == frozenset(os.fsdecode(name) for name in names)
    with pytest.raises(GitInspectionError, match="Truncated"):
        git_strict._entries(data[:-1], index=True)


def test_on_disk_worktree_redirection_is_rejected(repository: Path) -> None:
    other = repository / "elsewhere"
    other.mkdir()
    git(repository, "config", "core.worktree", str(other))
    with pytest.raises(GitInspectionError, match="Expected repository root"):
        inspect_repository(repository)
