# Patch comparison and proposed observations

Patch 1 adds a validated public `synchronization` constructor argument and
property to the common Variable. TensorFlow initialization maps it to the native
TensorFlow enum. Metric.add_variable explicitly chooses on-read synchronization.
Patch 2 leaves these APIs unchanged, but replaces TensorFlow stateful assign_add
and assign_sub with native increment/decrement operations (after cast and
broadcast). Stateless updates continue to use the common implementation.

## Targets and revealing inputs

1. Variable.__init__: explicit synchronization values (including None and an
invalid value) distinguish the new accepted/validated argument from an unknown
keyword. Observe only public constructor results/properties or exceptions.
2. TensorFlow Variable._initialize: construct a nontrainable variable with
on-read synchronization and observe value.synchronization, without calling the
private method. Existing tf.Variable initializers may bypass new initialization.
3. Variable.assign_add: a SUM-aggregated variable under a two-replica mirrored
strategy, updated more than once, distinguishes whole-value aggregation from
increment-only aggregation. Non-distributed return values or autocast contexts
may also differ and will be probed.
4. Variable.assign_sub: the corresponding decrement of a nonzero SUM-aggregated
variable distinguishes whole-value aggregation from decrement-only aggregation.
5. Metric.add_variable: a default metric variable has native ON_READ under
Patch 1 and default ON_WRITE under Patch 2 in a mirrored strategy.
6. Layer.add_weight: defaults still use native AUTO/ON_WRITE, so numerical
initialization should agree. Patch 1 additionally exposes the public common
Variable synchronization property on the returned weight; inspect that property
through add_weight's public return value.
7. StatelessScope.__exit__: a callable-initialized on-read Variable is deferred;
after exiting, observe its native synchronization to check that deferred
initialization preserves the new setting.
8. Mean.update_state: repeated per-replica updates should give the same final
mean in both patches because the patches are alternative fixes for distributed
accumulation. However, cross-replica update behavior differs for ON_READ SUM
state versus ON_WRITE SUM state; probe unequal replica values followed by a
cross-replica update and inspect public total/count/result.
9. Precision.__init__: constructor-created TP/FP accumulators inherit the new
on-read metric synchronization; inspect native synchronization on public state.
10. SeedGenerator.__init__: the seed state inherits the default public
auto-synchronization metadata added by Patch 1; generated seeds otherwise should
be unchanged.

Tests will use public constructors, methods, and properties only. No source
inspection, private attribute access, or project-code replacements are needed.
Concrete assertions will be retained only after observing results with difftest.

## Verified observations and final test choices

`difftest /work/test_diff.py` verified all ten final tests distinguish the patches,
with no validity warnings. Each target has one test.

- An invalid synchronization value raises ValueError in Patch 1; Patch 2 raises
  TypeError because it does not accept that argument.
- Explicit on_read initialization produces native ON_READ in Patch 1.
- Replicated SUM assign_add(1) from 10 yields 22 in Patch 1 and 12 in Patch 2.
- Replicated SUM assign_sub(1) from 10 yields 18 in Patch 1 and 8 in Patch 2.
- Direct Metric.add_variable under MirroredStrategy produces native ON_READ in
  Patch 1 and ON_WRITE in Patch 2.
- Layer.add_weight returns a weight whose public synchronization is 'auto' in
  Patch 1; this public property is absent in Patch 2.
- Deferred metric state initialized by StatelessScope exit has native ON_READ
  in Patch 1 and AUTO in Patch 2. This final scope test uses the same inputs in
  both patches and reaches scope exit in both.
- Mean.update_state([1, 3]) under two replicas leaves replica-local totals [4, 4]
  in Patch 1 and [8, 8] in Patch 2. The global mean agrees. The initially
  proposed cross-replica follow-up update did not differentiate the patches and
  is not included in the final tests.
- Precision construction creates native ON_READ true-positive state in Patch 1
  and ON_WRITE state in Patch 2 under MirroredStrategy.
- SeedGenerator(42) exposes state.synchronization == 'auto' in Patch 1; the
  property is absent in Patch 2. No random outputs are used.

The layer and seed tests concern the new public metadata API, not a numerical
change to their default initialization. The TensorFlow initialization tests
observe native synchronization through public value properties; they do not
call private initialization methods. Distributed tests each create fresh state.
