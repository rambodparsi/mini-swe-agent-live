# Patch comparison

## Public-interface observations

Runtime inspection of the unpatched `Spiral` public command interface shows that
`shuffle_down` and `shuffle_up` exist, but `rotate_down` and `rotate_up` do not.
Neither rotation name resolves to an inherited method. `command(name)` is the
public command lookup interface and returns a callable or None.

## Target-by-target analysis

- `Spiral.shuffle_down`: Both patches use the same nonempty-client guard,
  `self.clients.shuffle_down()`, and `self.group.layout_all()`. Patch 1 adds only
  a docstring relative to Patch 2. Neither the client operation nor the layout
  refresh differs. Empty, singleton, interior-focus, and boundary-focus inputs
  therefore provide no behavioral distinction for this target.
- `Spiral.shuffle_up`: Both patches use the same nonempty-client guard,
  `self.clients.shuffle_up()`, and `self.group.layout_all()`. Again, Patch 1's
  extra docstring is not a behavioral difference. There is no differentiating
  input for this target.
- `Spiral.rotate_down`: Only Patch 1 adds and exposes this command. It delegates
  to the client's rotation operation and refreshes the group when there are
  clients. An empty, newly constructed Spiral is sufficient to reveal the
  difference: its public command lookup should return a callable under Patch 1
  but None under Patch 2. Calling the Patch 1 command on that empty layout
  exercises its empty-client branch without requiring a running window manager.
- `Spiral.rotate_up`: Likewise, only Patch 1 adds and exposes this command.
  The same empty-layout input reveals command availability, and invocation
  exercises the method without requiring a group.

## Test plan

Use one test per rotation direction. Retrieve the command through `command`
then invoke the returned unbound callable with the empty layout as its receiver. Check the observed return
value. The tests should pass under Patch 1 and fail under Patch 2 because its
command lookup returns None. Do not add redundant tests for the identical
shuffle implementations or inspect source code from the tests.

## Initial execution finding

The first difftest run confirmed that command lookup returns an unbound callable
under Patch 1; invoking it requires passing the layout receiver explicitly.
Patch 2 returns None for both names. Tests were adjusted to the observed calling
convention.

## Verified outcomes

With the correct receiver argument, both rotation commands return None under
Patch 1 on an empty layout. Both command lookups return None under Patch 2.
The final tests explicitly check command availability before invocation so the
missing command is reported as an assertion failure rather than a TypeError.
There are no project replacements, private accesses, or source inspections in
the tests.
