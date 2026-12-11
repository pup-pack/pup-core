"""Strict boundaries and measurements never authorize filesystem mutation."""

import os
from pathlib import Path
import subprocess

import pytest

from pup_core.base.errors import UnsafePathError
from pup_core.paths import traverse
from pup_core.paths.safe import (
    safe_repo_path,
    strict_repo_path,
    validate_tree_boundaries,
)
from pup_core.paths.traverse import measure_logical_size, walk_tree


@pytest.mark.parametrize(
    "name",
    [
        "",
        ".",
        "a/..",
        "../other",
        "a/../b",
        ".git",
        ".git/config",
        "C:relative",
        "C:/absolute",
        "\\rooted",
        "//host/share",
        "/absolute",
    ],
)
def test_unsafe_components(tmp_path: Path, name: str) -> None:
    with pytest.raises(UnsafePathError):
        strict_repo_path(tmp_path, name)


def test_valid_and_compatible(tmp_path: Path) -> None:
    assert (
        strict_repo_path(tmp_path, "folder/space ü.txt")
        == tmp_path / "folder" / "space ü.txt"
    )
    # Legacy APIs deliberately permit the root and in-root parent navigation.
    assert safe_repo_path(tmp_path, ".") == tmp_path
    assert safe_repo_path(tmp_path, "folder/../file") == tmp_path / "file"


def test_nested_and_metadata(tmp_path: Path) -> None:
    target = tmp_path / "build"
    nested = target / "nested"
    nested.mkdir(parents=True)
    (nested / ".git").write_text("gitdir: nowhere")
    with pytest.raises(UnsafePathError, match="nested repository"):
        strict_repo_path(tmp_path, "build/nested/file")
    assert strict_repo_path(tmp_path, "build") == target
    with pytest.raises(UnsafePathError, match="metadata"):
        validate_tree_boundaries(target)


def test_bare_metadata(tmp_path: Path) -> None:
    (tmp_path / "HEAD").write_text("ref: refs/heads/main")
    (tmp_path / "objects").mkdir()
    (tmp_path / "refs").mkdir()
    with pytest.raises(UnsafePathError, match="bare"):
        validate_tree_boundaries(tmp_path)


def test_links(tmp_path: Path) -> None:
    inside = tmp_path / "inside"
    inside.mkdir()
    (inside / "file").write_bytes(b"123")
    link = tmp_path / "link"
    try:
        link.symlink_to(inside, target_is_directory=True)
    except OSError:
        pytest.skip("Symbolic links unavailable")
    with pytest.raises(UnsafePathError, match="link"):
        strict_repo_path(tmp_path, "link/file")
    with pytest.raises(UnsafePathError):
        strict_repo_path(link, "file")
    result = walk_tree(tmp_path)
    assert not any(entry.path == Path("link/file") for entry in result.entries)
    size = measure_logical_size(result)
    assert size.logical_bytes is None
    assert size.known_bytes == 3
    assert size.skipped
    with pytest.raises(UnsafePathError):
        validate_tree_boundaries(result)


@pytest.mark.skipif(os.name != "nt", reason="Windows junctions only")
def test_junction(tmp_path: Path) -> None:
    destination = tmp_path / "destination"
    destination.mkdir()
    link = tmp_path / "junction"
    result = subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(link), str(destination)],
        capture_output=True,
        check=False,
    )
    if result.returncode:
        pytest.skip("Junction creation unavailable")
    try:
        with pytest.raises(UnsafePathError):
            strict_repo_path(tmp_path, "junction")
        assert walk_tree(tmp_path).skipped
        assert walk_tree(link).errors
    finally:
        link.rmdir()


