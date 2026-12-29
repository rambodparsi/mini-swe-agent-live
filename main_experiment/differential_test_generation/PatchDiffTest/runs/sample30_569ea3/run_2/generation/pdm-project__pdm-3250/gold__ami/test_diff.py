import pytest

from pdm.cli import actions
from pdm.cli.filters import GroupSelection
from pdm.exceptions import PdmUsageError
from pdm.models.requirements import parse_requirement
from pdm.resolver.resolvelib import RLResolver


def test_iter_groups_preserves_declared_development_name(project):
    """Patch 1 enumerates the declared development key rather than its normalized spelling."""
    project.pyproject.dependency_groups['QA_Tools'] = []
    assert 'QA_Tools' in set(project.iter_groups())


def test_use_pyproject_dependencies_rejects_optional_alias(project):
    """Patch 1 rejects a normalized alias of an existing optional group."""
    project.pyproject.metadata['optional-dependencies'] = {'Docs_Extra': ['requests']}
    with pytest.raises(PdmUsageError, match='Group docs-extra already exists in another non-normalized form'):
        project.use_pyproject_dependencies('docs-extra')


def test_group_selection__iter__accepts_normalized_optional_name(project):
    """Patch 1 retains a normalized optional-group selection that Patch 2 discards."""
    project.pyproject.metadata['optional-dependencies'] = {'Docs_Extra': ['requests']}
    selection = GroupSelection(project, default=False, dev=False, groups=['docs-extra'])
    assert list(selection) == ['docs-extra']


def test_caller_add_preserves_new_optional_group_spelling(project, pdm, repository):
    """CLI add writes the original new group spelling only with Patch 1."""
    result = pdm(['add', '--no-sync', '--no-lock', '-G', 'Fresh_Group', 'requests'], obj=project)
    assert result.exit_code == 0
    assert dict(project.pyproject.metadata['optional-dependencies']) == {'Fresh_Group': ['requests>=2.19.1']}


def test_do_lock_normalizes_legacy_group(project, repository):
    """Patch 2 locks a mixed-case legacy group that causes a lookup error with Patch 1."""
    project.pyproject.settings['dev-dependencies'] = {'Old_Tools': []}
    actions.do_lock(project)
    assert project.lockfile.groups == ['default', 'old-tools']


def test_add_dependencies_preserves_existing_raw_group_entries(project):
    """Patch 1 appends to the raw development group instead of losing existing entries."""
    project.pyproject.dependency_groups['QA_Tools'] = ['requests']
    project.add_dependencies(['urllib3'], to_group='QA_Tools', dev=True)
    assert dict(project.pyproject.dependency_groups) == {'QA_Tools': ['requests', 'urllib3']}


def test_resolve_direct_minimal_versions_with_raw_group(project, repository):
    """Patch 2 resolves direct minimal versions despite a mixed-case development group."""
    project.pyproject.dependency_groups['QA_Tools'] = []
    resolver = RLResolver(
        environment=project.environment,
        requirements=[parse_requirement('requests')],
        update_strategy='all',
        strategies={'direct_minimal_versions'},
        target=project.environment.spec,
    )
    assert sorted(resolver.resolve().candidates) == ['certifi', 'chardet', 'idna', 'requests', 'urllib3']


@pytest.fixture
def legacy_dependencies(project):
    """Read an existing legacy development group through the project API."""
    project.pyproject.settings['dev-dependencies'] = {'Old_Tools': ['requests']}
    return list(project.use_pyproject_dependencies('Old_Tools', True)[0])


def test_getfixturevalue_reads_legacy_group_by_declared_name(request):
    """A dynamically requested fixture retrieves raw legacy dependencies only with Patch 1."""
    assert request.getfixturevalue('legacy_dependencies') == ['requests']
