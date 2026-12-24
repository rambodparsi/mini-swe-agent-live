import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.ticker import ScalarFormatter


def test_set_useOffset_numpy_true_enables_automatic_mode():
    """NumPy true enables automatic mode instead of selecting a fixed offset."""
    formatter = ScalarFormatter(useOffset=17)
    formatter.set_useOffset(np.bool_(True))
    assert formatter.get_useOffset() == True


def test_ticklabel_format_numpy_true_uses_relative_tick_labels():
    """Forwarding NumPy true produces automatic-offset rather than offset-one labels."""
    fig = Figure()
    FigureCanvasAgg(fig)
    ax = fig.subplots()
    ax.set_xlim(100000, 100008)
    ax.set_xticks([100000, 100002, 100004, 100006, 100008])
    ax.ticklabel_format(
        axis='x', style='plain', useOffset=np.bool_(True),
        useLocale=False, useMathText=False,
    )
    fig.canvas.draw()
    assert [label.get_text() for label in ax.get_xticklabels()] == [
        '0', '2', '4', '6', '8',
    ]


def test_ScalarFormatter__init__numpy_true_initial_offset():
    """Construction with NumPy true starts at zero instead of a forced offset of one."""
    formatter = ScalarFormatter(useOffset=np.bool_(True))
    assert formatter.offset == 0
