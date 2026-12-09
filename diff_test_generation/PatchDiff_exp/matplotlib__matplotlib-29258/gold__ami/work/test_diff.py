"""Check whether fontsize=None preserves custom cell typography.

Patch 2 treats None like an omitted fontsize. Patch 1 instead forwards None
into every completed cell, resetting its font size to rcParams['font.size'].
Custom cells make that distinction visible without relying on rendering.
"""
import importlib

import matplotlib as mpl
from matplotlib.figure import Figure
import pytest


table_module = importlib.import_module('matplotlib.table')


@pytest.mark.parametrize('headers', [False, True])
@pytest.mark.parametrize('colours_only', [False, True])
def test_none_fontsize_preserves_custom_cell_style(monkeypatch, headers,
                                                   colours_only):
    class StyledCell(table_module.Cell):
        def __init__(self, *args, **kwargs):
            kwargs.setdefault('fontproperties', {'size': 23})
            super().__init__(*args, **kwargs)

    monkeypatch.setattr(table_module, 'Cell', StyledCell)
    with mpl.rc_context({'font.size': 9}):
        ax = Figure().subplots()
        options = ({'cellColours': [['white', 'gray']]} if colours_only
                   else {'cellText': [['a', 'b']]})
        if headers:
            options.update(rowLabels=['row'], colLabels=['A', 'B'])

        omitted = table_module.table(ax, **options)
        explicit_none = table_module.table(ax, fontsize=None, **options)

        assert len(explicit_none.get_celld()) == (5 if headers else 2)
        assert set(explicit_none.get_celld()) == set(omitted.get_celld())
        for key, cell in explicit_none.get_celld().items():
            assert omitted[key].get_fontsize() == 23
            # Patch 2 retains 23; Patch 1 resets this value to 9.
            assert cell.get_fontsize() == omitted[key].get_fontsize()
