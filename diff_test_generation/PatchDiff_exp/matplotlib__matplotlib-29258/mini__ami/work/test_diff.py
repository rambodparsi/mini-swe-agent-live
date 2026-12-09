"""Explicit fontsize=None preserves cell defaults only under Patch 1."""
import matplotlib as mpl
from matplotlib.figure import Figure
from matplotlib.table import table
import pytest


class ChangeDefaultFont:
    """A valid cell value whose string conversion updates the font default."""

    def __str__(self):
        mpl.rcParams['font.size'] = 23
        return 'changed'


@pytest.mark.parametrize('headers', [False, True])
def test_none_fontsize_preserves_existing_cell_fonts(headers):
    # Text values need not be strings.  The first cell is constructed before
    # the second value changes rcParams.  Patch 1 treats None as "do nothing";
    # Patch 2 calls set_fontsize(None), resetting even the first cell to 23.
    with mpl.rc_context({'font.size': 11}):
        ax = Figure().subplots()
        labels = ({'rowLabels': ['row'], 'colLabels': ['one', 'two']}
                  if headers else {})
        result = table(ax, cellText=[['original', ChangeDefaultFont()]],
                       fontsize=None, **labels)
        row = 1 if headers else 0
        assert mpl.rcParams['font.size'] == 23
        assert result[row, 0].get_text().get_text() == 'original'
        assert result[row, 1].get_text().get_text() == 'changed'
        assert result[row, 0].get_fontsize() == 11
        assert result in ax.tables


def test_fontsize_is_applied_only_after_cells_exist(monkeypatch):
    # Also expose the extra constructor-time setter invocation directly,
    # without replacing its implementation or altering the returned table.
    from matplotlib.table import Table

    calls = []
    original = Table.set_fontsize

    def record(self, size):
        calls.append((len(self.get_celld()), size))
        return original(self, size)

    monkeypatch.setattr(Table, 'set_fontsize', record)
    result = table(Figure().subplots(), cellText=[['a', 'b']], fontsize=17)
    assert [cell.get_fontsize() for cell in result.get_celld().values()] == [17, 17]
    assert calls == [(2, 17)]
