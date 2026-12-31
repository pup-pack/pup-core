# pup-core

<img src="images/pup.png" alt="pup logo" width="110">

`pup-core` provides shared repository inspection, typing, path-safety,
normalization, and planning primitives for the
Professional Upkeep of Projects (PUP) tool family.

It is the common foundation used by the user-facing tools and centralizes behavior across those tools.

## Purpose

Professional Python repository tools need foundational capabilities:

- locating and identifying a repository
- inspecting repository files and structure
- reading project metadata
- identifying Python package and `src/` layouts
- normalizing project, package, path, and Python-version information
- handling repository-relative paths safely
- representing repository and file-planning information with shared types
- reporting common repository-detection and path errors

`pup-core` provides a shared implementation for the `pup` tool family.

## Repository Inspection

`pup-core` provides shared structures and utilities for
understanding repository characteristics such as:

- repository root
- repository and project names
- GitHub repository information
- available repository files
- Python project presence
- `src/` package layout
- package names
- project metadata
- Python versions
- repository-relative paths
- recursive repository discovery
- Git file history and tracked-file inspection
- Python source files and module docstrings
- GitHub Actions workflows and action versions
- canonical templates and template layers
- repository file comparison
- filesystem traversal and logical size measurement

## See Also

- [Repository and Filesystem Safety](./safety.md)
- [API Reference](./api.md)
- [Source Repository](https://github.com/pup-pack/pup-core)
- [PyPI Package](https://pypi.org/project/pup-core/)
- [Contributing](https://github.com/pup-pack/pup-core/blob/main/CONTRIBUTING.md)
- [Changelog](https://github.com/pup-pack/pup-core/blob/main/CHANGELOG.md)

## PUP Pack

This Python library is part of the
[Professional Upkeep of Projects (PUP) tools](https://github.com/pup-pack).
