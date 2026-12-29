"""Template-layer discovery and effective-file selection."""

from pathlib import Path

from pup_core.inspect.pyproject import load_pyproject
from pup_core.templates.types import TemplateFile, TemplateSnapshot

# WHY: These markers are what the shared Lean workflow and release script require.
_LEAN_FILES = frozenset({"SE_MANIFEST.toml", "lakefile.toml", "lean-toolchain"})
_LEAN_FOLDERS = ("SE", "SETest")

_IF_PRESENT_LAYER = "ALL-IF-PRESENT"

__all__ = [
    "infer_layers",
    "list_template_files",
]


def infer_layers(
    *,
    repo_root: Path,
    repo_name: str,
    files: set[str],
) -> list[str]:
    """Infer additive template layers from repository structure.

    Args:
        repo_root: Repository root.
        repo_name: Repository name.
        files: Repository-relative file markers.

    Returns:
        Ordered additive template layers.
    """
    del repo_name

    has_py = "pyproject.toml" in files
    has_src = (repo_root / "src").is_dir()

    layers = ["ALL"]

    if has_py:
        layers.append("ALL-PY")

    if has_py and has_src:
        layers.append("ALL-PY-SRC")

    if has_py and has_src and _is_pypi_project(repo_root):
        layers.append("ALL-PY-SRC-PYPI")

    if files >= _LEAN_FILES and all((repo_root / f).is_dir() for f in _LEAN_FOLDERS):
        layers.append("ALL-LEAN")

    return layers


def list_template_files(
    *,
    snapshot: TemplateSnapshot,
    layers: tuple[str, ...] | list[str],
    repo_root: Path | None = None,
) -> list[TemplateFile]:
    """Return effective template files for selected additive layers.

    Later layers override earlier layers for the same target path.

    When repo_root is given, files in the ALL-IF-PRESENT folder are included
    only if the repository already has them. Any selected layer overrides them.
    """
    by_target: dict[str, TemplateFile] = {}

    if repo_root is not None:
        layers = (_IF_PRESENT_LAYER, *layers)

    for layer in layers:
        layer_root = snapshot.root / layer

        if not layer_root.is_dir():
            continue

        for source_path in sorted(layer_root.rglob("*")):
            if not source_path.is_file():
                continue

            relative_path = source_path.relative_to(layer_root).as_posix()

            if _ignore_template_internal_file(relative_path):
                continue

            target_path = relative_path.removesuffix(".template")

            if (
                repo_root is not None
                and layer == _IF_PRESENT_LAYER
                and not (repo_root / target_path).is_file()
            ):
                continue

            by_target[target_path] = TemplateFile(
                layer=layer,
                template_path=relative_path,
                target_path=target_path,
            )

    return sorted(
        by_target.values(),
        key=lambda item: item.target_path,
    )


def _is_pypi_project(repo_root: Path) -> bool:
    """Return whether repository metadata indicates a publishable package.

    Projects without classifiers are not intended for PyPI.
    A classifier starting with "Private ::" also excludes publication.
    """
    pyproject_path = repo_root / "pyproject.toml"

    if not pyproject_path.is_file():
        return False

    # Match the existing three tables regardless of how TOML spells them.
    match load_pyproject(repo_root):
        case {
            "build-system": dict(),
            "tool": {"hatch": {"version": dict()}},
            "project": {"urls": dict()} as project,
        }:
            classifiers = project.get("classifiers")
            return (
                isinstance(classifiers, list)
                and bool(classifiers)
                and all(isinstance(item, str) and item.strip() for item in classifiers)
                and not _is_private(classifiers)
            )
        case _:
            return False


def _is_private(classifiers: object) -> bool:
    """Return whether any classifier marks the project as not for upload."""
    return isinstance(classifiers, list) and any(
        isinstance(item, str) and item.startswith("Private ::") for item in classifiers
    )


def _ignore_template_internal_file(path: str) -> bool:
    """Return whether a template-repository file is internal metadata."""
    path_obj = Path(path)

    if path_obj.name == ".DS_Store":
        return True

    if "__pycache__" in path_obj.parts:
        return True

    return path_obj.suffix == ".pyc"
