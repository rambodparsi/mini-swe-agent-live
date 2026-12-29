# Behavioral analysis

Patch 1 strips fixed-width string lengths only from explicit NumPy dtype
objects (as well as handling Python string/bytes values as before). Patch 2
also obtains a dtype from an input's public `dtype` attribute, so string
arrays and NumPy string scalars lose their declared width before result-type
calculation. Explicit dtype inputs alone therefore do not distinguish the
patches. Numeric inputs and mixed string/numeric inputs are not useful here:
their promotion behavior is unchanged.

## result_type

For a Unicode array with short values and a deliberately oversized dtype
(e.g. `np.array(['cat'], dtype='U20')`), Patch 1 passes the array through and
retains its width; Patch 2 substitutes the unsized Unicode scalar type.
Calling `result_type` on that array should expose the difference directly as
a returned dtype. Byte arrays and NumPy string scalars are additional inputs
in the same affected category, but are unnecessary to distinguish the patches.

## maybe_coerce_to_str

This function passes original coordinate arrays to `result_type`, then uses
the resulting dtype when converting the index. An index formed from short
Unicode coordinates stored in oversized fixed-width arrays should therefore
produce a width-preserving array with Patch 1 and a content-sized array with
Patch 2. Check both the resulting dtype and values to ensure the observable
change is allocation width rather than coordinate contents.

## concatenate

This function reaches `result_type` through shared-dtype conversion. With
Unicode arrays whose declared widths exceed their contents, Patch 1 should
retain the maximum declared width. Patch 2 requests an unsized Unicode dtype
when converting the inputs, allowing the casts to infer widths from the
contents, and concatenation should retain only the largest actual width.
Use two nonempty arrays to expose this in both output dtype and preserved
concatenation values.

These predictions will be checked using difftest before final assertions are
written. The tests will select observed behavior, without treating either
patch as the reference implementation.

# Experimental findings and final test selection

The initial downstream predictions did not hold. `difftest` observed:

- `result_type(np.array(['cat'], dtype='U20'))` returns `dtype('U20')`
  under Patch 1 and `dtype('U0')` under Patch 2. The final test asserts the
  observed Patch 2 result and therefore fails with Patch 1.
- `maybe_coerce_to_str` on an index containing `cat`, `otter`, using original
  arrays with U20 and U30 dtypes, returns U5 under both patches. Additional
  probes with empty arrays, empty strings, and byte-string originals likewise
  showed no difference. This conversion does not expose the intermediate
  result-type width difference in these inputs: its output width is already
  inferred from the index contents. No distinguishing test was found for it.
- `concatenate` on those U20/U30 arrays returns U30 with unchanged contents
  under both patches. Lazy Dask inputs also return and compute to U30 under
  both patches. Empty arrays, empty strings, and byte-array probes did not
  reveal a distinction either. The common-dtype/concatenation path preserves
  the declared width for the tested inputs despite the intermediate
  result-type change. No distinguishing test was found for this target.

Only the direct `result_type` test is retained. No tests that merely pass
under both patches, or diagnostic failures, are included in the final file.
