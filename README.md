# pup-core: Core Library for Professional Python Project Tools

[![PyPI](https://img.shields.io/pypi/v/pup-core?logo=pypi&label=pypi)](https://pypi.org/project/pup-core/)
[![Docs Site](https://img.shields.io/badge/docs-site-blue?logo=github)](https://pup-pack.github.io/pup-core/)
[![Repo](https://img.shields.io/badge/repo-GitHub-black?logo=github)](https://github.com/pup-pack/pup-core)
[![Python 3.15](https://img.shields.io/badge/python-3.15%2B-blue?logo=python)](https://github.com/pup-pack/pup-core/blob/main/pyproject.toml)
[![uv managed](https://img.shields.io/badge/uv-managed-DE5FE9)](https://docs.astral.sh/uv/)
[![ty type checked](https://img.shields.io/badge/ty-type_checked-2F80ED)](https://docs.astral.sh/ty/)
[![Zensical docs](https://img.shields.io/badge/Zensical-docs-purple)](https://zensical.org/)
[![MIT](https://img.shields.io/badge/license-MIT-yellow.svg)](https://github.com/pup-pack/pup-core/blob/main/LICENSE)

[![CI](https://github.com/pup-pack/pup-core/actions/workflows/ci-python-zensical.yml/badge.svg?branch=main)](https://github.com/pup-pack/pup-core/actions/workflows/ci-python-zensical.yml)
[![Docs-Deploy](https://github.com/pup-pack/pup-core/actions/workflows/deploy-zensical.yml/badge.svg?branch=main)](https://github.com/pup-pack/pup-core/actions/workflows/deploy-zensical.yml)
[![Pre-Release](https://github.com/pup-pack/pup-core/actions/workflows/pre-release.yml/badge.svg?branch=main)](https://github.com/pup-pack/pup-core/actions/workflows/pre-release.yml)
[![Release](https://github.com/pup-pack/pup-core/actions/workflows/release-pypi.yml/badge.svg)](https://github.com/pup-pack/pup-core/actions/workflows/release-pypi.yml)
[![Links](https://github.com/pup-pack/pup-core/actions/workflows/links.yml/badge.svg?branch=main)](https://github.com/pup-pack/pup-core/actions/workflows/links.yml)
[![Dependabot](https://img.shields.io/badge/Dependabot-enabled-brightgreen.svg)](https://github.com/pup-pack/pup-core/security)

<img
src="https://raw.githubusercontent.com/pup-pack/pup-core/main/docs/images/pup.png"
alt="pup logo"
width="110">

> Reusable repository inspection, filesystem safety, and project management primitives.

Part of the PUP Pack (Professional Upkeep of Projects).

## Purpose

`pup-core` provides shared, typed, cross-platform primitives for building
professional repository management and Python project tools.

It centralizes reusable mechanisms so applications can implement their own
policies without duplicating repository inspection, filesystem operations,
template management, and project analysis.

## Features

- **Repository discovery:** root detection, recursive discovery, and project classification.
- **Git inspection:** repository metadata, file history, and tracked content.
- **Filesystem safety:** path validation, tree boundaries, traversal, and logical size measurement.
- **Project metadata:** pyproject.toml inspection and project, package, and version normalization.
- **Python inspection:** package layouts, source files, module docstrings, and notebooks.
- **GitHub Actions inspection:** workflows and action versions.
- **Template management:** canonical template discovery, layering, fetching, and rendering.
- **Content management:** file comparison and managed file sections.
- **Shared contracts:** reusable immutable types and errors.

## Installation

Add `pup-core` to a Python project:

```shell
uv add pup-core
```

## Safety-Sensitive Inspection

Explicit strict APIs support repository maintenance
without imposing cleanup policy on general-purpose consumers:

- Verify Git roots and discover repositories without following linked directories.
- Inspect index and HEAD paths reliably, including staged deletions and submodules.
- Validate repository-relative paths and recursive tree boundaries.
- Measure logical file sizes with explicit incomplete-result reporting.

Use
`inspect.git_strict.inspect_tracked_paths`,
`inspect.discover.discover_repositories`,
`paths.safe.strict_repo_path`,
`paths.safe.validate_tree_boundaries`, and
`paths.traverse.measure_logical_size`.

These are read-only facts and checks, not authorization to delete.
Refresh them before mutation; filesystem races remain possible.
Logical bytes do not represent physical storage reclaimed.

See the
[safety API contracts](https://pup-pack.github.io/pup-core/safety/)
for failure semantics, examples, compatibility, and limitations.

## Annotations

[.annotations/annotations.md](https://github.com/pup-pack/pup-core/blob/main/.annotations/annotations.md)

## Changelog

[CHANGELOG.md](https://github.com/pup-pack/pup-core/blob/main/CHANGELOG.md)

## Citation

[CITATION.cff](https://github.com/pup-pack/pup-core/blob/main/CITATION.cff)

## Contributing

[CONTRIBUTING.md](https://github.com/pup-pack/pup-core/blob/main/CONTRIBUTING.md)

## Documentation

[Documentation](https://pup-pack.github.io/pup-core/)

## License

[MIT](https://github.com/pup-pack/pup-core/blob/main/LICENSE)

## PUP Pack

This Python library is part of the
[Professional Upkeep of Projects (PUP) tools](https://github.com/pup-pack).
