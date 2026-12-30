# Changelog

<!-- markdownlint-disable MD013 (long line) -->
<!-- markdownlint-disable MD024 (repeated sections) -->

All notable changes to this project will be documented in this file.

The format is based on **[Keep a Changelog](https://keepachangelog.com/en/1.1.0/)**
and this project adheres to **[Semantic Versioning](https://semver.org/spec/v2.0.0.html)**.

---

## [Unreleased]

### Changed

- Linked the PUP Pack tools from README.md.
- Updated `sit.ps1` and `sit.sh` to stop on type errors.

---

## [0.7.2] - 2026-12-30

### Fixed

- Links
- sbom action provides inspectable artifacts

---

## [0.7.1] - 2026-12-30

### Fixed

- Include the parse error and its position when `pyproject.toml` is invalid.
- Include the reason when a template ref cannot be resolved.

---

## [0.7.0] - 2026-12-29

### Changed

- Updated with `uvx pup-up@latest`.

### Fixed

- Recognize both 40-character and 64-character Git commit identifiers.
- Exclude projects without valid classifiers from the PyPI template layer.
  Projects with a `Private ::` classifier remain excluded.

---

## [0.6.0] - 2026-12-24

### Added

- `ALL-LEAN` template layer for SE Lean repositories, which have
  `lakefile.toml`, `lean-toolchain`, `SE_MANIFEST.toml`, `SE/`, and `SETest/`.
- `list_template_files` accepts `repo_root` to include `ALL-IF-PRESENT` files
  that the repository already has.

---

## [0.5.0] - 2026-12-23

### Changed

- Do not select the PyPI template layer when `pyproject.toml` has a
  `Private ::` classifier, such as `"Private :: Do Not Upload"`.

---

## [0.4.0] - 2026-12-16

### Changed

- Updated using pup-up.
- Reduced Git queries during routine repository detection
  from five to one while preserving full Git inspection.

### Fixed

- Detect equivalent TOML tables regardless of formatting,
  dotted keys, inline tables, or section ordering.
- Prevent comments and string values from incorrectly
  triggering PyPI template selection.

### Added

- Regression tests for repository detection, TOML representation
  independence, and local working-directory changes before
  and after Git staging.

---

## [0.3.0] - 2026-12-11

### Added

- Optional Git checks that report inspection failures instead of returning an empty file list.
- Tracked-file checks that include staged files and files in the current commit,
  so staged deletions remain identifiable.
- Recursive discovery of verified Git repositories, stopping at repository boundaries
  and skipping symbolic links and Windows directory junctions.
- Optional path checks that reject repository escapes, Git metadata, linked paths, and nested repositories.
- File-size measurement that reports incomplete results instead of
  treating unreadable content as zero bytes.
- Documentation explaining when to use these checks and tests using temporary files and Git repositories.

### Changed

- Skip excluded directories before scanning their contents,
  avoiding unnecessary work inside environments, caches, and build output.
- Preserve spaces, Unicode, and other valid characters when reading filenames from Git.
- Correct import ordering and a type annotation to satisfy current validation tools.

- Updated to new standard files with uvx pup-up.

- Updated contributing / developer documentation.

### Compatibility

- Existing general-purpose inspection and path helpers remain available.
- The new safety checks must be called explicitly by code that needs them.
- No file-modification or deletion operations were added.

---

## [0.2.0] - 2026-08-26

### Added

- Shared canonical template types, fetching, layering, and rendering.
- Shared Git file-history inspection.
- Shared repository file comparison primitives.
- Python source-file inspection and module docstring extraction.
- GitHub Actions workflow inspection and action-version classification.
- Human-readable repository feature catalog for shared inspection capabilities.
- Tests for template, comparison, Python source, and GitHub Actions inspection.

### Changed

- Expanded `pup-core` from basic repository inspection into the shared
  repository-intelligence layer for the PUP tool family.
- Prepared template and inspection functionality for reuse by
  `pup-up`, `pup-down`, `pup-check`, and repository explorer applications.
- Standardized GitHub Action version inspection to distinguish
  moving major versions from exact version pins.

---

## [0.1.3] - 2026-08-13

- updated actions (one source of python version in project root)
- updated pyproject.toml
- deleted pyright; added ty and uv block in pyproject.toml

---

## [0.1.1] - 2026-08-10

- updated the organization

---

## [0.1.0] - 2026-08-09

- moved to pup-pack

---

## [0.0.5] - 2026-08-09

- updated docs/ and README

---

## [0.0.4] - 2026-08-08

### Added

- Added `paths/` utilities for repository-relative path normalization and safe path resolution.
- Added `python/` utilities for Python package-name and version normalization.
- Added `sections/` support for detecting, planning, adding, replacing, and deleting file sections.
- Added shared typed records for Git, package, project metadata, and managed-section operations.
- Added repository inspection support for Git metadata, Python packages, and `pyproject.toml`.
- Added tests for errors, types, repo inspection, path handling, Python normalization, and managed sections.

---

## [0.0.3] - 2026-08-08

### Added

- Initial release of `pup-core`.
- Added shared foundation for the Professional Python Project (`pup`) tool family.
- Added common project types and errors.
- Added repository detection and inspection support.
- Added support for identifying professional Python repository structure.
- Added typed-package support with `py.typed`.
- Added professional project documentation, testing, type checking, linting, CI, and release infrastructure.

---

## Notes on Versioning and Releases

- We use **SemVer**:
  - **MAJOR** - breaking changes
  - **MINOR** - backward-compatible additions
  - **PATCH** - fixes, documentation, tooling
- Versions are driven by git tags.
- Tag `vX.Y.Z` to release.
- Docs are deployed per version tag and aliased to **latest**.

## Release Procedure

Follow these steps when creating a new release.

### Task 1. Update release metadata (manual edits)

1. Update `CITATION.cff`: change `version` and `date-released`
2. Update `CHANGELOG.md`: move from unreleased, add entry, update links
3. Update `pyproject.toml`: update `[tool.hatch.version] fallback-version`

### Task 2. Set Up & Validate

Recommended on Windows. Keep tools updated and check Markdown (requires extra tooling).

```shell
git update-git-for-windows
uv self update

$env:GITHUB_TOKEN = gh auth token
uvx pup-clean@latest
uvx pup-clean@latest --delete
npx markdownlint-cli2 --fix

# check complexity; no output is good C or below is good
uvx radon cc src -s -a -n C
uvx radon cc src -s -a
uvx radon mi src -s
```

Required. Update GitHub Actions and
pin all action references to specific vx.y.z SHAs.
Then audit the resulting GitHub configuration
for security findings.
Informational/ignored and some suppressed are fine.

```shell
$env:GITHUB_TOKEN = gh auth token
uvx pup-up@latest --write
uvx gha-tools@latest autoupdate --pin=all -s specific --write .github/workflows
uvx zizmor@latest .github/
```

Always last. Get situated for release.
If Mac/linux, use `bash sit.sh`.

```shell
./sit.ps1
uvx cffconvert --validate
uvx --with packaging validate-pyproject pyproject.toml
uvx pup-check@latest
```

Recommended. Check docs. CTRL+c to quit.

```shell
uv run python -m zensical serve
```

Required. Verify build.

```shell
uv run python -c "import shutil; from pathlib import Path; shutil.rmtree(Path('dist'), ignore_errors=True)"

uv build
uvx twine check dist/*
```

### Task 3. Commit, push, tag

```shell
git add .
git commit -m "Prepare X.Y.Z"
git push -u origin main
```

Verify actions run on GitHub. After success
the following commands are the equivalent of:

```shell
# git tag vX.Y.Z -m "X.Y.Z"
# git push origin vX.Y.Z
```

```shell
uvx pup-check@latest
if ($LASTEXITCODE -ne 0) { throw "Repository validation failed" }

$version = uv run --no-sync python -c "import tomllib; print(tomllib.load(open('pyproject.toml', 'rb'))['tool']['hatch']['version']['fallback-version'])"
if ($LASTEXITCODE -ne 0 -or -not $version) { throw "Cannot read project version" }

$tag = "v$version"

git tag -a $tag -m $version
if ($LASTEXITCODE -ne 0) { throw "Tag creation failed" }

git push origin $tag
```

### Task 4. Verify Publication

Verify that the GitHub Release and PyPI publication succeeded.

## Release Recovery (Only As Needed)

If PyPi publication workflow fails,
check the workflow logs and service status:

- <https://www.githubstatus.com/>
- <https://status.python.org/>
- <https://status.sigstore.dev/>

Check whether the GitHub Release and PyPI distributions already exist
before retrying.

Re-run failed jobs from the GitHub Actions tab.
If the rerun option is unavailable, use the GitHub CLI.
Select the appropriate failed release run when prompted.

```shell
gh run list --workflow release-pypi.yml --limit 5
gh run rerun --failed
```

Preserve existing version tags when retrying publication.

## Delete an Incorrect Tag (Only As Needed)

```shell
git tag -d vX.Y.Z
git push origin :refs/tags/vX.Y.Z
```

## Links

[Unreleased]: https://github.com/pup-pack/pup-core/compare/v0.7.2...HEAD
[0.7.2]: https://github.com/pup-pack/pup-core/releases/tag/v0.7.2
[0.7.1]: https://github.com/pup-pack/pup-core/releases/tag/v0.7.1
[0.7.0]: https://github.com/pup-pack/pup-core/releases/tag/v0.7.0
[0.6.0]: https://github.com/pup-pack/pup-core/releases/tag/v0.6.0
[0.5.0]: https://github.com/pup-pack/pup-core/releases/tag/v0.5.0
[0.4.0]: https://github.com/pup-pack/pup-core/releases/tag/v0.4.0
[0.3.0]: https://github.com/pup-pack/pup-core/releases/tag/v0.3.0
[0.2.0]: https://github.com/pup-pack/pup-core/releases/tag/v0.2.0
[0.1.3]: https://github.com/pup-pack/pup-core/releases/tag/v0.1.3
[0.1.1]: https://github.com/pup-pack/pup-core/releases/tag/v0.1.1
[0.1.0]: https://github.com/pup-pack/pup-core/releases/tag/v0.1.0
[0.0.5]: https://github.com/pup-pack/pup-core/releases/tag/v0.0.5
[0.0.4]: https://github.com/pup-pack/pup-core/releases/tag/v0.0.4
[0.0.3]: https://github.com/pup-pack/pup-core/releases/tag/v0.0.3

<!-- markdownlint-enable MD013 (long line) -->
<!-- markdownlint-enable MD024 (repeated sections) --> -->
