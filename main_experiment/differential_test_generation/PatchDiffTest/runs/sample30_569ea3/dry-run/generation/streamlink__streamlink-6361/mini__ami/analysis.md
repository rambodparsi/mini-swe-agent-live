# Comparison and reachability through main

## Patch differences

Both patches change `show_matchers` to obtain matcher collections using
`session.plugins.iter_matchers()`. They perform the same name lookup, reject
`None` with the same error, and dispatch to the same text or JSON formatter.
The generator variable names have no semantic effect. The priority constants
are the same constants imported via different module paths.

The only expression-level behavioral difference is that Patch 1 iterates
`matchers or []`, whereas Patch 2 iterates `matchers` directly. This could
matter for a false-valued nonempty iterable, or an object with exceptional or
stateful truth testing. None is rejected before reaching these expressions.
For ordinary empty and nonempty matcher collections the outputs are identical.

## Relationship to main and experiments

`main()` handles `--show-matchers NAME` by dispatching to `show_matchers`, which
gets its input from the public plugin registry, not directly from CLI input.

Before writing tests I identified a nonempty false-valued Matchers subclass
as a candidate distinguishing input. Experiments through a test-defined Plugin
and the public `session.plugins.update` API established:

1. Supplying that collection in a plugin class body results in an ordinary
   Matchers collection after class construction. A main test expecting the
   actual matcher passed with both patches.
2. Assigning it to the test-defined plugin's public matchers attribute after
   construction preserves the subclass, but public `iter_matchers()` omits
   that plugin entirely. Both patches exit with code 1 rather than entering
   their formatter loops. A standalone public-API probe confirmed an empty
   iter_matchers result.
3. Running the repository's existing CLI show-matchers tests with difftest
   passed all four cases under both patches: missing plugin in text and JSON,
   and ordinary populated matchers in text and JSON.

Thus the false-valued collection difference is not exposed through main by
these supported registry inputs. Empty matchers, populated matchers, and missing
names do not distinguish the patches. Artificial state-dependent truth testing
or replacing registry/formatter implementations would not establish a useful
supported-input distinction and was not pursued.

## Deliverable

No differentiating test was found for the requested public entry point.
The exploratory tests have been removed rather than submitting tests that
pass or fail identically under both patches. This conclusion is scoped to main
and the supported input paths investigated, not an assertion that the helper
expressions are equivalent for arbitrary Python objects.
