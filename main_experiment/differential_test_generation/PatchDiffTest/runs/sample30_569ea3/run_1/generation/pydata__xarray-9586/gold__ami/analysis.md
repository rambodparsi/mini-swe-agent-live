# Patch comparison

Patch 1 normalizes Python string/bytes values and explicit NumPy string dtype
objects, but leaves arrays unchanged. Patch 2 additionally normalizes objects
whose `dtype` is a NumPy fixed-width string dtype, replacing them with the
corresponding length-free scalar type. Explicit dtype inputs therefore appear
equivalent between patches; fixed-width string array inputs reveal the change.
Numeric inputs and string/numeric or bytes/unicode combinations subject to
xarray's object promotion are not promising distinguishing cases.

## Target paths and revealing inputs

- `xarray/core/dtypes.py - result_type`: called directly with a Unicode array
  whose declared dtype is wider than its contents. Patch 1 retains the declared
  width; Patch 2 should return the length-free Unicode dtype. A bytes array is
  another affected input class.
- `xarray/core/utils.py - maybe_coerce_to_str`: passes original coordinate arrays
  to `result_type`, then uses the selected string dtype when converting the
  index. An index built from short strings with overallocated Unicode coordinate
  dtypes should retain padding width under Patch 1 but infer actual content width
  under Patch 2.
- `xarray/core/duck_array_ops.py - concatenate`: uses `as_shared_dtype`, which
  obtains a shared dtype through `result_type`. Concatenating overallocated bytes
  arrays should preserve declared widths under Patch 1, while Patch 2 can infer
  widths from values during conversion. Empty arrays may additionally expose the
  minimum width selected during conversion.

These are hypotheses from the supplied patch and call traces. Runtime probes
will establish exact outputs before assertions are written. Tests will call only
the named target interfaces and inspect public return values and dtypes.

## Observed results and final test selection

The initial downstream hypotheses did not hold. Probes run under both patches
established the following:

| Input / operation | Patch 1 | Patch 2 |
| --- | --- | --- |
| result_type of Unicode arrays containing `cat` (U30) and `ox` (U20) | U30 | U0 |
| maybe_coerce_to_str with the corresponding appended index | U3, same values | U3, same values |
| concatenate of those NumPy arrays | U30, same values | U30, same values |
| concatenate of corresponding Dask arrays, including compute | U30, same values | U30, same values |
| maybe_coerce_to_str with corresponding bytes arrays | S3, same values | S3, same values |
| concatenate with corresponding bytes arrays | S30, same values | S30, same values |
| maybe_coerce_to_str with empty Unicode / bytes arrays | U1 / S1 | U1 / S1 |
| concatenate with empty Unicode / bytes arrays | U30 / S30 | U30 / S30 |

The final test asserts Patch 2's observed U0 result directly. One test suffices
for the normalization difference; bytes arrays would exercise the same change.

For maybe_coerce_to_str, normalization preserves string kind, and the downstream
conversion infers width from the index contents in both versions. No difference
was found for this target. For concatenate, unsized string conversion does not
shrink the original arrays' storage widths; the resulting concatenation retains
the maximum input width in both versions. This was also observed with Dask.
No distinguishing test was found for that target either. These conclusions are
limited to the valid input classes examined; they do not claim equivalence for
every conceivable array backend.
