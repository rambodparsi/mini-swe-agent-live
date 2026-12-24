import numpy as np

from xarray.core import dtypes


def test_result_type_python_string_scalar_width():
    """Python string scalar length is retained only by Patch 1."""
    actual = dtypes.result_type("hello")
    assert actual == np.dtype("U5")


def test_result_type_fixed_width_bytes_array():
    """A NumPy byte array's declared width is retained only by Patch 1."""
    array = np.array([b"ab"], dtype="S12")
    actual = dtypes.result_type(array)
    assert actual == np.dtype("S12")
