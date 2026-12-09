"""Check when the table factory applies its fontsize keyword."""

import pytest
from matplotlib.figure import Figure
from matplotlib.table import Table, table


@pytest.mark.parametrize('fontsize', [None, 17, 'large'])
@pytest.mark.parametrize('headers', [False, True])
def test_fontsize_applied_only_to_populated_table(monkeypatch, fontsize, headers):
    calls = []
    original = Table.set_fontsize

    def record_set_fontsize(self, size):
        calls.append((size, len(self.get_celld())))
        return original(self, size)

    monkeypatch.setattr(Table, 'set_fontsize', record_set_fontsize)
    ax = Figure().subplots()
    options = {}
    if headers:
        options.update(rowLabels=['first', 'second'], colLabels=['a', 'b'])
    result = table(ax, cellText=[['1', '2'], ['3', '4']],
                   fontsize=fontsize, **options)

    expected_cells = 8 if headers else 4
    assert len(result.get_celld()) == expected_cells
    assert calls == ([] if fontsize is None else [(fontsize, expected_cells)])
    if fontsize == 17:
        assert all(cell.get_fontsize() == 17
                   for cell in result.get_celld().values())
    assert result in ax.tables
