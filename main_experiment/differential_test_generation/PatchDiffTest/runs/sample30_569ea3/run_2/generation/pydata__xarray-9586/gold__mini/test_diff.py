import numpy as np

from xarray.core import dtypes


def test_result_type_preserves_python_string_length():
    """Patch 1 retains scalar string length while Patch 2 returns unsized Unicode."""
    assert dtypes.result_type("hello") == np.dtype("U5")


def test_result_type_preserves_explicit_string_dtype_width():
    """Patch 1 preserves a supplied dtype's width while Patch 2 removes it."""
    assert dtypes.result_type(np.dtype("U20")) == np.dtype("U20")
