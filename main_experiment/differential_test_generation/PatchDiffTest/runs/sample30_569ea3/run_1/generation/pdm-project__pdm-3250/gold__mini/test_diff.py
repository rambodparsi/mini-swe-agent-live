import pytest

from pdm.cli import actions
from pdm.cli.filters import GroupSelection
from pdm.models.requirements import parse_requirement
from pdm.project.lockfile import FLAG_DIRECT_MINIMAL_VERSIONS
from pdm.resolver.reporters import LockReporter


def test_iter_groups_raw_keys(project):
    """Compare stored versus normalized development-group spellings."""
    project.pyproject.dependency_groups['QA_Test'] = []
    project.pyproject.settings['dev-dependencies'] = {'Build.Tools': []}
    assert sorted(project.iter_groups()) == ['build-tools', 'default', 'qa-test']


def test_use_pyproject_dependencies_exact_raw(project):
    """Compare exact mixed-case development-group lookup."""
    project.pyproject.dependency_groups['QA_Test'] = ['pytest']
    assert list(project.use_pyproject_dependencies('QA_Test', True)[0]) == []


def test_use_pyproject_dependencies_optional_alias(project):
    """Compare rejection of an optional-group normalization alias."""
    project.pyproject.metadata['optional-dependencies'] = {'QA_Test': ['pytest']}
    assert list(project.use_pyproject_dependencies('qa-test')[0]) == []


def test_use_pyproject_dependencies_merge(project):
    """Compare merging modern and legacy dependencies in the same group."""
    project.pyproject.dependency_groups['test'] = ['pytest']
    project.pyproject.settings['dev-dependencies'] = {'test': ['pytz']}
    assert list(project.use_pyproject_dependencies('test', True)[0]) == ['pytest', 'pytz']


def test_groupselection_iter_preserves_optional_spelling(project):
    """Compare optional group names yielded for normalized requests."""
    project.pyproject.metadata['optional-dependencies'] = {'QA_Test': []}
    assert list(GroupSelection(project, default=False, dev=False, groups=['qa-test'])) == ['QA_Test']


def test_caller_add_optional_alias(project, pdm, repository):
    """Compare CLI add acceptance of a differently spelled existing group."""
    project.pyproject.metadata['optional-dependencies'] = {'QA_Test': []}
    result = pdm(['add', '-G', 'qa-test', '--no-sync', 'pytz'], obj=project)
    assert result.exit_code == 0, result.stderr


def test_do_lock_raw_dev_group(project, repository):
    """Compare automatic locking of a mixed-case development group."""
    project.pyproject.dependency_groups['QA_Test'] = []
    actions.do_lock(project)
    assert project.lockfile.groups == ['default', 'qa-test']


def test_add_dependencies_optional_alias(project):
    """Compare adding a dependency to an alias of an existing optional group."""
    project.pyproject.metadata['optional-dependencies'] = {'QA_Test': []}
    result = project.add_dependencies(['pytz'], to_group='qa-test')
    assert [r.as_line() for r in result] == ['pytz']


def test_resolve_direct_minimal_raw_group(project, repository):
    """Compare direct-minimal resolution with mixed-case development groups."""
    project.pyproject.dependency_groups['QA_Test'] = []
    strategies = project.lockfile.default_strategies.copy()
    strategies.add(FLAG_DIRECT_MINIMAL_VERSIONS)
    resolver = project.get_resolver()(
        environment=project.environment,
        requirements=[parse_requirement('requests')],
        update_strategy='all', strategies=strategies,
        target=project.environment.allow_all_spec, reporter=LockReporter(),
    )
    assert sorted(resolver.resolve().candidates) == ['certifi', 'chardet', 'idna', 'requests', 'urllib3']


@pytest.fixture
def alias_dependencies(project):
    project.pyproject.metadata['optional-dependencies'] = {'QA_Test': ['pytest']}
    return list(project.use_pyproject_dependencies('qa-test')[0])


def test_getfixturevalue_optional_alias(request):
    """Compare dynamically requested dependency lookup with an optional alias."""
    assert request.getfixturevalue('alias_dependencies') == []
