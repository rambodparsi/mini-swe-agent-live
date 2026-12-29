# Behavioral analysis

Patch 1 treats Python bool and NumPy bool_ values as automatic-offset switches.
Patch 2 treats only Python bool values as switches, routing NumPy bool_ values
through the explicit numeric-offset branch. Other inputs take the same branch
under both patches. NumPy boolean scalars are the relevant boolean inputs.

For numpy.bool_(True), Patch 1 enables automatic offsets and resets the stored
public offset to zero. Patch 2 disables automatic offset calculation and stores
the supplied value as an explicit offset (numerically one). For numpy.bool_(False),
the enabled/disabled result and numerical offset are the same; this is not a
separate numerical behavior worth testing.

Target relationships and proposed observations:

* ScalarFormatter.set_useOffset: call the setter with numpy.bool_(True) after a
  fixed numeric offset. Observe get_useOffset(), which distinguishes re-enabling
  automatic offsets from keeping automatic offsets disabled.
* _AxesBase.ticklabel_format: useOffset is passed to the selected axis formatter's
  set_useOffset. Pass numpy.bool_(True), use fixed ticks around 100000, and draw.
  Observe public formatted tick labels: automatic offset subtraction should differ
  from subtracting an explicit offset of one. Select the x axis explicitly.
* ScalarFormatter.__init__: useOffset is passed to set_useOffset during creation.
  Construct with numpy.bool_(True) and observe the public offset attribute before
  tick locations are supplied, distinguishing zero initialization from one.

These are predictions from the supplied patch descriptions. A probe run with
`difftest` will establish concrete public outputs before final assertions are
written. No private attributes or source inspection are needed.

## Observed results

The diagnostic difftest run confirmed:

| Public observation | Patch 1 | Patch 2 |
| --- | --- | --- |
| get_useOffset() after setter with NumPy true | numpy true | Python False |
| x tick labels after ticklabel_format and drawing | 0, 2, 4, 6, 8 | 99999, 100001, 100003, 100005, 100007 |
| offset immediately after construction with NumPy true | 0 | numpy true |

The final tests assert these observed Patch 1 results. The setter test covers a
mode transition from an existing fixed offset; the axes test covers rendered
labels through the forwarding API; the constructor test covers initialization
before locations or drawing. Each target has one test.
