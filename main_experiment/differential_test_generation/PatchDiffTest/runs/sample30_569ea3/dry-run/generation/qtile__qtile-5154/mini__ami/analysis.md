# Patch comparison

The supplied changes give `shuffle_down` and `shuffle_up` identical executable
bodies in both patches. Each checks whether the client list is nonempty, calls
the corresponding client-list shuffle method, and requests `group.layout_all()`.
Patch 1 adds docstrings, but there is no difference in window ordering, focus,
relayout, return values, or empty-list handling caused by these bodies. The
rotation methods introduced by Patch 1 are not called by either shuffle method.
No behavioral differentiating test is planned for either shuffle target.

Patch 1 additionally defines and exposes `rotate_down` and `rotate_up`. Patch 2
does not add either method. A runtime check of the base public interface found
neither rotation method nor either command in `Spiral().commands()`.
For nonempty layouts, Patch 1 delegates to the corresponding client-list
rotation and requests relayout. For an empty layout, its guard means each new
method returns None without accessing a group. Thus an empty, freshly
constructed Spiral is a sufficient supported input to distinguish each
rotation target: invoking the exposed command succeeds under Patch 1, whereas
Patch 2 has no such command. These are separate command-surface differences.

## Planned runtime observations

- `Spiral().command("rotate_down")`: invoke the returned command on the empty
  layout and observe its result under both patches.
- `Spiral().command("rotate_up")`: likewise for the opposite rotation command.

Use the public command resolver rather than reading implementation details or
private state. First probe the outcomes with difftest, then retain assertions
only for observed Patch 1 results.

## Observed outcomes and final tests

The initial resolver probe showed that `command(name)` returns an unbound
callable in this version, so the final probes and tests invoke the exposed
public methods directly instead. Under difftest, `Spiral().rotate_down()` and
`Spiral().rotate_up()` each returned None in Patch 1. Each raised AttributeError
in Patch 2 (and the base version). The final two tests assert exactly those
observed Patch 1 return values. They require no group fixture, client doubles,
project monkeypatching, source inspection, or private-state access.
