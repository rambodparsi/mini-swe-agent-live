import tomlkit

from pdm.cli.filters import GroupSelection


def test_iter_preserves_project_group_key(project):
    """Iteration resolves a normalized request back to the original group key."""
    project.pyproject.metadata["optional-dependencies"] = {"QA_Tools": []}
    selection = GroupSelection(project, default=False, dev=False, groups=["qa-tools"])
    assert list(selection) == ["QA_Tools"]


def test_iter_excludes_original_group_key(project):
    """Iteration applies normalized exclusions to original project keys."""
    project.pyproject.metadata["optional-dependencies"] = {"QA_Tools": [], "docs": []}
    selection = GroupSelection(
        project, default=False, dev=False, groups=[":all"], excluded_groups=["qa-tools"]
    )
    assert list(selection) == ["docs"]


def test_caller_lock_preserves_project_group_key(project, pdm):
    """The CLI lock caller records the original key for a normalized group request."""
    project.pyproject.metadata["optional-dependencies"] = {"QA_Tools": []}
    project.pyproject.write()
    pdm(["lock", "-G", "qa-tools", "--no-default", "--prod"], obj=project, strict=True)
    lock = tomlkit.parse((project.root / "pdm.lock").read_text())
    assert lock["metadata"]["groups"] == ["QA_Tools"]
