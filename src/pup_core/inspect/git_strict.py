"""Fail-closed, read-only Git repository and tracked-content inspection.

Informational inspect.git remains best-effort. These operations raise
GitInspectionError whenever required facts cannot be established.
"""

from dataclasses import dataclass
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess

from pup_core.base.errors import GitInspectionError

__all__ = [
    "GitRepository",
    "TrackedPaths",
    "inspect_repository",
    "inspect_tracked_paths",
]


@dataclass(frozen=True)
class GitRepository:
    """Verified working-tree root and metadata locations (not bare repos)."""

    root: Path
    git_dir: Path
    common_dir: Path
    is_worktree: bool


@dataclass(frozen=True)
class TrackedPaths:
    """Exact index and HEAD paths, plus conservative intersection queries.

    Queries use index plus HEAD, covering staged deletions and staged additions.
    Submodule entries protect their entire subtree. Matching defaults to case
    insensitive to avoid false negatives on case-insensitive filesystems.
    Callers on a known case-sensitive filesystem may request exact matching.
    """

    repository: GitRepository
    index_paths: frozenset[str]
    head_paths: frozenset[str]
    submodules: frozenset[str]
    case_sensitive: bool = False

    @property
    def protected_paths(self) -> frozenset[str]:
        """Paths present in either the index or HEAD."""
        return self.index_paths | self.head_paths

    def _parts(self, path: str | Path) -> tuple[str, ...]:
        """Validate a relative query and preserve native filename characters."""
        value = Path(path)
        if value.is_absolute() or value.drive or value.root or ".." in value.parts:
            raise ValueError(f"Expected a repository-relative path: {path}")
        return tuple(
            part if self.case_sensitive else part.casefold() for part in value.parts
        )

    def is_tracked(self, path: str | Path) -> bool:
        """Whether the exact path is in the current index (not HEAD-only)."""
        parts = self._parts(path)
        return any(self._parts(item) == parts for item in self.index_paths)

    def contains_tracked(self, path: str | Path) -> bool:
        """Whether the path has strictly descending index or HEAD entries."""
        parts = self._parts(path)
        return any(
            len(other := self._parts(item)) > len(parts)
            and other[: len(parts)] == parts
            for item in self.protected_paths
        )

    def intersects(self, path: str | Path) -> bool:
        """Whether a target equals, contains, or lies under protected content."""
        parts = self._parts(path)
        return any(
            parts[: len(other := self._parts(item))] == other
            or other[: len(parts)] == parts
            for item in self.protected_paths
        )


def _run(
    root: Path, *args: str, allowed: tuple[int, ...] = (0,)
) -> subprocess.CompletedProcess[bytes]:
    """Run Git without inherited repository/index/config redirection."""
    executable = shutil.which("git")
    if executable is None:
        raise GitInspectionError("Git executable is unavailable")
    # WHY: GIT_DIR, GIT_WORK_TREE, GIT_INDEX_FILE, config injection and similar
    # variables must not redirect a safety query. Optional locks/lazy fetches
    # are disabled so these operations do not update repository state.
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.upper().startswith("GIT_")
    }
    env.update(
        GIT_OPTIONAL_LOCKS="0",
        GIT_NO_LAZY_FETCH="1",
        GIT_NO_REPLACE_OBJECTS="1",
        GIT_TERMINAL_PROMPT="0",
    )
    try:
        result = subprocess.run(
            [executable, "-c", "core.fsmonitor=false", *args],
            cwd=root,
            env=env,
            capture_output=True,
            check=False,
            timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise GitInspectionError(f"Git inspection failed in {root}: {exc}") from exc
    if result.returncode not in allowed:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise GitInspectionError(
            f"Git {args[0]} failed in {root} (exit {result.returncode}): {detail}"
        )
    return result


def _path_output(output: bytes) -> Path:
    """Remove only Git's terminating newline, never filename whitespace."""
    return Path(os.fsdecode(output.removesuffix(b"\n")))


def inspect_repository(root: Path) -> GitRepository:
    """Verify that root itself is the intended valid Git working-tree root.

    Subdirectories and ordinary directories are not accepted as roots. Linked
    worktrees are supported. Filesystem-link policy belongs to path validation.
    """
    root = root.expanduser().resolve()
    actual = _path_output(_run(root, "rev-parse", "--show-toplevel").stdout).resolve()
    if actual != root:
        raise GitInspectionError(
            f"Expected repository root {root}; Git reported {actual}"
        )
    git_dir = _path_output(
        _run(root, "rev-parse", "--absolute-git-dir").stdout
    ).resolve()
    common = _path_output(
        _run(root, "rev-parse", "--path-format=absolute", "--git-common-dir").stdout
    ).resolve()
    return GitRepository(root, git_dir, common, git_dir != common)


def _entries(data: bytes, *, index: bool) -> tuple[frozenset[str], frozenset[str]]:
    """Parse NUL-delimited stage/tree records without quoting or normalization."""
    paths: set[str] = set()
    submodules: set[str] = set()
    if data and not data.endswith(b"\0"):
        raise GitInspectionError("Truncated Git filename output")
    for record in data.split(b"\0"):
        if not record:
            continue
        try:
            metadata, name = record.split(b"\t", 1)
            mode, _, stage_or_oid = metadata.split(b" ")
            if index and stage_or_oid not in (b"0", b"1", b"2", b"3"):
                raise ValueError("Invalid index stage")
            spelling = os.fsdecode(name)
            path = PurePosixPath(spelling)
            if (
                not name
                or path.is_absolute()
                or ".." in path.parts
                or path == PurePosixPath(".")
            ):
                raise ValueError("Invalid Git path")
        except ValueError as exc:
            raise GitInspectionError(
                f"Invalid Git filename record: {record!r}"
            ) from exc
        # Store exact Git spelling, not native Path objects whose equality can
        # collapse distinct index names on case-insensitive platforms.
        paths.add(spelling)
        if mode == b"160000":
            submodules.add(spelling)
    return frozenset(paths), frozenset(submodules)


def inspect_tracked_paths(root: Path, *, case_sensitive: bool = False) -> TrackedPaths:
    """Read the index and HEAD, raising on any unavailable required information.

    Unborn branches have an empty HEAD set. Corrupt/unresolvable HEAD is an
    error. This snapshot is not atomic with concurrent index/HEAD changes and
    must be refreshed before potentially destructive operations.
    """
    repository = inspect_repository(root)
    root = repository.root
    index, submodules = _entries(
        _run(root, "ls-files", "--stage", "-z").stdout, index=True
    )
    head = _run(root, "rev-parse", "--verify", "--quiet", "HEAD^{tree}", allowed=(0, 1))
    head_paths: frozenset[str] = frozenset()
    if head.returncode == 0:
        head_paths, head_modules = _entries(
            _run(
                root,
                "ls-tree",
                "-rz",
                "--full-tree",
                head.stdout.decode("ascii").strip(),
            ).stdout,
            index=False,
        )
        submodules |= head_modules
    else:
        # A missing symbolic branch is a valid unborn HEAD; all other failures
        # remain failures rather than evidence of an empty protected set.
        ref = _run(root, "symbolic-ref", "--quiet", "HEAD").stdout.removesuffix(b"\n")
        missing = _run(
            root, "show-ref", "--verify", "--quiet", os.fsdecode(ref), allowed=(0, 1)
        )
        if missing.returncode != 1:
            raise GitInspectionError(f"HEAD cannot be resolved in {root}")
    return TrackedPaths(repository, index, head_paths, submodules, case_sensitive)
