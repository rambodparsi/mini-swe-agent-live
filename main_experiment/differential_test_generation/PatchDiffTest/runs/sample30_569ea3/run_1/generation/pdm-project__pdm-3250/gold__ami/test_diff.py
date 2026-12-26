import pytest
from pdm.cli import actions
from pdm.cli.filters import GroupSelection
from pdm.exceptions import PdmUsageError
from pdm.models.requirements import parse_requirement
from pdm.resolver.resolvelib import RLResolver


def test_iter_groups_retains_raw_development_name(project):
    """Patch 1 enumerates raw development names rather than canonical names."""
    project.pyproject.dependency_groups['Build_Tools'] = []
    assert set(project.iter_groups()) == {'default', 'Build_Tools'}


def test_use_pyproject_dependencies_raw_development_lookup(project):
    """Patch 1 reads an existing development group by its exact raw name."""
    project.pyproject.dependency_groups['Build_Tools'] = ['demo']
    assert list(project.use_pyproject_dependencies('Build_Tools', True)[0]) == ['demo']


def test_iter_optional_all_canonicalizes_names(project):
    """Patch 1 canonicalizes optional groups expanded from :all."""
    project.pyproject.metadata['optional-dependencies'] = {'Feature_Set': []}
    assert list(GroupSelection(project, default=False, dev=False, groups=[':all'])) == ['feature-set']


def test_caller_preserves_new_group_spelling(project, pdm, repository):
    """Patch 1 preserves the destination spelling when adding a new optional group."""
    pdm(['add', '--no-sync', '--no-lock', '-G', 'Feature_Set', 'requests'], obj=project, strict=True)
    assert set(project.pyproject.metadata['optional-dependencies']) == {'Feature_Set'}


def test_do_lock_raw_development_group(project, repository):
    """Patch 1 fails to lock a noncanonical development group enumerated by raw name."""
    project.pyproject.dependency_groups['Build_Tools'] = []
    with pytest.raises(PdmUsageError, match='Non-exist group Build_Tools'):
        actions.do_lock(project)


@pytest.fixture
def insert_conflicting_group(project):
    project.pyproject.metadata['optional-dependencies'] = {'Feature_Set': ['requests']}
    project.add_dependencies(['pytz'], to_group='feature-set')
    return project


def test_getfixturevalue_add_dependencies_collision(request):
    """Patch 1 rejects a normalized-name collision during dynamic fixture insertion."""
    with pytest.raises(PdmUsageError, match='already exists in another non-normalized form'):
        request.getfixturevalue('insert_conflicting_group')


def test_resolve_direct_minimal_raw_development_group(project, repository):
    """Patch 1 fails direct-minimal dependency discovery for a raw development name."""
    project.pyproject.dependency_groups['Build_Tools'] = ['requests']
    resolver = RLResolver(
        environment=project.environment,
        requirements=[parse_requirement('requests')],
        update_strategy='all',
        strategies={'direct_minimal_versions'},
        target=project.environment.spec,
        tracked_names=set(),
    )
    with pytest.raises(PdmUsageError, match='Non-exist group Build_Tools'):
        resolver.resolve()