def test_measurement_and_snapshot_reuse(tmp_path: Path, monkeypatch) -> None:
    (tmp_path / "nested").mkdir()
    (tmp_path / "nested" / "file").write_bytes(b"1234567")
    (tmp_path / "empty").write_bytes(b"")
    (tmp_path / "empty-dir").mkdir()
    snapshot = validate_tree_boundaries(tmp_path)
    monkeypatch.setattr(
        traverse, "walk_tree", lambda _: pytest.fail("Repeated traversal")
    )
    size = measure_logical_size(snapshot)
    assert size.logical_bytes == size.known_bytes == 7
    assert size.unknown_entries == 0


def test_file_empty_and_missing(tmp_path: Path) -> None:
    assert measure_logical_size(tmp_path).logical_bytes == 0
    file = tmp_path / "file"
    file.write_bytes(b"abc")
    assert measure_logical_size(file).logical_bytes == 3
    unknown = measure_logical_size(tmp_path / "missing")
    assert unknown.logical_bytes is None
    assert unknown.errors


def test_inaccessible_directory(tmp_path: Path, monkeypatch) -> None:
    (tmp_path / "blocked").mkdir()
    (tmp_path / "good").write_bytes(b"123")
    original = traverse.os.scandir

    def scan(path):
        if Path(path).name == "blocked":
            raise PermissionError("denied")
        return original(path)

    monkeypatch.setattr(traverse.os, "scandir", scan)
    snapshot = walk_tree(tmp_path)
    size = measure_logical_size(snapshot)
    assert size.logical_bytes is None
    assert size.known_bytes == 3
    assert "denied" in size.errors[0].reason
    with pytest.raises(UnsafePathError, match="denied"):
        validate_tree_boundaries(snapshot)


def test_hardlinks_count_each_name(tmp_path: Path) -> None:
    original = tmp_path / "one"
    original.write_bytes(b"123")
    try:
        (tmp_path / "two").hardlink_to(original)
    except OSError:
        pytest.skip("Hard links unavailable")
    assert measure_logical_size(tmp_path).logical_bytes == 6


def test_unreadable_file_has_unknown_measurement(tmp_path: Path, monkeypatch) -> None:
    file = tmp_path / "blocked"
    file.write_bytes(b"abc")
    original = Path.lstat

    def lstat(path):
        if path == file:
            raise PermissionError("unreadable file")
        return original(path)

    monkeypatch.setattr(Path, "lstat", lstat)
    result = measure_logical_size(tmp_path)
    assert result.logical_bytes is None
    assert result.unknown_entries == 1
    assert "unreadable file" in result.errors[0].reason


def test_outside_and_dangling_links(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "data").write_text("preserve")
    for name, target in (("external", outside), ("dangling", tmp_path / "missing")):
        try:
            (root / name).symlink_to(target, target_is_directory=True)
        except OSError:
            pytest.skip("Symbolic links unavailable")
        with pytest.raises(UnsafePathError):
            strict_repo_path(root, name)
    snapshot = walk_tree(root)
    assert len(snapshot.skipped) == 2
    assert all(entry.path.name != "data" for entry in snapshot.entries)


@pytest.mark.skipif(os.name != "nt", reason="Windows name aliases")
@pytest.mark.parametrize(
    "name", ["NUL", "COM1", "file:stream", ".git.", ".git ", "git~1/config"]
)
def test_windows_aliases(tmp_path: Path, name: str) -> None:
    with pytest.raises(UnsafePathError):
        strict_repo_path(tmp_path, name)


def test_separate_git_metadata_and_worktree_admin(tmp_path: Path) -> None:
    metadata = tmp_path / "admin"
    metadata.mkdir()
    for name in ("HEAD", "commondir", "gitdir"):
        (metadata / name).write_text("metadata")
    with pytest.raises(UnsafePathError):
        strict_repo_path(tmp_path, "admin/HEAD")
    with pytest.raises(UnsafePathError):
        validate_tree_boundaries(metadata)
    marker = tmp_path / ".git"
    marker.write_text("gitdir: admin")
    with pytest.raises(UnsafePathError):
        validate_tree_boundaries(marker)
