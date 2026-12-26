import tomlkit

from pdm.cli.filters import GroupSelection


def test_iter_resolves_original_optional_key(project):
    """Iteration preserves an existing noncanonical optional-group key."""
    project.pyproject.metadata["optional-dependencies"] = {"Docs_Test": []}
    selection = GroupSelection(project, default=False, dev=False, groups=["docs-test"])
    assert list(selection) == ["Docs_Test"]


def test_iter_excludes_original_optional_key(project):
    """Normalized exclusions remove noncanonical keys introduced by :all."""
    project.pyproject.metadata["optional-dependencies"] = {"Docs_Test": []}
    selection = GroupSelection(
        project, default=False, dev=False, groups=[":all"], excluded_groups=["docs-test"]
    )
    assert list(selection) == []


def test_caller_lock_recognizes_optional_alias(project, pdm):
    """CLI locking retains the original key when an optional alias is selected."""
    project.pyproject.metadata["optional-dependencies"] = {"Docs_Test": []}
    project.pyproject.write()
    pdm(["lock", "--no-default", "-G", "docs-test"], obj=project, strict=True)
    lock = tomlkit.parse((project.root / "pdm.lock").read_text())
    assert lock["metadata"]["groups"] == ["Docs_Test"]
