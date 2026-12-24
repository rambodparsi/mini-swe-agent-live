# Behavioral analysis

## Patch difference
Both patches replace fixed-width NumPy string dtype arguments with their
width-free scalar types. Both also normalize Python str/bytes instances.
Patch 1 leaves arrays and NumPy string scalars unchanged. Patch 2 looks at an
argument's dtype, so also drops widths from fixed-width Unicode/byte arrays
and NumPy string scalars. Non-string arrays and mixed-kind object-promotion
rules are not intended to differ.

## Target relationships and revealing inputs
- `xarray/core/dtypes.py - result_type`: directly uses the changed preprocessing
  on each argument, both for promotion checks and final dtype calculation.
  A Unicode array with spare storage width should retain that width under
  Patch 1 and yield a width-free Unicode dtype under Patch 2. A NumPy bytes
  scalar is a separate input class that may likewise lose its width.
- `xarray/core/utils.py - maybe_coerce_to_str`: obtains a dtype by calling
  result_type on original coordinate arrays, then converts a pandas Index.
  Original Unicode coordinates with declared width larger than their actual
  strings should preserve padding capacity under Patch 1; Patch 2's generic
  string conversion should recalculate width from the actual index values.
- `xarray/core/duck_array_ops.py - concatenate`: shared-dtype conversion calls
  result_type before concatenating. Byte arrays whose declared widths exceed
  their actual contents should retain declared width under Patch 1, while
  Patch 2 should recalculate widths during conversion. This should change
  output dtype without changing string values.

These predictions will be checked with difftest before final assertions are
written. Tests will use only the named functions and observable result values
and dtypes, without inspecting implementation source or patching project code.

## Observed results and final coverage
Probes were run with difftest under both patches:

| Input / operation | Patch 1 | Patch 2 |
| --- | --- | --- |
| result_type on U12 ndarray | U12 | U0 |
| result_type on S12 ndarray | S12 | S0 |
| result_type on np.str_ scalar | U0 | U0 |
| result_type on np.bytes_ scalar | S0 | S0 |
| maybe_coerce_to_str, U12/U9 original arrays, values a/bbb | U3 | U3 |
| concatenate, S12/S9 arrays, values a/bbb | S12 | S12 |
| concatenate, equivalent Dask byte arrays | S12 | S12 |
| concatenate, equivalent Dask Unicode arrays | U12 | U12 |
| maybe_coerce_to_str, equivalent Dask originals | U3 | U3 |

Thus the initial predictions for the downstream functions were not borne out.
Python-compatible NumPy string scalars already follow the str/bytes branch in
both patches. Array inputs, in contrast, distinguish result_type directly.
Only one array-width test is retained: the byte case would repeat the same
normalization difference.

No distinguishing test was found for maybe_coerce_to_str: both result dtypes
have the same string kind and scalar type, and the observed Index conversion
recalculates width from values in both patches.

No distinguishing test was found for concatenate: although result_type loses
the declared width under Patch 2, converting the arrays to a generic string
dtype preserves their existing widths in the observed NumPy and Dask cases;
concatenation therefore retains the maximum original width in both patches.
Mixed numeric/string and bytes/Unicode inputs retain the same object-promotion
rule under both patches, so they do not supply a separate difference.
