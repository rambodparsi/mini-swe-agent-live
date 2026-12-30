# Patch comparison and test plan

The patches are semantically different. Patch 1 changes TensorFlow additive
updates, while Patch 2 adds a synchronization setting and uses ON_READ metric
variables. Neither is taken as the reference implementation.

## Relevant differences and revealing inputs

* `Variable.__init__`: Patch 2 accepts `synchronization`, validates it, and
  exposes the corresponding public property. Patch 1 has no such argument or
  property. Default variables, layer weights, and seed-generator state expose
  the new default `auto` property only in Patch 2. One shared test can cover
  these three constructors without duplicating the same metadata difference.
* TensorFlow `Variable._initialize`: construction with explicit `on_read`
  synchronization and `trainable=False` should create a native TensorFlow
  ON_READ variable only in Patch 2. Exercise this through the public constructor,
  not by directly invoking the private initializer.
* TensorFlow `Variable.assign_add` and `assign_sub`: under a two-replica mirrored
  strategy and SUM aggregation, Patch 1 aggregates only the increment/decrement.
  Patch 2 inherits read/arithmetic/assign behavior, aggregating the previous
  value as well. Starting at 10 on both replicas and updating by 1 on both
  reveals this for each operation independently.
* `Metric.add_variable`: Patch 2 requests ON_READ even when the caller does not
  specify synchronization. A public metric variable's native synchronization
  enum reveals this change (ON_READ versus the default ON_WRITE).
* `Layer.add_weight`: forwards construction to the common Variable constructor;
  its default weight gains the public `synchronization='auto'` metadata in
  Patch 2. It does not itself add a synchronization parameter.
* `StatelessScope.__exit__`: deferred construction ultimately calls the
  TensorFlow initializer. A callable initializer and explicit synchronization
  setting reveal whether this setting survives deferred initialization.
* `Mean.update_state`: calls assign_add on total and count. With unequal
  replica-local observations, Patch 1 keeps aggregated mirrored state while
  Patch 2 keeps replica-local ON_READ state. Inspecting the metric's result
  within each replica distinguishes these semantics, even if its cross-replica
  result agrees.
* `Precision.__init__`: its two counters are created via Metric.add_variable.
  Its synchronization change can be observed through the counters. This can
  share a metric-factory synchronization test rather than repeat the same
  difference in a second test.
* `SeedGenerator.__init__`: creates ordinary backend state; it inherits the
  public synchronization metadata change, but does not request ON_READ.

All observations will use constructors, public properties and methods, and
TensorFlow distribution APIs. Tests will not inspect source or private state.
The expected outcomes above are hypotheses until checked with difftest; final
assertions will be retained only after observing their outcomes.

## Verified outcomes and final coverage

Two difftest runs confirmed the semantic differences. The final suite has six
shared/nonredundant tests; all six distinguish Patch 1 from Patch 2 without
validity warnings.

| Observation | Patch 1 | Patch 2 |
| --- | --- | --- |
| Default variable/layer-weight/seed-state synchronization property | AttributeError | `auto` for all three |
| Explicit ON_READ constructor | TypeError (unsupported keyword) | native ON_READ, values `[1, 2]` |
| Deferred metric variables after scope exit | native AUTO | native ON_READ |
| Mirrored SUM variable at 10, assign_add(1) on each replica | 12 | 22 |
| Mirrored SUM variable at 10, assign_sub(1) on each replica | 8 | 18 |
| Mean of replica-local observations 1 and 2, read inside replicas | `[1.5, 1.5]` | `[1, 2]` |

The final deferred-initialization test uses ordinary metric factories inside
StatelessScope, rather than an explicit synchronization constructor argument.
Thus both patches reach normal scope-exit initialization, and the difference is
observed on the resulting public native-variable synchronization properties.
The same test covers Metric.add_variable and Precision construction, avoiding a
second test of the identical metric synchronization policy. Outside a strategy,
the observed Patch 1 native synchronization is AUTO, not ON_WRITE.

The default-metadata test similarly shares one assertion across the common
Variable constructor, Layer.add_weight, and SeedGenerator construction. The
explicit constructor test separately covers selecting a non-default mode and
its immediate TensorFlow initialization. The two update tests independently
cover addition and subtraction; the Mean test covers the distinct ON_READ
replica-local metric behavior. All final expected values have been observed
under the corresponding patch with difftest.
