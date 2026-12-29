# Behavioral analysis

The patches change preprocessing used by `dtypes.result_type` in two ways:

* Patch 1 converts Python text/bytes scalars to zero-dimensional arrays, preserving their lengths. Patch 2 converts those scalars to the corresponding scalar type, losing their lengths. String scalars alone or combined with shorter string arrays should expose this difference.
* Patch 1 leaves explicit fixed-width Unicode/bytes dtype objects unchanged. Patch 2 replaces these with the unsized scalar types. Explicit `np.dtype('U8')` and `np.dtype('S8')` inputs should expose this difference.

`result_type` directly invokes this preprocessing during promotion. Its documented inputs permit arrays, scalars and dtype objects.

`maybe_coerce_to_str` calls `result_type` on the original coordinate inputs when converting a pandas index back into a string array. Ordinary string-array coordinates may be unchanged by both patches, since neither modifies array inputs. String-scalar original coordinates will be investigated to establish whether they are accepted and whether the resulting dtype changes. If only arrays are valid and unaffected, this target will be reported as having no demonstrated difference.

`where` uses `as_shared_dtype`, which calls `result_type` on its two value operands before casting them and selecting elements. A short string array paired with a longer text or bytes scalar should show whether preserving the scalar width avoids truncation. Scalar-only string operands are another input class to investigate.

All expected values in the final tests will be checked against actual runs of the patched versions. No project code will be inspected or replaced.

## Observed results and retained coverage

`difftest` observed the following:

| Input | Patch 1 | Patch 2 |
| --- | --- | --- |
| `result_type('longer')` | `U6` | `U0` |
| `result_type(np.dtype('U8'))` | `U8` | `U0` |
| `result_type(array(['a']), 'longer')` | `U6` | `U1` |
| `result_type(array([b'a']), b'longer')` | `S6` | `S1` |
| `where([True, False], array(['a', 'b']), 'longer')` | `['a', 'longer']`, U6 | `['a', 'l']`, U1 |
| analogous bytes `where` | `[b'a', b'longer']`, S6 | `[b'a', b'l']`, S1 |

Scalar-only `where([True, False], 'a', 'longer')` produced identical U6 arrays. It is therefore not retained as a distinguishing test.

For `maybe_coerce_to_str`, an index containing `['a', 'longer']` and original coordinates consisting of two string arrays, two Python strings, or a short string array plus a longer Python string all produced identical U6 arrays with full values under both patches. Array inputs themselves are unchanged by either preprocessing patch. No distinguishing test was found for this target; no dtype objects are substituted for original coordinates, since they do not represent coordinate values.

The final tests cover the independent scalar-width and explicit-dtype-width differences in `result_type`, plus the resulting value truncation in `where` for Unicode and byte strings. All assertions use values observed in the patched runs.
