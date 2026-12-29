# Patch differences and target inputs

Patch 1 recognizes only Python `bool` as a request to enable or disable automatic offsets. Patch 2 additionally recognizes NumPy `bool_`. For a NumPy boolean, Patch 1 takes the numeric-offset branch, disabling automatic offsets and storing the supplied value as the fixed offset. Patch 2 takes the boolean branch, resets the offset to zero, and preserves the boolean setting. Python booleans and ordinary numeric offsets do not distinguish these patches.

## Targets and planned observations

- `ScalarFormatter.set_useOffset`: pass `np.bool_(True)` to an existing formatter. Its public `get_useOffset()` result distinguishes disabled automatic offsets (Patch 1) from enabled automatic offsets (Patch 2).
- `_AxesBase.ticklabel_format`: pass `useOffset=np.bool_(True)` with an x axis covering a narrow interval near 100000. This method forwards the argument to the major formatter. After formatting ticks, Patch 1 should keep a fixed offset of one, whereas Patch 2 should compute a large automatic offset. Observe the public formatter offset and formatted labels.
- `ScalarFormatter.__init__`: explicitly supply `useOffset=np.bool_(False)`. The constructor forwards it to the setter. Both disable automatic offsets, but Patch 1 retains the NumPy boolean as the fixed offset, while Patch 2 resets the public `offset` attribute to the integer zero. Observe the public attribute, without inspecting private state.

All tests will use public methods or the public `offset` attribute (also used in the supplied existing tests). Exact assertions will be selected after runtime observations with difftest.
