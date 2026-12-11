"""Temporary Git repositories for read-only safety tests."""

import os
from pathlib import Path
import subprocess

import pytest


def git(root: Path, *args: str) -> str:
    """Run test setup Git commands without user identity or hook dependencies."""
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.upper().startswith("GIT_")
    }
    env.update(
        GIT_AUTHOR_NAME="Test",
        GIT_AUTHOR_EMAIL="test@example.invalid",
        GIT_COMMITTER_NAME="Test",
        GIT_COMMITTER_EMAIL="test@example.invalid",
    )
    return subprocess.run(
        ["git", "-c", "core.hooksPath=", "-c", "commit.gpgSign=false", *args],
        cwd=root,
        env=env,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    ).stdout


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    """Create an actual empty repository; never use a live development checkout."""
    git(tmp_path, "init", "-q")
    return tmp_path
