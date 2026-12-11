"""Strict repository membership and deterministic recursive discovery."""

from dataclasses import dataclass
import os
from pathlib import Path

from pup_core.base.errors import GitInspectionError, RepositoryDetectionError
from pup_core.inspect.git_strict import GitRepository, inspect_repository
from pup_core.paths.traverse import PathIssue, is_link, validate_unlinked_root

__all__ = ["RepositoryDiscovery", "detect_git_repository", "discover_repositories"]


@dataclass(frozen=True)
class RepositoryDiscovery:
    """Verified repositories, errors and links deliberately not traversed."""

    root: Path
    repositories: tuple[GitRepository, ...]
    errors: tuple[PathIssue, ...]
    skipped: tuple[PathIssue, ...]


def detect_git_repository(start: Path | None = None) -> GitRepository:
    """Find and verify the nearest enclosing repository, never inventing one.

    Ordinary directories raise RepositoryDetectionError. Invalid metadata or
    unavailable Git raises GitInspectionError. Files may be used as starts.
    A nested repository wins over its parent; linked paths are rejected.
    """
    start = Path.cwd() if start is None else start
    try:
        start = validate_unlinked_root(start)
        if start.is_file():
            start = start.parent
        for candidate in (start, *start.parents):
            try:
                marker = candidate / ".git"
                marker.lstat()
            except FileNotFoundError:
                continue
            if is_link(marker):
                raise RepositoryDetectionError(f"Linked Git metadata: {marker}")
            return inspect_repository(candidate)
    except (OSError, ValueError) as exc:
        raise RepositoryDetectionError(str(exc)) from exc
    raise RepositoryDetectionError(f"Not in a Git repository: {start}")


def discover_repositories(root: Path) -> RepositoryDiscovery:
    """Discover verified Git working trees, pruning all repository boundaries.

    Invalid markers stop descent as well and are recorded as errors. An empty
    successful search has no repositories and no errors. No terminal output.
    """
    root = root.expanduser().absolute()
    repositories: list[GitRepository] = []
    errors: list[PathIssue] = []
    skipped: list[PathIssue] = []
    try:
        validate_unlinked_root(root)
        if not root.is_dir():
            raise ValueError(f"Search root is not a directory: {root}")
    except (OSError, ValueError) as exc:
        return RepositoryDiscovery(root, (), (PathIssue(root, str(exc)),), ())

    pending = [root]
    while pending:
        directory = pending.pop()
        try:
            if is_link(directory):
                skipped.append(PathIssue(directory, "Linked directory not followed"))
                continue
            with os.scandir(directory) as scan:
                entries = sorted(
                    scan, key=lambda entry: (entry.name.casefold(), entry.name)
                )
            if any(
                (entry.name.casefold() if os.name == "nt" else entry.name) == ".git"
                for entry in entries
            ):
                marker = directory / ".git"
                if is_link(marker):
                    raise ValueError(f"Linked Git metadata: {marker}")
                repositories.append(inspect_repository(directory))
                continue
            if {"HEAD", "objects", "refs"}.issubset(entry.name for entry in entries):
                raise ValueError(f"Bare repository is not a working tree: {directory}")
            children: list[Path] = []
            for entry in entries:
                child = Path(entry.path)
                try:
                    if is_link(child):
                        skipped.append(PathIssue(child, "Linked entry not followed"))
                    elif entry.is_dir(follow_symlinks=False):
                        children.append(child)
                except OSError as exc:
                    errors.append(PathIssue(child, str(exc)))
            pending.extend(reversed(children))
        except (OSError, ValueError, GitInspectionError) as exc:
            errors.append(PathIssue(directory, str(exc)))

    return RepositoryDiscovery(
        root,
        tuple(
            sorted(
                repositories,
                key=lambda repo: (
                    repo.root.as_posix().casefold(),
                    repo.root.as_posix(),
                ),
            )
        ),
        tuple(errors),
        tuple(skipped),
    )
