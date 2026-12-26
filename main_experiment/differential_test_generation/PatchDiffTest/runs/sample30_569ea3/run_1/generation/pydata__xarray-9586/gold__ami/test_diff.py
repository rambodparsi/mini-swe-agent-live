import numpy as np

from xarray.core import dtypes


def test_result_type_string_arrays_drop_declared_width():
    """Patch 2 drops array string widths, whereas Patch 1 retains them."""
    first = np.array(["cat"], dtype="U30")
    second = np.array(["ox"], dtype="U20")

    assert dtypes.result_type(first, second) == np.dtype("U")
