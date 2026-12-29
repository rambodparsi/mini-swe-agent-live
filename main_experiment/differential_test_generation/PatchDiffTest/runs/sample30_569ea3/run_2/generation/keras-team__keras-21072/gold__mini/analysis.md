# Behavioral comparison and test plan

Patch 1 adds a validated public `synchronization` constructor option and property, maps it to TensorFlow variable synchronization, and creates metric state with on-read synchronization. Patch 2 leaves construction unchanged but replaces TensorFlow additive/subtractive updates outside stateless scopes with native delta updates. Inside stateless scopes Patch 2 retains the common implementation.

Planned distinguishing inputs, using public APIs only:

1. **Common Variable.__init__**: explicitly request `synchronization="on_read"` on a non-trainable variable. Patch 1 accepts it; Patch 2 has no such keyword. Invalid synchronization is a separate validation case if needed.
2. **TensorFlow Variable._initialize**: construct a variable with explicit on-read synchronization and inspect the public underlying TensorFlow variable's synchronization. Construction reaches initialization without calling the private method.
3. **Variable.assign_add**: a two-replica SUM-aggregated variable with nonzero initial value and identical increments. Patch 1 aggregates the entire updated value; Patch 2 aggregates only the increment.
4. **Variable.assign_sub**: a two-replica SUM-aggregated variable with nonzero initial value and identical decrements similarly distinguishes whole-value assignment from native subtraction.
5. **Metric.add_variable**: create metric state and inspect its TensorFlow synchronization. Patch 1 chooses ON_READ; Patch 2 uses the default AUTO outside distribution (ON_WRITE for mirrored state).
6. **Layer.add_weight**: the returned variable exposes the new public synchronization property only in Patch 1; the default is auto. The layer does not itself forward a new synchronization option, so default numerical initialization should otherwise be unchanged.
7. **StatelessScope.__exit__**: defer construction of a metric variable with a callable initializer until scope exit. The initialized TensorFlow state is ON_READ under Patch 1 and AUTO under Patch 2 outside a distribution strategy.
8. **Mean.update_state**: two replicas process different local data. Patch 1 keeps replica-local totals until a cross-replica read; Patch 2 immediately aggregates increments into mirrored totals. Inspect local totals after the update rather than relying on the final mean, which may agree.
9. **Precision.__init__**: construction calls add_variable for both counters. Their public underlying TensorFlow synchronization distinguishes ON_READ from default AUTO outside a distribution strategy.
10. **SeedGenerator.__init__**: its state is a backend variable with default synchronization; the returned state exposes the public `synchronization` property only with Patch 1. Initial seed values themselves should be unchanged.

All expectations will be checked with difftest and revised based on observed results. No private methods or attributes will be used in tests. No project source files will be inspected or modified.

## Observed validation

The initial difftest run distinguished both patches for every target. Explicit on-read construction succeeds only under Patch 1. Standalone metric variables, deferred metric variables, and Precision counters report ON_READ under Patch 1 but AUTO under Patch 2. The layer and seed state synchronization property is `auto` under Patch 1 and absent under Patch 2. The distributed additive/subtractive tests pass with native-delta expected results 5 and 1 only under Patch 2; replica-local Mean totals [1, 2] pass only under Patch 1.

The two initially overlapping explicit-construction tests were consolidated into one test covering both common construction and TensorFlow initialization. The final suite has nine tests covering ten targets. Assertions on all retained expected values were observed passing in the initial run.
