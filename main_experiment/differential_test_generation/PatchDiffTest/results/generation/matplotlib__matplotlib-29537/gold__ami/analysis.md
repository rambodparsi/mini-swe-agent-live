# Patch comparison

The supplied patches are semantically identical. Both replace
`if val in [True, False]:` with `if isinstance(val, bool):` in
`ScalarFormatter.set_useOffset`. The different index abbreviations and hunk
context labels are diff metadata, not executable changes.

## Target relationships and inputs

1. `lib/matplotlib/ticker.py - ScalarFormatter::set_useOffset`
   Both patches use the same boolean type check and leave the same branch
   bodies unchanged. Boolean inputs select the boolean branch in both;
   numeric explicit offsets select the explicit-offset branch in both.
   In particular, numeric zero and one may distinguish the original
   equality-based implementation from the patched implementation, but cannot
   distinguish Patch 1 from Patch 2. There is no revealing input between patches.

2. `lib/matplotlib/axes/_base.py - _AxesBase::ticklabel_format`
   This public method forwards a supplied, non-None `useOffset` value to the
   selected major formatters' `set_useOffset`. The forwarding method is
   unchanged, and the forwarded operation is identical in both patches.
   Boolean mode choices and numeric explicit offsets therefore cannot expose
   a patch-to-patch difference, regardless of the selected axis.

3. `lib/matplotlib/ticker.py - ScalarFormatter::__init__`
   The constructor passes `useOffset` to `set_useOffset`, using the configured
   default when the argument is None. The constructor and default handling
   are unchanged. Explicit booleans, explicit numeric offsets, and omitted
   arguments reach identical implementations under the two patches.
   No constructor input reveals a patch-to-patch difference.

## Test decision

There are no semantic differences to test. No differentiating test is added:
asserting shared behavior would not satisfy the requirement that each test
pass with one patch and fail with the other. The test file is intentionally
empty of tests. Running difftest on it only confirms that no tests are collected;
it is not evidence of any distinct runtime behavior.
