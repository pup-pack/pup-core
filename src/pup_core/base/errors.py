"""Shared exception types."""

from pathlib import Path

__all__ = [
    "GitInspectionError",
    "PupCoreError",
    "PyprojectError",
    "RepositoryDetectionError",
    "SectionError",
    "UnsafePathError",
]


class PupCoreError(Exception):
    """Base exception for pup-core."""


class RepositoryDetectionError(PupCoreError):
    """Raised when the target repository cannot be determined."""


class GitInspectionError(PupCoreError):
    """Raised when required Git repository information cannot be inspected."""


class PyprojectError(PupCoreError):
    """Raised when pyproject.toml cannot be read or interpreted."""


class UnsafePathError(PupCoreError):
    """Raised when a path escapes or fails stricter boundary validation."""

    def __init__(self, path: Path, *, reason: str | None = None) -> None:
        """Initialize the error."""
        message = (
            f"Unsafe path escapes repository root: {path}"
            if reason is None
            else f"Unsafe repository path {path}: {reason}"
        )
        super().__init__(message)


class SectionError(PupCoreError):
    """Raised when a managed file section is malformed or ambiguous."""
