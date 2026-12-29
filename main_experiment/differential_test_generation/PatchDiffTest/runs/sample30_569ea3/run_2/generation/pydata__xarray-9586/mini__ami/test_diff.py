import numpy as np
import pytest

from xarray.core import dtypes, duck_array_ops


def test_result_type_preserves_text_scalar_width():
    """Patch 1 preserves a text scalar's width; Patch 2 returns unsized Unicode."""
    actual = dtypes.result_type('longer')
    assert actual == np.dtype('U6')


def test_result_type_preserves_explicit_unicode_dtype_width():
    """Patch 1 retains an explicit Unicode dtype's width; Patch 2 erases it."""
    actual = dtypes.result_type(np.dtype('U8'))
    assert actual == np.dtype('U8')


@pytest.mark.parametrize(
    'values, replacement, expected',
    [
        (np.array(['a', 'b']), 'longer', np.array(['a', 'longer'])),
        (np.array([b'a', b'b']), b'longer', np.array([b'a', b'longer'])),
    ],
    ids=['unicode', 'bytes'],
)
def test_where_preserves_long_scalar(values, replacement, expected):
    """Patch 1 preserves a longer string scalar where Patch 2 truncates it."""
    actual = duck_array_ops.where([True, False], values, replacement)
    np.testing.assert_array_equal(actual, expected)
    assert actual.dtype == expected.dtype
