"""Tests for repository detection."""

from pathlib import Path

from pup_core.base.errors import RepositoryDetectionError
import pup_core.inspect.detect as detect_module
import pup_core.inspect.git as git_module


def test_resolve_repository_root_from_child(tmp_path: Path) -> None:
    """Resolve upward to the directory containing .git."""
    (tmp_path / ".git").mkdir()
    child = tmp_path / "src" / "example"
    child.mkdir(parents=True)

    result = detect_module.resolve_repository_root(child)

    assert result == tmp_path.resolve()


def test_resolve_repository_root_rejects_missing_path(tmp_path: Path) -> None:
    """Reject a repository path that does not exist."""
    missing = tmp_path / "missing"

    try:
        detect_module.resolve_repository_root(missing)
    except RepositoryDetectionError as exc:
        assert "does not exist" in str(exc)
    else:
        raise AssertionError("Expected RepositoryDetectionError")


def test_snapshot_repository_files(tmp_path: Path) -> None:
    """Snapshot repository files while excluding generated directories."""
    source = tmp_path / "src" / "example"
    source.mkdir(parents=True)
    (source / "__init__.py").write_text("", encoding="utf-8")
    (tmp_path / "README.md").write_text("Example", encoding="utf-8")

    cache = tmp_path / ".venv"
    cache.mkdir()
    (cache / "ignored.txt").write_text("", encoding="utf-8")

    files = detect_module.snapshot_repository_files(tmp_path)

    assert "README.md" in files
    assert "src/" in files
    assert "src/example/" in files
    assert "src/example/__init__.py" in files
    assert ".venv/ignored.txt" not in files


def test_detect_repository(tmp_path: Path, monkeypatch) -> None:
    """Combine repository, Git, and package facts using one Git query."""
    (tmp_path / ".git").mkdir()

    package = tmp_path / "src" / "example"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text("", encoding="utf-8")

    calls = []

    def record_git(root: Path, *args: str) -> str:
        """Record every Git query during detection."""
        assert root == tmp_path.resolve()
        calls.append(args)
        return "https://github.com/pup-pack/example.git"

    monkeypatch.setattr(git_module, "_run_git", record_git)

    context = detect_module.detect_repository(tmp_path)

    assert context.root == tmp_path.resolve()
    assert context.github_handle == "pup-pack"
    assert context.repo_name == "example"
    assert context.repo_url == "https://github.com/pup-pack/example"
    assert context.site_url == "https://pup-pack.github.io/example/"
    assert context.src_package == "example"
    assert calls == [("config", "--get", "remote.origin.url")]


def test_detection_without_git(tmp_path: Path, monkeypatch) -> None:
    """Plain folders and unavailable Git both retain local file discovery."""
    (tmp_path / "notes.txt").touch()
    monkeypatch.setattr(git_module.shutil, "which", lambda _: None)

    for marker in (False, True):
        if marker:
            (tmp_path / ".git").mkdir()

        context = detect_module.detect_repository(tmp_path)

        assert context.repo_name == tmp_path.name
        assert context.github_handle == context.repo_url == context.site_url == ""
        assert "notes.txt" in context.files
