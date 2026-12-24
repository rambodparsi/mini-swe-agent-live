# Behavioral analysis before tests

Patch 1 overrides TensorFlow Variable.assign_add/assign_sub outside stateless
scope: it casts and broadcasts the increment and calls the native TensorFlow
variable update. Patch 2 retains the common implementation (read, arithmetic,
then assign). In stateless scope both retain common behavior. Native update
return objects may retain a live connection to storage whereas common update
results may be snapshots; a subsequent assign can expose this through tensor
conversion. With SUM-aggregated mirrored variables, repeated replica updates
also distinguish increment-only aggregation from aggregation of the old value.
These are separate candidate input classes for assign_add and assign_sub.

Patch 2 adds a synchronization argument/property to the common constructor,
normalizes None to 'none', validates the supplied value, and maps the normalized
value to TensorFlow's public VariableSynchronization enum during initialization.
Patch 1 has no such constructor argument or property. Constructor calls with
explicit synchronization values expose this difference, and invalid values can
distinguish the validation error from an unsupported keyword error. Creating a
variable with on_read/on_write/none/auto also exercises _initialize and
_map_synchronization without calling private methods. Inspect the resulting
public value.synchronization enum, not private fields.

Layer.add_weight does not forward a synchronization option in either patch.
Its returned weight nevertheless exposes the new default 'auto' property in
Patch 2. The underlying default TensorFlow synchronization is otherwise the
same, so ordinary layer numerics need not differ.

StatelessScope.__exit__ initializes deferred callable-initialized variables.
Creating a variable with explicit synchronization inside the scope and reading
its native synchronization after exit tests that initialization route.

Metric.add_variable explicitly requests on_read in Patch 2, whereas Patch 1
uses TensorFlow's default synchronization. Public metric variables therefore
have different native synchronization enums even without distribution.
Precision.__init__ creates its two counters through add_variable, so its public
variables expose the same distinction for threshold-shaped state.

Mean.update_state invokes assign_add on total and count. In ordinary execution
its numerical results should match. Distribution may distinguish replica-local
updates from cross-replica updates: ON_READ/SUM variables divide cross-replica
assignments among replicas, whereas ON_WRITE variables synchronize writes.
Probe cross-replica state values after update_state under a two-device mirrored
strategy to determine an observed numerical assertion. If none can be found,
report no demonstrated behavioral difference for this target rather than
pretending that creation metadata tests update_state itself.

All candidate observations will be checked with difftest before being retained.
No project source inspection or project monkeypatching is needed.

## Observed results

The initial eight tests all distinguished the patches. In particular, native
increment/decrement return values observed after assigning [9, 10] read [9, 10]
under Patch 1; the common implementation under Patch 2 did not. Explicit
on_read initialization and its public property passed under Patch 2, and an
invalid synchronization argument raised the asserted ValueError only there.
Layer-created weights exposed 'auto' only under Patch 2. Metric and Precision
state exposed native ON_READ under Patch 2 versus AUTO under Patch 1.

The deferred-initialization test was refined to create metric state in the
stateless scope, rather than pass a constructor keyword unsupported by Patch 1.
Both patches now reach scope exit; after exit Patch 2 exposes ON_READ and the
initialized [1, 1], while Patch 1 exposes AUTO.

The expanded eleven-test difftest run confirmed two further numerical classes:
* Under two-replica SUM aggregation, two increments from 10 produce 14 under
  Patch 1; two decrements produce 6. Patch 2 fails both assertions.
* After Mean.update_state receives replica values 1 and 3, replica-local result
  reads are [1, 3] under Patch 2. Patch 1 fails that assertion. This checks
  update behavior, not just metric-construction metadata.

The distribution tests create a fresh MirroredStrategy each time, using
TensorFlow's supported CPU device placement. They require no GPU, project
monkeypatches, private members, or cross-test state. Every retained assertion
has passed under its intended patch in difftest.
