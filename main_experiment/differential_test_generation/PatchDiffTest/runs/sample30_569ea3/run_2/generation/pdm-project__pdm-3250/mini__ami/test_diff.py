from pdm.cli.filters import GroupSelection


def test_GroupSelection__iter__explicit_noncanonical_optional_group(project):
    """Explicit normalized selection preserves the project's original optional key only in Patch 1."""
    project.pyproject.metadata['optional-dependencies'] = {'Docs_Tools': []}
    project.pyproject.write()
    selection = GroupSelection(project, default=False, dev=False, groups=['docs-tools'])
    assert list(selection) == ['Docs_Tools']


def test_GroupSelection__iter__exclude_noncanonical_optional_group(project):
    """Normalized exclusions remove a noncanonical key selected by :all only in Patch 1."""
    project.pyproject.metadata['optional-dependencies'] = {'Docs_Tools': []}
    project.pyproject.write()
    selection = GroupSelection(
        project, default=False, dev=False, groups=[':all'], excluded_groups=['docs-tools']
    )
    assert list(selection) == []


def test_caller_add_preserves_new_group_spelling(project, pdm, repository):
    """CLI add preserves a newly supplied optional-group spelling only in Patch 1."""
    result = pdm(['add', '--no-sync', '--group', 'Docs_Tools', 'requests'], obj=project)
    assert result.exit_code == 0, repr(result.stderr)
    assert set(project.pyproject.metadata['optional-dependencies']) == {'Docs_Tools'}
