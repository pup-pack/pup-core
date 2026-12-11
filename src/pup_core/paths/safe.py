"""Safe repository-relative path handling."""

import os
from pathlib import Path, PureWindowsPath
from typing import NoReturn

from pup_core.base.errors import UnsafePathError
from pup_core.paths.traverse import (
    TraversalResult,
    is_link,
    validate_unlinked_root,
    walk_tree,
)

__all__ = ["safe_repo_path", "strict_repo_path", "validate_tree_boundaries"]


def safe_repo_path(root: Path, relative_path: str | Path) -> Path:
    """Resolve a repository-relative path without allowing escape."""
    root = root.resolve()
    candidate_input = Path(relative_path)

    if candidate_input.is_absolute():
        raise UnsafePathError(candidate_input)

    candidate = (root / candidate_input).resolve()

    try:
        candidate.relative_to(root)
    except ValueError as exc:
        raise UnsafePathError(candidate) from exc

    return candidate


def _reject(path: Path, reason: str) -> NoReturn:
    """Raise the established public error with a useful strict-validation reason."""
    raise UnsafePathError(path, reason=reason)


def _has_marker(directory: Path) -> bool:
    """Recognize even dangling or invalid repository metadata conservatively."""
    try:
        (directory / ".git").lstat()
        return True
    except FileNotFoundError:
        # Bare/separate Git directories and worktree administration directories
        # also contain metadata that must not be crossed.
        return (directory / "HEAD").is_file() and (
            ((directory / "objects").is_dir() and (directory / "refs").is_dir())
            or (
                (directory / "commondir").is_file() and (directory / "gitdir").is_file()
            )
        )


def strict_repo_path(root: Path, relative_path: str | Path) -> Path:
    """Validate a literal relative path without crossing links or repositories.

    Unlike safe_repo_path, reject traversal components, the root itself, Git
    metadata, and linked or nested-repository ancestors. Missing final paths
    are permitted. This validates boundaries, not authorization or tracked
    status. For recursive operations also call validate_tree_boundaries.
    Revalidate immediately before mutation; these checks are not race-proof.
    """
    raw = os.fspath(relative_path)
    path = Path(raw)
    windows = PureWindowsPath(raw)
    if not raw or "\0" in raw or path == Path("."):
        _reject(path, "repository root or empty path")
    if path.is_absolute() or windows.drive or windows.root:
        _reject(path, "absolute, drive-relative, or rooted path")
    if ".." in path.parts:
        _reject(path, "parent traversal component")
    if any(part.casefold() == ".git" for part in path.parts):
        _reject(path, "Git metadata")
    if os.name == "nt" and any(
        os.path.isreserved(part) or part.casefold() == "git~1" for part in path.parts
    ):
        _reject(path, "ambiguous Windows path component")
    try:
        root = validate_unlinked_root(root)
        if not root.is_dir():
            _reject(root, "root is not a directory")
        current = root
        for part in path.parts:
            current /= part
            try:
                if is_link(current):
                    _reject(current, "symbolic link or directory junction")
            except FileNotFoundError:
                continue
            if current.is_dir() and _has_marker(current):
                _reject(current, "nested repository boundary")
        return safe_repo_path(root, path)
    except (OSError, ValueError) as exc:
        _reject(path, str(exc))


def validate_tree_boundaries(tree: Path | TraversalResult) -> TraversalResult:
    """Reject a tree containing metadata, nested repos, links or unreadable paths.

    Reuse the returned snapshot for measurement to avoid another traversal.
    This is stricter than walk_tree, which records rather than rejects issues.
    """
    result = walk_tree(tree) if isinstance(tree, Path) else tree
    if any(part.casefold() == ".git" for part in result.root.parts):
        _reject(result.root, "Git metadata")
    if result.errors or result.skipped:
        issue = (result.errors + result.skipped)[0]
        _reject(result.root / issue.path, issue.reason)
    paths = {entry.path for entry in result.entries}
    for entry in result.entries:
        if entry.path.name.casefold() == ".git":
            _reject(result.root / entry.path, "Git metadata or nested repository")
        if entry.path.name == "HEAD" and any(
            all(entry.path.parent / name in paths for name in names)
            for names in (("objects", "refs"), ("commondir", "gitdir"))
        ):
            _reject(result.root / entry.path.parent, "bare repository metadata")
    return result
