# Patch comparison

## shuffle_down and shuffle_up
Both patches replace the original whole-list rotation with the same call to the
client list's corresponding shuffle method, guarded by the same nonempty check
and followed by the same group.layout_all call. Patch 1 adds docstrings but no
additional executable behavior. Thus empty, singleton, boundary-focused, and
interior-focused inputs have identical shuffle behavior in the two patches.
There is no semantic distinguishing test for either shuffle function.

## rotate_down and rotate_up
Patch 1 adds two exposed Spiral commands. Patch 2 does not add them, and Spiral's
layout base classes do not provide these commands. Thus public command lookup
and invocation distinguish the patches. With three clients inserted at the
bottom in order one, two, three, rotate_down in Patch 1 moves three to the front;
rotate_up moves one to the end. Both preserve the focused client and request a
relayout. Patch 2 cannot dispatch either command. Even empty or singleton layouts
would distinguish availability, but populated layouts additionally demonstrate
the intended direction of each independently added operation.

Tests will use the existing SpiralConfig and manager fixture, create three real
test windows, invoke the public layout command, and inspect public layout info.
Probe runs will establish the exact observable values before assertions are
written. One test per rotation direction covers these two independent commands;
no tests will be added for the equivalent shuffle implementations.

## Observations
The difftest probe confirmed Patch 1 reports client order [three, one, two]
after rotate_down and [two, three, one] after rotate_up. Patch 2 raises
SelectError for both command dispatches. The final assertions check only these
observed client orders, independently for each command.
