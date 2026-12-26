# Patch comparison and test plan

Patch 1 converts string and byte scalars to NumPy arrays, retaining their lengths. Patch 2 converts those scalars to their Python types and additionally converts explicit NumPy Unicode/byte dtypes to unsized scalar types.

- `result_type`: a short string array combined with a longer string scalar can expose scalar-width preservation. Explicit fixed-width string dtypes can separately expose Patch 2's removal of dtype widths. Unicode and byte strings are candidate inputs.
- `where`: its shared-dtype promotion calls `result_type`; selecting a longer string scalar alongside a short string array can reveal truncation in the returned values.
- `maybe_coerce_to_str`: its call to `result_type` uses the original coordinates. Array coordinates of different string widths will check whether the patches affect this pathway. If original coordinate arrays retain their widths under both patches, this function may have no difference for ordinary supported inputs.

Tests will use the named entry points, without replacing project code or inspecting source. Concrete assertions will be chosen only after observing outputs.

## Observed results

`difftest` confirmed these differences:

1. `result_type(np.array(['a']), 'longer')` returns `U6` with Patch 1 and `U1` with Patch 2. The scalar-width test covers this difference.
2. `result_type(np.dtype('U7'), np.dtype('U3'))` returns `U7` with Patch 1 and `U0` with Patch 2. The explicit-dtype test covers this separate input class.
3. `where([True, False], np.array(['a', 'b']), 'longer')` returns `['a', 'longer']` with dtype `U6` under Patch 1, versus `['a', 'l']` with dtype `U1` under Patch 2. This exposes promotion's effect on returned data, not only dtype metadata.

No difference was found for `maybe_coerce_to_str`. Probes using Unicode coordinate arrays with different declared widths, byte coordinate arrays, mixed Unicode/byte arrays, numeric arrays, and string scalar coordinates produced identical outputs under both patches. In the Unicode and byte cases the resulting widths matched the actual index values, rather than the original coordinate widths. The observed scalar/dtype width differences therefore did not survive this entry point in the checked input classes. No non-distinguishing test is retained for this target.

The retained tests all assert observed Patch 1 behavior; each fails under Patch 2. Neither outcome is designated as the intended behavior.
