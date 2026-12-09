"""Distinguish deferred font-size handling in the table factory."""
import importlib

import matplotlib as mpl
from matplotlib.figure import Figure
import pytest

mtable = importlib.import_module('matplotlib.table')


@pytest.mark.parametrize('fontsize', [None, 17, 'large'])
def test_fontsize_is_only_applied_after_cells_exist(monkeypatch, fontsize):
    calls = []
    original = mtable.Table.set_fontsize

    def record(self, size):
        calls.append((len(self.get_celld()), size))
        return original(self, size)

    monkeypatch.setattr(mtable.Table, 'set_fontsize', record)
    ax = Figure().subplots()
    result = mtable.table(ax, cellText=[['value']], fontsize=fontsize)

    assert calls == ([] if fontsize is None else [(1, fontsize)])
    assert result in ax.tables


@pytest.mark.parametrize('headers', [False, True])
def test_none_preserves_custom_cell_fontsize(monkeypatch, headers):
    # Customize newly added cells, as an application-specific Table can do.
    original = mtable.Table.add_cell

    def add_custom_cell(self, *args, **kwargs):
        cell = original(self, *args, **kwargs)
        cell.set_fontsize(23)
        return cell

    monkeypatch.setattr(mtable.Table, 'add_cell', add_custom_cell)
    with mpl.rc_context({'font.size': 11}):
        ax = Figure().subplots()
        options = {'rowLabels': ['row'], 'colLabels': ['column']} if headers else {}
        implicit = mtable.table(ax, cellText=[['value']], **options)
        explicit = mtable.table(ax, cellText=[['value']], fontsize=None, **options)

        assert set(explicit.get_celld()) == set(implicit.get_celld())
        for key, cell in implicit.get_celld().items():
            assert cell.get_fontsize() == 23
            assert explicit[key].get_fontsize() == cell.get_fontsize()
