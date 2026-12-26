import numpy as np
from matplotlib.figure import Figure
from matplotlib.ticker import ScalarFormatter


def test_set_useOffset_numpy_true_enables_automatic_mode():
    """NumPy True enables automatic mode rather than forcing offset one."""
    formatter = ScalarFormatter(useOffset=42)
    formatter.set_useOffset(np.bool_(True))
    assert formatter.get_useOffset()


def test_ticklabel_format_numpy_true_uses_shared_offset():
    """NumPy True produces relative tick labels rather than subtracting one."""
    ax = Figure().subplots()
    ax.set_xlim(100000, 100008)
    ax.set_xticks([100000, 100002, 100004, 100006, 100008])
    ax.ticklabel_format(
        axis='x', style='plain', useOffset=np.bool_(True),
        useLocale=False, useMathText=False,
    )
    formatter = ax.xaxis.get_major_formatter()
    assert formatter.format_ticks(ax.get_xticks()) == ['0', '2', '4', '6', '8']


def test_ScalarFormatter_init_numpy_true_clears_forced_offset():
    """Construction with NumPy True starts at zero offset, not offset one."""
    formatter = ScalarFormatter(useOffset=np.bool_(True))
    assert formatter.offset == 0
