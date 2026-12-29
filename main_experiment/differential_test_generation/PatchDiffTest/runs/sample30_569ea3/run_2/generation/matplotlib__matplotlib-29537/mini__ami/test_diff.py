import numpy as np
from matplotlib.figure import Figure
from matplotlib.ticker import ScalarFormatter


def test_set_useOffset_numpy_true_enables_automatic_offsets():
    """NumPy true enables automatic offsets rather than a fixed offset of one."""
    formatter = ScalarFormatter()
    formatter.set_useOffset(np.bool_(True))
    assert formatter.get_useOffset()


def test_ticklabel_format_numpy_true_formats_with_automatic_offset():
    """Forwarded NumPy true produces relative tick labels, not fixed-one labels."""
    ax = Figure().subplots()
    ax.set_xlim(100000, 100008)
    ax.set_xticks([100000, 100002, 100004, 100006, 100008])
    ax.ticklabel_format(
        axis="x", useOffset=np.bool_(True), style="plain",
        useMathText=False, useLocale=False,
    )
    formatter = ax.xaxis.get_major_formatter()
    assert formatter.format_ticks(ax.get_xticks()) == ["0", "2", "4", "6", "8"]


def test_ScalarFormatter__init___numpy_false_resets_offset_to_integer():
    """NumPy false initializes a zero integer offset instead of a boolean offset."""
    formatter = ScalarFormatter(useOffset=np.bool_(False))
    assert type(formatter.offset) is int
    assert formatter.offset == 0
