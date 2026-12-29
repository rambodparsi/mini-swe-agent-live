# Patch comparison

Both patches retrieve the first matching `(name, matchers)` pair from
`session.plugins.iter_matchers()`, reject `None`, and dispatch to the same
text/JSON formatters. The changed local variable name is immaterial. The
priority constants imported from `streamlink.plugin` in Patch 2 are the same
public constants as those imported from `streamlink.plugin.plugin` in Patch 1.

The behavioral difference is the formatters' iterable expression:

- Patch 1 iterates `matchers or []`, skipping any false-valued collection.
- Patch 2 iterates `matchers`, regardless of its truth value.

For ordinary Matchers instances, both produce the same result: empty instances
are empty iterables and nonempty instances are true-valued. Passing None would
also distinguish the formatters, but it is outside the annotated Matchers input
type and is not used here.

A Matchers subclass with false truth value and one ordinary Matcher is still a
Matchers input, and its iteration remains the inherited list iteration. This
reveals the difference without replacing any project implementation. The tests
will define this input type locally and pass its instances to the public
formatters. The expected distinctions are empty text versus one formatted
matcher, and an empty JSON list versus one matcher record, respectively.

## Targets

- `show_matchers_text`: a false-valued, nonempty Matchers subclass should be
  skipped by Patch 1 and formatted by Patch 2.
- `show_matchers_json`: the same class of accepted input should be skipped by
  Patch 1 and serialized by Patch 2.
- `show_matchers`: no independently reachable distinction found through the
  real session plugin registry. A runtime experiment registering a Plugin with
  that subclass through `session.plugins.update` showed that `iter_matchers`
  yielded an ordinary Matchers instance, not the subclass. Normal registry
  collections have identical iteration under both patches. Both versions also
  reject missing/None matcher entries before calling either formatter. No
  registry implementation or project attribute will be replaced to force the
  otherwise-unreachable difference.

## Observation plan

Run the two formatter probes with difftest first, recording their actual return
values in probe exceptions, then replace the probes with assertions on observed
Patch 1 results. Each final test covers one formatter's false-valued collection
behavior, not additional formatting details.

## Observed results

The initial difftest probes returned `''` and `[]` under Patch 1, and
`'- pattern: example'` and a one-element matcher record list under Patch 2.
The final assertions use the observed Patch 1 return values. The base revision
raises AttributeError because its formatters still expect a Plugin class;
that is not the distinction being asserted.
