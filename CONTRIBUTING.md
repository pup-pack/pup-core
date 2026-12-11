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

Convenience scripts automate the environment preparation,
quality checks, and validation steps described above.

Windows (PowerShell):

```powershell
./sit.ps1
```

macOS/Linux:

```bash
bash sit.sh
```

## Release

See the release procedure in [CHANGELOG.md](./CHANGELOG.md).
