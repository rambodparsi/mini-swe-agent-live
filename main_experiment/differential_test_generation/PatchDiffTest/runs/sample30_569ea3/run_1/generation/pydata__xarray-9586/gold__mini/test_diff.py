import numpy as np

from xarray.core import dtypes


def test_result_type_scalar_width():
    """Check preservation versus removal of Python string scalar lengths."""
    assert dtypes.result_type('orchard') == np.dtype('U7')
    assert dtypes.result_type(b'orchard') == np.dtype('S7')


def test_result_type_explicit_width():
    """Check preservation versus removal of explicit NumPy dtype widths."""
    actual = dtypes.result_type(np.dtype('U19'), np.dtype('U5'))
    assert actual == np.dtype('U19')
