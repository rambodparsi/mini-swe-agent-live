import numpy as np

from xarray.core import dtypes


def test_result_type_unicode_array_drops_declared_width():
    """Patch 2 drops an array's Unicode width; Patch 1 retains it."""
    array = np.array(['cat'], dtype='U20')

    actual = dtypes.result_type(array)

    assert actual == np.dtype('U0')
