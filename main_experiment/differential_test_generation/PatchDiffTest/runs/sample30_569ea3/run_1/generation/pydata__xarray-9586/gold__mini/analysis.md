# Behavioral differences to test

Patch 1 preserves the length of Python string/bytes scalars by converting them to NumPy arrays. It also leaves fixed-width NumPy string arrays and dtype objects unchanged. Patch 2 discards those widths, using the corresponding string scalar types instead.

- `dtypes.result_type`: Python text/bytes scalars and explicitly sized NumPy string dtype objects should reveal sized versus unsized result dtypes. Numeric/string mixtures are not useful here because both patches retain the object-promotion rule.
- `utils.maybe_coerce_to_str`: this function uses `result_type` on original coordinates when converting a pandas index. String coordinate arrays whose allocated width exceeds their actual contents should reveal preservation versus recalculation of the output width.
- `duck_array_ops.concatenate`: this function uses `as_shared_dtype`, which obtains its shared dtype from `result_type`. Concatenating fixed-width string arrays with excess capacity should reveal preservation versus recalculation of the final string width.

The tests will exercise only the named target functions, using standard NumPy arrays/dtypes and pandas indexes. Exact output widths will be measured under both patches before assertions are finalized.

## Observed results

Diagnostic runs with `difftest` established:

| Input / operation | Patch 1 | Patch 2 |
| --- | --- | --- |
| `result_type('orchard')` | `U7` | `U0` |
| `result_type(b'orchard')` | `S7` | `S0` |
| `result_type(dtype('U19'), dtype('U5'))` | `U19` | `U0` |
| Coerce index from padded `U19` / `U11` coordinates containing oak and elm | `U3` | `U3` |
| Coerce empty padded Unicode coordinates | `U1` | `U1` |
| Coerce padded byte-string coordinates | `S3` | `S3` |
| Coerce mixed text/bytes coordinates | unchanged object index | unchanged object index |
| Concatenate padded `S19` / `S11` NumPy arrays | `S19` | `S19` |
| Concatenate padded `U19` / `U11` Dask arrays | `U19`, including computed result | `U19`, including computed result |

The two retained tests assert observed Patch 1 results. One covers value-bearing Python scalars; the other covers explicit dtype specifications without values.

No distinguishing test was found for `maybe_coerce_to_str`: changing string width did not affect whether coercion occurred or the resulting width in the tested supported coordinate cases. No distinguishing test was found for `concatenate`: despite different intermediate promotion widths, the tested array conversions and concatenations retained their original fixed-width storage under both patches. These are no-difference findings for the tested inputs, not a claim of equivalence for every possible array backend.
