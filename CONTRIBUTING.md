<!--
============================================================
SHARED STANDARD: DO NOT EDIT WITHOUT EXPLICIT AUTHORIZATION
SOURCE: https://github.com/pup-pack/templates
============================================================
CONTRIBUTING.md (ALL-PY-SRC-REPOS)
REQ: To keep local changes, add CUSTOM to the line above.
     pup-up will then skip updates to this file.
============================================================
WHAT: How to set up the project, check changes, and contribute.
-->

# Contributing

Contributions are welcome.

Please open an issue or discussion before making substantial changes.

## Development Setup

Open a machine terminal where you want to clone the repository.

```shell
git clone https://github.com/pup-pack/pup-core
cd pup-core
code .
```

Open a VS Code terminal.

## Prepare the Environment

Install the required Python version and synchronize
the project environment with the committed lockfile.

```shell
uv sync
```

## Automated Quality Checks

Install and update the Git hooks.

```shell
uvx prek install --force
uvx prek update
```

Stage files and run the configured quality checks,
including Ruff formatting and linting.

```shell
git add .
uvx prek run --all-files
```

Some checks automatically correct files.
Review the changes, stage them, and run the checks again.

```shell
git add .
uvx prek run --all-files
```

## Validate

Check types, run tests, and build the documentation.

```shell
uv run ty check
uv run python -m pytest
uv run python -m zensical build
```

## Preview Documentation

```shell
uv run python -m zensical serve
```

Open the displayed local web address.
Press Ctrl+C to stop the server.

## Save Progress

Review all changes before committing and pushing.

```shell
git add .
git commit -m "Describe changes"
git push -u origin main
```

## Development Automation

An optional command automates the environment preparation,
quality checks, and validation steps described above.
It works the same on Windows, macOS, and Linux.
Commit or stash your changes first.

```shell
# preview: list the commands without running them
uvx pup-sit@latest

# run the commands and change files
uvx pup-sit@latest --write
```

## Release

See the release procedure in [CHANGELOG.md](./CHANGELOG.md).
