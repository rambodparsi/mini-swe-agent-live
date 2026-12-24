# Patch comparison and planned observations

Patch 1 adds a validated `synchronization` argument and public property to the
common Variable constructor. TensorFlow initialization maps it onto the native
variable synchronization mode. `None` normalizes to `none`; default is `auto`.
Patch 2 lacks that argument/property and retains TensorFlow's native default.
Explicit `synchronization="on_read"` during public Variable construction exposes
both constructor and TensorFlow initialization differences. Invalid values expose
validation but would mostly repeat the constructor difference.

Patch 1 makes Metric.add_variable request on-read synchronization. Patch 2 keeps
the default on-write synchronization but changes assign_add/sub to native
increment/decrement rather than assigning old value plus/minus the update.
For SUM-aggregated mirrored variables with nonzero prior state, repeated replica
updates can therefore aggregate the previous state under Patch 1, but only the
increment/decrement under Patch 2. Use two CPU replicas, nonzero initial state,
and scalar updates (including scalar-to-vector broadcasting).

Target relationships and inputs:

1. Variable.__init__: explicit synchronization on a nontrainable variable;
   inspect the public native value's synchronization.
2. TensorFlow Variable._initialize: reached by the preceding public constructor,
   which must propagate the requested mode rather than merely store metadata.
3. Variable.assign_add: mirrored SUM variable with nonzero initial state and
   scalar positive updates. Compare resulting native values.
4. Variable.assign_sub: same mechanism with subtraction, using vector state and
   broadcast scalar decrement to exercise the new native-update path.
5. Metric.add_variable: create a scalar zero state through Metric.add_variable;
   native synchronization should distinguish the patches without new keywords.
6. Layer.add_weight: does not expose synchronization; default native behavior
   is unchanged. Its returned Variable gains public synchronization metadata
   under Patch 1. Probe that public default on a nontrainable layer weight.
7. StatelessScope.__exit__: create a deferred variable with a callable initializer
   and explicit synchronization. On exit public native synchronization reveals
   whether deferred TensorFlow initialization retains the requested mode.
8. Mean.update_state: replica-local reads after updates can distinguish on-read
   local accumulators (Patch 1) from eagerly SUM-aggregated accumulators (Patch 2),
   even though final cross-replica means may agree. Use distinct replica values.
9. Precision.__init__: creates true/false positive state via Metric.add_variable.
   Probe the synchronization of its publicly exposed state variables.
10. SeedGenerator.__init__: default native state behavior remains unchanged,
    but its public state Variable gains synchronization metadata in Patch 1.

All tests will use public constructors, update methods, state properties and
TensorFlow distribution APIs; no project code replacement or private access.
The initial diagnostic run will record outputs before choosing assertions.

## Verified results

The final `difftest /work/test_diff.py` run distinguishes all nine tests and
reports no validity warnings. The constructor test also covers native
`Variable._initialize` through eager construction, so nine tests cover ten
targets. Seven tests pass only with Patch 1; the assign_add and assign_sub tests
pass only with Patch 2.

Observed values:
- Explicit eager and deferred on-read variables have native ON_READ under
  Patch 1; Patch 2 rejects the synchronization keyword with TypeError.
- Metric.add_variable and Precision true-positive state have native ON_READ
  under Patch 1 and AUTO under Patch 2.
- Layer weights and SeedGenerator state expose public synchronization `auto`
  under Patch 1; Patch 2 lacks that property (AttributeError). Their underlying
  native default synchronization is AUTO under both patches.
- With two mirrored replicas, SUM state initially [10, 20] becomes [22, 42]
  after scalar assign_add(1) under Patch 1 and [12, 22] under Patch 2.
- The corresponding assign_sub(1) produces [18, 38] under Patch 1 and [8, 18]
  under Patch 2.
- Mean updates with replica inputs 1 and 2 leave replica-local totals [1, 2]
  under Patch 1 and [3, 3] under Patch 2. Local counts were [1, 1] and [2, 2],
  respectively; the final test asserts only totals to keep it focused.

All expected values in the final tests were observed during the diagnostic
runs and confirmed in the final differential run. StatelessScope construction
uses a callable initializer, so Patch 1 reaches deferred initialization on exit;
Patch 2 rejects the new argument before entering that initialization path.
