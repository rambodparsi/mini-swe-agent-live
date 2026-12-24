import numpy as np
from numpy.testing import assert_array_equal

from xarray.core import dtypes, duck_array_ops


def test_result_type_preserves_long_string_scalar_width():
    """Patch 1 includes the Python string scalar's width in promotion."""
    actual = dtypes.result_type(np.array(['a']), 'longer')
    assert actual == np.dtype('U6')


def test_result_type_preserves_explicit_unicode_dtype_width():
    """Patch 1 retains explicit Unicode dtype widths that Patch 2 erases."""
    actual = dtypes.result_type(np.dtype('U3'), np.dtype('U9'))
    assert actual == np.dtype('U9')


def test_where_preserves_selected_long_string_scalar():
    """Patch 1 preserves the selected scalar while Patch 2 truncates it."""
    actual = duck_array_ops.where(
        [True, False], np.array(['a', 'b']), 'longer'
    )
    assert_array_equal(actual, np.array(['a', 'longer']))
