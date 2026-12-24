import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.ticker import ScalarFormatter


def test_set_useOffset_numpy_true_enables_auto_mode():
    """NumPy true selects automatic mode rather than a forced numeric offset."""
    formatter = ScalarFormatter(useOffset=25)
    formatter.set_useOffset(np.bool_(True))
    assert formatter.get_useOffset()


def test_ticklabel_format_numpy_true_displays_relative_ticks():
    """NumPy true produces automatic relative tick labels instead of subtracting one."""
    fig = Figure()
    FigureCanvasAgg(fig)
    ax = fig.subplots()
    ax.set_xlim(100000, 100008)
    ax.set_xticks([100000, 100002, 100004, 100006, 100008])
    ax.ticklabel_format(axis="x", style="plain", useOffset=np.bool_(True))
    fig.canvas.draw()
    assert ax.get_xticklabels()[0].get_text() == "0"


def test_ScalarFormatter___init___numpy_true_initial_offset():
    """Construction with NumPy true starts with zero rather than a forced offset of one."""
    formatter = ScalarFormatter(useOffset=np.bool_(True))
    assert formatter.offset == 0
