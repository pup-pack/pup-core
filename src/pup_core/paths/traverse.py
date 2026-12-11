"""Read-only, non-link-following traversal and logical size measurement."""

from dataclasses import dataclass
import os
from pathlib import Path
import stat
from typing import Literal

__all__ = [
    "LogicalSize",
    "PathIssue",
    "TraversalResult",
    "TreeEntry",
    "is_link",
    "measure_logical_size",
    "validate_unlinked_root",
    "walk_tree",
]


@dataclass(frozen=True)
class PathIssue:
    """A path whose inspection failed or was deliberately excluded."""

    path: Path
    reason: str


@dataclass(frozen=True)
class TreeEntry:
    """An observed entry; paths are relative to the inspected root."""

    path: Path
    kind: Literal["file", "directory", "link", "other"]
    logical_bytes: int | None


@dataclass(frozen=True)
class TraversalResult:
    """One filesystem snapshot, including failures and excluded links."""

    root: Path
    entries: tuple[TreeEntry, ...]
    errors: tuple[PathIssue, ...]
    skipped: tuple[PathIssue, ...]


@dataclass(frozen=True)
class LogicalSize:
    """Logical bytes, never physical allocation; unknown totals are None."""

    logical_bytes: int | None
    known_bytes: int
    unknown_entries: int
    errors: tuple[PathIssue, ...]
    skipped: tuple[PathIssue, ...]


def is_link(path: Path) -> bool:
    """Recognize symbolic links and Windows directory junctions."""
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or path.is_junction()


def validate_unlinked_root(root: Path) -> Path:
    """Reject linked ancestors before resolution can erase that information."""
    root = root.expanduser().absolute()
    # Inspect top down so even an ancestor link is never traversed first.
    for path in reversed((root, *root.parents)):
        if is_link(path):
            raise ValueError(f"Linked path is not supported: {path}")
    return root


def walk_tree(root: Path) -> TraversalResult:
    """Inspect a file or tree once, without following links or junctions.

    The root entry is Path('.'). Files contribute st_size; directories
    contribute zero. Links and special files have unknown sizes. Failures are
    recorded, and independent entries continue. No deletion is authorized.
    """
    root = root.expanduser().absolute()
    entries: list[TreeEntry] = []
    errors: list[PathIssue] = []
    skipped: list[PathIssue] = []
    try:
        validate_unlinked_root(root)
    except (OSError, ValueError) as exc:
        return TraversalResult(root, (), (PathIssue(root, str(exc)),), ())

    pending = [root]
    while pending:
        path = pending.pop()
        relative = path.relative_to(root)
        try:
            info = path.lstat()
            if stat.S_ISLNK(info.st_mode) or path.is_junction():
                entries.append(TreeEntry(relative, "link", None))
                skipped.append(PathIssue(relative, "Linked entry not followed"))
            elif stat.S_ISDIR(info.st_mode):
                entries.append(TreeEntry(relative, "directory", 0))
                with os.scandir(path) as children:
                    pending.extend(
                        sorted(
                            (Path(child.path) for child in children),
                            key=lambda child: child.name,
                            reverse=True,
                        )
                    )
            elif stat.S_ISREG(info.st_mode):
                entries.append(TreeEntry(relative, "file", info.st_size))
            else:
                entries.append(TreeEntry(relative, "other", None))
                skipped.append(PathIssue(relative, "Special file not measured"))
        except OSError as exc:
            errors.append(PathIssue(relative, str(exc)))

    return TraversalResult(root, tuple(entries), tuple(errors), tuple(skipped))


def measure_logical_size(tree: Path | TraversalResult) -> LogicalSize:
    """Measure a path or reuse a traversal without walking it again.

    Count each hard-link name separately. Sparse/compressed files contribute
    logical length, not allocated blocks. Incomplete totals are None; known_bytes
    is only a subtotal. Linked content is excluded and makes the total unknown.
    """
    result = walk_tree(tree) if isinstance(tree, Path) else tree
    known = sum(entry.logical_bytes or 0 for entry in result.entries)
    unknown = sum(entry.logical_bytes is None for entry in result.entries)
    unknown += len(result.errors)
    return LogicalSize(
        None if unknown else known, known, unknown, result.errors, result.skipped
    )
