import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.ticker import ScalarFormatter


def test_set_useOffset_numpy_bool_reenables_automatic():
    """Check whether NumPy true re-enables automatic offset calculation."""
    formatter = ScalarFormatter(useOffset=12.5)
    formatter.set_useOffset(np.bool_(True))
    assert formatter.get_useOffset() == np.bool_(True)


def test_ticklabel_format_numpy_bool_tick_labels():
    """Check automatic tick subtraction versus an explicit offset of one."""
    figure = Figure()
    FigureCanvasAgg(figure)
    ax = figure.subplots()
    ax.set_xlim(100000, 100008)
    ax.set_xticks([100000, 100002, 100004, 100006, 100008])
    ax.ticklabel_format(axis='x', style='plain', useOffset=np.bool_(True),
                        useLocale=False, useMathText=False)
    figure.canvas.draw()
    assert [label.get_text() for label in ax.get_xticklabels()] == [
        '0', '2', '4', '6', '8'
    ]


def test_init_numpy_bool_initial_offset():
    """Check whether a NumPy true constructor argument initializes offset to zero."""
    formatter = ScalarFormatter(useOffset=np.bool_(True))
    assert formatter.offset == 0
