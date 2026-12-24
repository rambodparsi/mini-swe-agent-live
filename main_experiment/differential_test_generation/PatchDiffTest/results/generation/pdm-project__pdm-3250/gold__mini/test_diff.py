import pytest

from pdm.cli.filters import GroupSelection
from pdm.exceptions import PdmUsageError


def test_iter_groups_raw_development_key(project):
    """Patch 2 enumerates raw development keys rather than normalized keys."""
    project.pyproject.dependency_groups["Dev_Tools"] = ["pytest"]
    assert set(project.iter_groups()) == {"default", "Dev_Tools"}


def test_use_pyproject_dependencies_optional_alias(project):
    """Patch 2 rejects an optional group alias instead of creating a new group."""
    project.pyproject.metadata["optional-dependencies"] = {"Web_Tools": ["requests"]}
    with pytest.raises(PdmUsageError, match="already exists in another non-normalized form"):
        project.use_pyproject_dependencies("web-tools")


def test_iter_preserves_optional_group_spelling(project):
    """Patch 1 returns the stored optional key while Patch 2 normalizes it."""
    project.pyproject.metadata["optional-dependencies"] = {"Web_Tools": ["requests"]}
    selection = GroupSelection(project, default=False, dev=False, groups=["web-tools"])
    assert list(selection) == ["Web_Tools"]


def test_add_dependencies_rejects_optional_alias(project):
    """Patch 2 rejects adding to a differently spelled existing optional group."""
    project.pyproject.metadata["optional-dependencies"] = {"Web_Tools": ["requests"]}
    with pytest.raises(PdmUsageError, match="already exists in another non-normalized form"):
        project.add_dependencies(["urllib3"], to_group="web-tools")


@pytest.fixture
def colliding_group_dependencies(project):
    project.pyproject.metadata["optional-dependencies"] = {"Web_Tools": ["requests"]}
    return project.use_pyproject_dependencies("web-tools")


def test_getfixturevalue_propagates_group_collision(request):
    """Patch 2 propagates a group collision from a dynamically requested fixture."""
    with pytest.raises(PdmUsageError, match="already exists in another non-normalized form"):
        request.getfixturevalue("colliding_group_dependencies")


@pytest.mark.usefixtures("repository")
def test_do_lock_rejects_raw_development_group(project):
    """Patch 2 enumerates a raw development key that dependency lookup rejects."""
    from pdm.cli.actions import do_lock

    project.pyproject.dependency_groups["Dev_Tools"] = ["requests"]
    with pytest.raises(PdmUsageError, match="Non-exist group Dev_Tools"):
        do_lock(project)


@pytest.mark.usefixtures("repository")
def test_caller_add_rejects_optional_alias(project, pdm):
    """Patch 2 rejects a CLI add targeting an alias of an existing optional group."""
    project.pyproject.metadata["optional-dependencies"] = {"Web_Tools": ["requests"]}
    result = pdm(["add", "--group", "web-tools", "--no-sync", "--frozen-lockfile", "urllib3"], obj=project)
    assert result.exit_code == 1
    assert "already exists in another non-normalized form" in result.stderr


@pytest.mark.usefixtures("repository")
def test_resolve_rejects_raw_direct_dependency_group(project):
    """Patch 2 fails direct-minimal resolution when a raw group cannot be looked up."""
    from pdm.models.requirements import parse_requirement
    from pdm.resolver.resolvelib import RLResolver

    project.pyproject.dependency_groups["Dev_Tools"] = ["requests"]
    resolver = RLResolver(
        environment=project.environment,
        requirements=[parse_requirement("requests")],
        update_strategy="all",
        strategies={"direct_minimal_versions"},
        target=project.environment.spec,
    )
    with pytest.raises(PdmUsageError, match="Non-exist group Dev_Tools"):
        resolver.resolve()
