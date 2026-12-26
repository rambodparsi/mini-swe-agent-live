# Patch comparison and test plan

## shuffle_down
Both patches replace the same call to `clients.rotate_down()` with
`clients.shuffle_down()`. Both retain the nonempty-client guard and subsequent
`group.layout_all()` call. Patch 1 adds a docstring, which is not a difference
in window-management behavior. Empty, singleton, and multi-window inputs all
follow the same control flow in the two patches. No differentiating behavior
was found for this target.

## shuffle_up
Both patches call `clients.shuffle_up()` behind the same nonempty-client guard
and then call `group.layout_all()`. Patch 1 adds a docstring and places the old
rotation behavior in a separately named command. Neither change alters the
behavior of `shuffle_up` itself. No input distinguishes this target.

## rotate_down
Patch 1 adds an exposed `rotate_down` command. Patch 2 does not add it.
Runtime inspection of the base public class confirmed that there is no existing
`rotate_down` method to inherit. The public `command` lookup can distinguish
these versions without inspecting code or private state. An empty `Spiral()` is
a valid input: in Patch 1 the command returns without accessing a group because
there are no clients; in Patch 2 the lookup returns no callable command.
The test invokes the command through that public lookup and checks its return.

## rotate_up
Patch 1 likewise adds an exposed `rotate_up` command, absent in Patch 2 and in
the base runtime. Independently invoking this command on an empty layout checks
that this specific command is exposed and callable. This distinguishes a second
public entry point, rather than repeating the `rotate_down` check.

## Constraints
Tests use only the public `Spiral` constructor and `command` API. No source
inspection, private state, project replacement, group fake, or window fake is
needed. Expected results will be checked with difftest before submission.

## Observed validation
`difftest` confirmed that the public command lookup returns an unbound callable
for each rotation in Patch 1; invoking it with the layout receiver returns None.
Patch 2 returns None from both lookups. The final tests explicitly assert that
the command is callable before invoking it. Both tests passed with Patch 1 and
failed with Patch 2 in validation. No differing shuffle behavior was identified.
