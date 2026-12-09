"""Distinguish whether table() applies fontsize to an empty Table."""

import pytest

from matplotlib.figure import Figure
from matplotlib.table import Table, table


@pytest.mark.parametrize("fontsize", [None, 8, 17.5, "large"])
@pytest.mark.parametrize("headers", [False, True])
def test_fontsize_is_only_applied_after_cells_exist(monkeypatch, fontsize, headers):
    calls = []
    original = Table.set_fontsize

    def record_set_fontsize(self, size):
        calls.append((size, frozenset(self.get_celld())))
        return original(self, size)

    monkeypatch.setattr(Table, "set_fontsize", record_set_fontsize)
    ax = Figure().subplots()
    labels = (
        {"rowLabels": ["r1", "r2"], "colLabels": ["c1", "c2"]}
        if headers else {}
    )
    result = table(
        ax, cellText=[["a", "b"], ["c", "d"]],
        fontsize=fontsize, **labels,
    )

    expected_cells = {(0, 0), (0, 1), (1, 0), (1, 1)}
    if headers:
        expected_cells = {
            (0, 0), (0, 1), (1, 0), (1, 1),
            (2, 0), (2, 1), (1, -1), (2, -1),
        }
    assert set(result.get_celld()) == expected_cells
    assert result in ax.tables
    if fontsize is None:
        assert calls == []
    else:
        assert calls == [(fontsize, frozenset(expected_cells))]
