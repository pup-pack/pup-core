"""Verified repository discovery, independent failures and boundaries."""

from pathlib import Path

import pytest

from pup_core.base.errors import GitInspectionError, RepositoryDetectionError
from pup_core.inspect import discover
from pup_core.inspect.detect import resolve_repository_root, snapshot_repository_files
from pup_core.inspect.discover import detect_git_repository, discover_repositories
from tests.conftest import git


def test_depth_order_and_nested(tmp_path: Path) -> None:
    roots = [tmp_path / "z", tmp_path / "a" / "deep" / "repo"]
    for root in roots:
        root.mkdir(parents=True)
        git(root, "init", "-q")
    inner = roots[0] / "nested"
    inner.mkdir()
    git(inner, "init", "-q")
    result = discover_repositories(tmp_path)
    assert [repo.root for repo in result.repositories] == list(reversed(roots))
    assert not result.errors
    assert detect_git_repository(inner).root == inner
    assert detect_git_repository(roots[1]).root == roots[1]


def test_ordinary_invalid_and_missing(tmp_path: Path) -> None:
    assert resolve_repository_root(tmp_path) == tmp_path
    with pytest.raises(RepositoryDetectionError, match="Not in"):
        detect_git_repository(tmp_path)
    assert not discover_repositories(tmp_path).errors
    (tmp_path / ".git").mkdir()
    with pytest.raises(GitInspectionError):
        detect_git_repository(tmp_path)
    result = discover_repositories(tmp_path)
    assert not result.repositories
    assert result.errors
    assert discover_repositories(tmp_path / "missing").errors


def test_continue_after_failure(tmp_path: Path, monkeypatch) -> None:
    bad = tmp_path / "bad"
    good = tmp_path / "good"
    bad.mkdir()
    good.mkdir()
    git(good, "init", "-q")
    original = discover.os.scandir

    def scan(path):
        if Path(path) == bad:
            raise PermissionError("denied")
        return original(path)

    monkeypatch.setattr(discover.os, "scandir", scan)
    result = discover_repositories(tmp_path)
    assert [repo.root for repo in result.repositories] == [good]
    assert len(result.errors) == 1
    assert "denied" in result.errors[0].reason


def test_links_and_ancestors(tmp_path: Path) -> None:
    real = tmp_path / "real"
    real.mkdir()
    git(real, "init", "-q")
    link = tmp_path / "link"
    try:
        link.symlink_to(real, target_is_directory=True)
    except OSError:
        pytest.skip("Symbolic links unavailable")
    (real / "child").mkdir()
    assert discover_repositories(link).errors
    assert discover_repositories(link / "child").errors
    result = discover_repositories(tmp_path)
    assert len(result.repositories) == 1
    assert result.skipped


def test_worktree_discovery(repository: Path) -> None:
    git(repository, "commit", "--allow-empty", "-qm", "initial")
    search = repository / "search"
    search.mkdir()
    worktree = search / "worktree"
    git(repository, "worktree", "add", "--detach", str(worktree))
    result = discover_repositories(search)
    assert len(result.repositories) == 1
    assert result.repositories[0].is_worktree


def test_snapshot_prunes_existing_exclusions(tmp_path: Path, monkeypatch) -> None:
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "file.py").write_text("pass")
    (tmp_path / ".venv").mkdir()
    (tmp_path / ".venv" / "file").write_text("hidden")
    original = discover.os.scandir

    def scan(path):
        if Path(path).name == ".venv":
            pytest.fail("Excluded directory was traversed")
        return original(path)

    monkeypatch.setattr(discover.os, "scandir", scan)
    assert snapshot_repository_files(tmp_path) == {"src", "src/", "src/file.py"}


def test_invalid_boundary_does_not_hide_independent_repository(tmp_path: Path) -> None:
    invalid = tmp_path / "invalid"
    (invalid / ".git").mkdir(parents=True)
    nested = invalid / "nested"
    nested.mkdir()
    git(nested, "init", "-q")
    good = tmp_path / "good"
    good.mkdir()
    git(good, "init", "-q")
    result = discover_repositories(tmp_path)
    assert [repo.root for repo in result.repositories] == [good]
    assert len(result.errors) == 1
    assert result.errors[0].path == invalid


def test_file_start_and_file_search_root(repository: Path) -> None:
    file = repository / "file"
    file.write_text("data")
    assert detect_git_repository(file).root == repository
    assert discover_repositories(file).errors


def test_linked_metadata_is_error(tmp_path: Path) -> None:
    repository = tmp_path / "repository"
    repository.mkdir()
    target = tmp_path / "metadata"
    target.mkdir()
    try:
        (repository / ".git").symlink_to(target, target_is_directory=True)
    except OSError:
        pytest.skip("Symbolic links unavailable")
    assert discover_repositories(tmp_path).errors
    with pytest.raises(RepositoryDetectionError, match="Linked Git"):
        detect_git_repository(repository)
