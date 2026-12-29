import pytest

from pdm.cli import actions
from pdm.cli.filters import GroupSelection
from pdm.exceptions import PdmUsageError
from pdm.models.requirements import parse_requirement
from pdm.project.lockfile import FLAG_DIRECT_MINIMAL_VERSIONS
from pdm.resolver.reporters import LockReporter
from pdm.resolver.resolvelib import RLResolver
from tests import FIXTURES


def test_iter_groups_preserves_raw_development_keys(project):
    """Patch 2 enumerates raw keys from both development dependency tables."""
    project.pyproject.dependency_groups["QA_Team"] = []
    project.pyproject.settings["dev-dependencies"] = {"Docs.Build": []}

    assert set(project.iter_groups()) == {"default", "QA_Team", "Docs.Build"}


def test_use_pyproject_dependencies_exact_raw_key(project):
    """Patch 2 finds dependencies under an exact non-normalized development key."""
    project.pyproject.dependency_groups["QA_Team"] = ["pytest"]

    dependencies, setter = project.use_pyproject_dependencies("QA_Team", True)

    assert list(dependencies) == ["pytest"]


def test_use_pyproject_dependencies_combines_development_tables(project):
    """Patch 1 combines both development tables instead of overwriting one."""
    project.pyproject.dependency_groups["qa"] = ["pytest"]
    project.pyproject.settings["dev-dependencies"] = {"qa": ["requests"]}

    dependencies, setter = project.use_pyproject_dependencies("qa", True)

    assert list(dependencies) == ["pytest", "requests"]


def test_group_selection_iter_retains_optional_key(project):
    """Patch 1 translates an optional alias back to the original table key."""
    project.pyproject.metadata["optional-dependencies"] = {"Docs.Build": ["mkdocs"]}
    selection = GroupSelection(
        project, default=False, dev=False, groups=["docs-build"]
    )

    assert list(selection) == ["Docs.Build"]


def test_caller_editable_alias_reaches_dependency_collision(project, pdm):
    """Patch 2 allows a dev alias past the editable guard before rejecting its spelling."""
    project.pyproject.dependency_groups["qa-team"] = []

    result = pdm(
        ["add", "-G", "QA_Team", "--no-sync", "-e", str(FIXTURES / "projects/demo")],
        obj=project,
    )

    assert result.exit_code == 1
    assert "Group QA_Team already exists in another non-normalized form" in result.stderr


def test_do_lock_reads_non_normalized_development_group(project, repository):
    """Patch 1 locks a mixed-spelling dev group through its normalized read key."""
    project.pyproject.dependency_groups["QA_Team"] = []

    actions.do_lock(project)

    assert sorted(project.lockfile.groups) == ["default", "qa-team"]


def test_add_dependencies_rejects_optional_alias_collision(project):
    """Patch 2 rejects creating an optional group alias beside an existing key."""
    project.pyproject.metadata["optional-dependencies"] = {"Docs.Build": ["mkdocs"]}

    with pytest.raises(
        PdmUsageError,
        match="^Group docs-build already exists in another non-normalized form$",
    ):
        project.add_dependencies(["requests"], to_group="docs-build", write=False)


def test_resolve_direct_minimal_reads_development_groups(project, repository):
    """Patch 1 can resolve direct minimal versions with a mixed-spelling dev group."""
    project.pyproject.dependency_groups["QA_Team"] = ["django"]
    resolver = RLResolver(
        environment=project.environment,
        requirements=[parse_requirement("django")],
        update_strategy="all",
        strategies={FLAG_DIRECT_MINIMAL_VERSIONS},
        target=project.environment.allow_all_spec,
        reporter=LockReporter(),
    )

    result = resolver.resolve()

    assert result.candidates["django"].version == "1.11.8"


@pytest.fixture
def normalized_alias_dependencies(project):
    return list(project.use_pyproject_dependencies("qa-team", True)[0])


def test_getfixturevalue_loads_normalized_development_alias(project, request):
    """Patch 1 can initialize a dynamic fixture reading a normalized dev alias."""
    project.pyproject.dependency_groups["QA_Team"] = ["pytest"]

    dependencies = request.getfixturevalue("normalized_alias_dependencies")

    assert dependencies == ["pytest"]
