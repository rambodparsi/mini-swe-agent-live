import pytest

from pdm.cli import actions
from pdm.cli.filters import GroupSelection
from pdm.exceptions import PdmUsageError
from pdm.models.requirements import parse_requirement
from pdm.models.specifiers import PySpecSet
from pdm.project.lockfile import FLAG_DIRECT_MINIMAL_VERSIONS
from pdm.resolver.reporters import LockReporter


def test_iter_groups_raw(project):
    """Check raw versus normalized development group enumeration."""
    project.pyproject.dependency_groups['Build_Tools'] = ['requests']
    assert sorted(project.iter_groups()) == ['Build_Tools', 'default']


def test_use_pyproject_dependencies_raw(project):
    """Check lookup of the original development group spelling."""
    project.pyproject.dependency_groups['Build_Tools'] = ['requests']
    deps, _ = project.use_pyproject_dependencies('Build_Tools', True)
    assert list(deps) == ['requests']


def test_group_selection_iter_optional(project):
    """Check explicit selection of a non-normalized optional group."""
    project.pyproject.metadata['optional-dependencies'] = {'Web_UI': ['requests']}
    selection = GroupSelection(project, default=False, dev=False, groups=['Web_UI'])
    assert list(selection) == ['web-ui']


def test_caller_new_group(project, pdm, repository):
    """Check the persisted name of a new CLI development group."""
    pdm(['add', '-dG', 'Build_Tools', '--no-sync', '--save-wildcard', 'requests'], obj=project, strict=True)
    assert dict(project.pyproject.dependency_groups) == {'build-tools': ['requests']}


def test_do_lock_raw_group(project, repository):
    """Check how a raw empty development group is recorded in the lockfile."""
    project.pyproject.dependency_groups['Build_Tools'] = []
    actions.do_lock(project)
    assert project.lockfile.groups == ['default', 'build-tools']


def test_add_dependencies_optional_collision(project):
    """Check adding through an alias of an existing optional group."""
    project.pyproject.metadata['optional-dependencies'] = {'Web_UI': ['requests']}
    with pytest.raises(PdmUsageError, match='Group web-ui already exists in another non-normalized form'):
        project.add_dependencies(['pytz'], to_group='web-ui')


def test_resolve_raw_group(project, repository):
    """Check direct-minimal resolution with a raw development group name."""
    project.pyproject.dependency_groups['Build_Tools'] = ['django']
    repository.add_candidate('pytz', '2019.6')
    resolver = project.get_resolver()(
        environment=project.environment,
        requirements=[parse_requirement('django')],
        update_strategy='all',
        strategies=project.lockfile.default_strategies | {FLAG_DIRECT_MINIMAL_VERSIONS},
        target=project.environment.allow_all_spec.replace(requires_python=PySpecSet('>=3.6')),
        reporter=LockReporter(),
    )
    result = resolver.resolve()
    assert {key: c.version for key, c in result.candidates.items()} == {
        'django': '1.11.8', 'pytz': '2019.6',
    }


@pytest.fixture
def raw_group_update(project):
    project.pyproject.dependency_groups['Build_Tools'] = ['requests']
    project.add_dependencies(['pytz'], to_group='Build_Tools', dev=True)
    return project.pyproject.dependency_groups


def test_getfixturevalue_raw_update(request):
    """Check a dynamic fixture updating an existing raw development group."""
    groups = request.getfixturevalue('raw_group_update')
    assert dict(groups) == {'Build_Tools': ['requests', 'pytz']}
