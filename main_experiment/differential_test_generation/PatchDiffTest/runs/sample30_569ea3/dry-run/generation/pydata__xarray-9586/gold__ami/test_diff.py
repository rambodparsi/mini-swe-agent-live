import numpy as np

from xarray.core import dtypes


def test_result_type_unicode_array_discards_declared_width():
    """Patch 2 drops an ndarray's fixed Unicode width; Patch 1 retains it."""
    values = np.array(['a', 'bb'], dtype='U12')

    actual = dtypes.result_type(values)

    assert actual == np.dtype('U0')
