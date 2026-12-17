"""Git repository inspection."""

import os
from pathlib import Path
import re
import shutil
import subprocess

from pup_core.base.types import GitInfo

__all__ = ["inspect_git", "inspect_github_origin"]


_GITHUB_REMOTE_RE = re.compile(
    r"(?:git@github\.com:|https://github\.com/)"
    r"(?P<owner>[^/\s]+)/(?P<repo>[^/\s]+?)"
    r"(?:\.git)?/?$"
)


def _origin_url(root: Path) -> str:
    """Read the configured origin without scanning the working tree."""
    return _run_git(root, "config", "--get", "remote.origin.url")


def inspect_github_origin(root: Path) -> tuple[str, str]:
    """Return GitHub owner and repository, or two empty strings if unknown."""
    return _parse_github_remote(_origin_url(root))


def inspect_git(root: Path) -> GitInfo:
    """Inspect Git facts without modifying the repository."""
    origin_url = _origin_url(root)
    github_owner, github_repo = _parse_github_remote(origin_url)
    tracked_files = _filenames(_run_git(root, "ls-files", "-z"))
    untracked_files = _filenames(
        _run_git(root, "ls-files", "-z", "--others", "--exclude-standard")
    )
    ignored_files = _filenames(
        _run_git(
            root,
            "ls-files",
            "-z",
            "--others",
            "--ignored",
            "--exclude-standard",
        )
    )

    status = _run_git(root, "status", "--porcelain")

    return GitInfo(
        origin_url=origin_url,
        github_owner=github_owner,
        github_repo=github_repo,
        tracked_files=frozenset(tracked_files),
        untracked_files=frozenset(untracked_files),
        ignored_files=frozenset(ignored_files),
        dirty=bool(status.strip()),
    )


def _run_git(root: Path, *args: str) -> str:
    """Run a read-only Git command and return stdout."""
    if not (root / ".git").exists():
        return ""

    git_executable = shutil.which("git")
    if git_executable is None:
        return ""

    try:
        result = subprocess.run(
            [git_executable, *args],
            cwd=root,
            capture_output=True,
            check=False,
        )
    except OSError:
        return ""

    if result.returncode != 0:
        return ""

    # Binary output avoids universal-newline conversion inside filenames.
    output = os.fsdecode(result.stdout)
    return output if "-z" in args else output.strip()


def _parse_github_remote(url: str) -> tuple[str, str]:
    """Return GitHub owner and repository name from a remote URL."""
    match = _GITHUB_REMOTE_RE.fullmatch(url.strip())

    if match is None:
        return "", ""

    return match.group("owner"), match.group("repo")


def _filenames(value: str) -> set[str]:
    """Preserve filename characters from NUL-delimited Git enumeration."""
    return {name for name in value.split("\0") if name}
