import numpy as np
from matplotlib.figure import Figure
from matplotlib.ticker import ScalarFormatter


def test_set_useOffset_numpy_bool_enables_automatic_mode():
    """NumPy true enables automatic mode rather than forcing offset one."""
    formatter = ScalarFormatter(useOffset=25)
    formatter.set_useOffset(np.bool_(True))
    assert formatter.get_useOffset()


def test_ticklabel_format_numpy_bool_small_tick_labels():
    """The axes wrapper distinguishes automatic mode from a forced unit offset."""
    ax = Figure().subplots()
    ax.set_xlim(0, 4)
    ax.set_xticks([0, 2, 4])
    ax.ticklabel_format(axis='x', style='plain', useOffset=np.bool_(True))
    formatter = ax.xaxis.get_major_formatter()
    assert formatter.format_ticks([0, 2, 4]) == ['0', '2', '4']


def test_ScalarFormatter_init_numpy_bool_large_offset():
    """Constructor NumPy true permits selection of a large common offset."""
    ax = Figure().subplots()
    ax.set_xlim(100000, 100008)
    ax.set_xticks([100000, 100002, 100004, 100006, 100008])
    formatter = ScalarFormatter(
        useOffset=np.bool_(True), useMathText=False, useLocale=False)
    formatter.set_scientific(False)
    ax.xaxis.set_major_formatter(formatter)
    formatter.format_ticks([100000, 100002, 100004, 100006, 100008])
    assert formatter.get_offset() == '+1e5'
