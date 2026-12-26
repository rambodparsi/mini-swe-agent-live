import numpy as np
from xarray.core import dtypes, duck_array_ops


def test_result_type_preserves_scalar_width():
    """Check whether promotion retains a Unicode scalar's length."""
    actual = dtypes.result_type(np.array(['a']), 'longer')
    assert actual == np.dtype('U6')


def test_result_type_preserves_explicit_dtype_width():
    """Check whether promotion retains an explicit string dtype's width."""
    actual = dtypes.result_type(np.dtype('U7'), np.dtype('U3'))
    assert actual == np.dtype('U7')


def test_where_preserves_selected_string_scalar():
    """Check whether a selected long string scalar is truncated."""
    actual = duck_array_ops.where([True, False], np.array(['a', 'b']), 'longer')
    np.testing.assert_array_equal(actual, np.array(['a', 'longer']))
    assert actual.dtype == np.dtype('U6')

