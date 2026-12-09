"""Check that table() defers fontsize updates until its cells exist.

Patch 1 removes fontsize from constructor kwargs and applies non-None values
once, after creating every cell. Patch 2 leaves it in constructor kwargs,
causing an additional, observable set_fontsize call on an empty table.
For None, Patch 1 makes no call whereas Patch 2 makes two.
"""

import pytest
import matplotlib as mpl
from matplotlib.figure import Figure
from matplotlib.table import Table, table


@pytest.mark.parametrize('fontsize', [18, 'large', None])
@pytest.mark.parametrize('headers', [False, True])
def test_table_fontsize_is_deferred(monkeypatch, fontsize, headers):
    calls = []
    original = Table.set_fontsize

    def record_fontsize(self, size):
        calls.append((frozenset(self.get_celld()), size))
        return original(self, size)

    monkeypatch.setattr(Table, 'set_fontsize', record_fontsize)
    with mpl.rc_context({'font.size': 10}):
        ax = Figure().subplots()
        options = {}
        if headers:
            options.update(rowLabels=['r1', 'r2'], colLabels=['c1', 'c2'])
        result = table(ax, cellText=[['a', 'b'], ['c', 'd']],
                       fontsize=fontsize, **options)

        expected_cells = {(1, 0), (1, 1), (2, 0), (2, 1),
                          (0, 0), (0, 1), (1, -1), (2, -1)} if headers else {
                              (0, 0), (0, 1), (1, 0), (1, 1)}
        assert set(result.get_celld()) == expected_cells
        assert result in ax.tables
        expected_size = {18: 18, 'large': 12, None: 10}[fontsize]
        assert all(cell.get_fontsize() == pytest.approx(expected_size)
                   for cell in result.get_celld().values())
        # This checks the factory's lifecycle, not just the final appearance:
        # no empty-table update, and None is treated as an omitted fontsize.
        assert calls == ([] if fontsize is None else
                         [(frozenset(expected_cells), fontsize)])
