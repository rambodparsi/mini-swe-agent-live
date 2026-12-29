# Behavioral analysis

Patch 1 preserves the length of Python str/bytes values by converting them to
zero-dimensional NumPy arrays before promotion. Existing NumPy arrays and dtype
objects keep their declared fixed width. Patch 2 instead maps both scalar strings
and NumPy fixed-width string arrays/dtypes to their unsized scalar type. Numeric
promotion and the special mixed-type-to-object rules are not changed.

## result_type

This is the direct caller of the modified preprocessing function, both when
classifying input kinds and when computing the final dtype. A nonempty Python
string (or bytes value) reveals Patch 1's retained scalar width versus Patch 2's
unsized dtype. A fixed-width NumPy dtype, such as U20, reveals a separate change:
Patch 1 retains the explicit width while Patch 2 discards it. These are distinct
input classes affected by the two different edits.

## maybe_coerce_to_str

This function calls result_type on original coordinate arrays before converting
a pandas Index back to a string array. Original Unicode coordinates with excess
allocated width (e.g. U20 containing short words) reveal whether that width is
preserved or recomputed from actual index values. Patch 1 is expected to preserve
U20; Patch 2 is expected to let NumPy infer a shorter width.

## concatenate

The shared-dtype conversion calls result_type before concatenating the converted
arrays. Fixed-width string arrays whose allocated width exceeds the lengths of
their actual contents reveal whether the shared dtype retains that width or
recalculates it during conversion. An empty fixed-width string array is another
possible witness if conversion of populated arrays preserves the source width.
Actual observations will determine the assertions; no patch is presumed correct.

# Observed results before writing tests

Direct execution with each patched repository on PYTHONPATH gave:

| Call | Patch 1 | Patch 2 |
| --- | --- | --- |
| result_type('hello') | U5 | U0 |
| result_type(np.dtype('U20')) | U20 | U0 |
| maybe_coerce_to_str(Index(['a', 'bb']), [U20 array, U10 array]) | U2 | U2 |
| concatenate([U20 ['a'], U10 ['bb']]) | U20 | U20 |

The anticipated downstream width differences did not materialize. Additional
probes of empty arrays, empty strings, populated arrays, and both Unicode and
byte-string dtypes also agreed for both downstream functions. Dask-backed
concatenation likewise preserved U20 in both patches.

For maybe_coerce_to_str, the output width is inferred from index contents in
both patches, so the changed intermediate fixed width does not survive to the
returned value. The string kind, which determines eligibility for coercion,
remains unchanged. No distinguishing test was found for this target.

For concatenate, conversion to an unsized NumPy string dtype retains the source
array's width; concatenation then chooses the maximum width in both patches.
The changed intermediate dtype therefore does not change these returned arrays.
The object-promotion cases are unchanged as well. No distinguishing test was
found for this target.

The test file will contain two direct result_type tests: one for scalar value
length preservation, and one for an explicitly supplied fixed-width dtype.
These isolate Patch 1's scalar change and Patch 2's dtype-object change.

# Final validation

`difftest /work/test_diff.py` reported both tests passing under Patch 1 and
failing under Patch 2, with no validity warnings. The explicit dtype test also
passes on the base repository; the scalar-length test fails on the base.
