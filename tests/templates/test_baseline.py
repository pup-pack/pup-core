"""Layer selection and working-directory regressions."""

from pathlib import Path

import pytest

from pup_core.base.errors import PyprojectError
from pup_core.inspect.detect import detect_repository
from pup_core.templates.baseline import infer_layers, list_template_files
from pup_core.templates.fetch import TemplateSource, fetch_template_snapshot
from pup_core.templates.render import read_rendered_template
from tests.conftest import git

_BASE = ["ALL", "ALL-PY", "ALL-PY-SRC"]
_PYPI = [*_BASE, "ALL-PY-SRC-PYPI"]


def _layers(root: Path) -> list[str]:
    """Infer layers from the same filesystem inventory used by pup-up."""
    context = detect_repository(root)
    return infer_layers(
        repo_root=context.root,
        repo_name=context.repo_name,
        files=set(context.files),
    )


@pytest.mark.parametrize(
    "metadata",
    [
        '[build-system]\n[tool.hatch.version]\nsource="vcs"\n[project.urls]\nHome="x"',
        '[project]\nurls.Home="x"\n[tool.hatch]\nversion.source="vcs"\n[build-system]',
        'tool.hatch.version.source="vcs"\nproject.urls.Home="x"\nbuild-system={}',
        '[ "build-system" ]\n[ tool . hatch . version ]\n[ project . urls ]',
        '[project]\nurls={Home="x"}\n[build-system]\n[tool.hatch]\nversion={source="vcs"}',
    ],
)
def test_equivalent_tables(tmp_path: Path, metadata: str) -> None:
    """Recognize equivalent tables without rewriting the source."""
    (tmp_path / "src").mkdir()
    path = tmp_path / "pyproject.toml"
    path.write_text(metadata, encoding="utf-8")
    before = path.read_bytes()

    assert _layers(tmp_path) == _PYPI
    assert path.read_bytes() == before


@pytest.mark.parametrize(
    "metadata",
    [
        "# [build-system]\n[tool.hatch.version]\n[project.urls]",
        '[build-system]\n[project.urls]\nHome="[tool.hatch.version]"',
        "[build-system]\n[tool.hatch.version]",
        '[build-system]\n[tool.hatch]\nversion="vcs"\n[project.urls]',
        "[build-system]\n[project]\nurls=[]\n[tool.hatch.version]",
        '[build-system]\n[project.urls]\n[tool.hatch]\n"version.source"="vcs"',
    ],
)
def test_missing_or_wrong_tables(tmp_path: Path, metadata: str) -> None:
    """Ignore false positives without changing general Python layers."""
    (tmp_path / "src").mkdir()
    (tmp_path / "pyproject.toml").write_text(metadata, encoding="utf-8")

    assert _layers(tmp_path) == _BASE


@pytest.mark.parametrize(
    ("classifiers", "expected"),
    [
        ('["Private :: Do Not Upload"]', _BASE),
        ('["Typing :: Typed", "Private :: Do Not Upload"]', _BASE),
        ('["Private :: Internal"]', _BASE),
        ('["Typing :: Typed"]', _PYPI),
        ('["Topic :: Private :: Other"]', _PYPI),
        ("[]", _PYPI),
        ('"Private :: Do Not Upload"', _PYPI),
    ],
)
def test_private_classifier(
    tmp_path: Path, classifiers: str, expected: list[str]
) -> None:
    """A private project should not get the PyPI publication layer."""
    (tmp_path / "src").mkdir()
    (tmp_path / "pyproject.toml").write_text(
        f"[project]\nclassifiers = {classifiers}\n"
        "[project.urls]\n[build-system]\n[tool.hatch.version]",
        encoding="utf-8",
    )

    assert _layers(tmp_path) == expected


def test_invalid_metadata(tmp_path: Path) -> None:
    """Report malformed TOML instead of guessing the publication layer."""
    (tmp_path / "src").mkdir()
    (tmp_path / "pyproject.toml").write_text("[broken", encoding="utf-8")

    with pytest.raises(PyprojectError, match="Invalid pyproject.toml"):
        _layers(tmp_path)


def test_working_tree_layers(repository: Path) -> None:
    """Read saved metadata even when HEAD and the index disagree."""
    path = repository / "pyproject.toml"

    # Empty repository.
    assert _layers(repository) == ["ALL"]

    # New, untracked Python project.
    path.write_text("[build-system]\n[project.urls]", encoding="utf-8")
    assert _layers(repository) == ["ALL", "ALL-PY"]

    # New, untracked source directory.
    (repository / "src").mkdir()
    assert _layers(repository) == _BASE

    # Establish committed metadata in the temporary test repository.
    git(repository, "add", "pyproject.toml")
    git(repository, "commit", "-qm", "Initial metadata")
    assert _layers(repository) == _BASE

    # Modified, unstaged metadata.
    path.write_text(
        "[build-system]\n[project.urls]\n[tool.hatch.version]",
        encoding="utf-8",
    )
    assert _layers(repository) == _PYPI

    # Staging must not change layer selection.
    git(repository, "add", "pyproject.toml")
    assert _layers(repository) == _PYPI

    # Deleted locally but still present in the index.
    path.unlink()
    assert _layers(repository) == ["ALL"]

    # Staged deletion.
    git(repository, "add", "-u")
    assert _layers(repository) == ["ALL"]


def test_local_template_edits(repository: Path) -> None:
    """Use saved template contents even when the index holds an older copy."""
    layer = repository / "ALL"
    layer.mkdir()
    path = layer / "example.txt.template"

    context = detect_repository(repository)
    source = TemplateSource(local_path=repository)

    with fetch_template_snapshot(source=source) as snapshot:
        for text in ("untracked", "edited"):
            path.write_text(text, encoding="utf-8")

            (item,) = list_template_files(
                snapshot=snapshot,
                layers=["ALL"],
            )

            assert (
                read_rendered_template(
                    snapshot=snapshot,
                    template_file=item,
                    repository=context,
                )
                == text
            )

            git(repository, "add", "ALL")

        path.unlink()

        assert list_template_files(snapshot=snapshot, layers=["ALL"]) == []
