# Patch comparison: CLI main / show_matchers

## Call relationship

The existing CLI tests call `streamlink_cli.main.main()` with
`--show-matchers NAME` (optionally `--json`). Main dispatches through `run`
to the modified `show_matchers`. Both patches then use the same text or JSON
formatter, with the same matcher values and the same missing-plugin error.

## Algorithmic differences

1. Patch 1 stops iteration at the first entry whose name equals NAME.
   Patch 2 consumes the entire iterator into a dictionary.
   Different results would require duplicate names with different values,
   or observable side effects/errors while consuming entries after NAME.
2. For duplicate names, Patch 1 selects the first and Patch 2 the last.
3. Patch 1 treats a selected `None` value as absent; Patch 2 treats a present
   key with value `None` as found and formats it as an empty collection.

These are conditional differences in the lookup algorithms, not yet evidence
of different behavior for supported CLI/plugin inputs.

## Public-input investigation before writing tests

Public `Streamlink.plugins.update`, `load_path`, `load_builtin`, and
`iter_matchers` are the relevant plugin interfaces. Existing repository tests
exercise registration, replacement, and lazy matcher data. Public runtime
probes found:

- An undecorated Plugin has an empty matcher collection and contributes no
  entry to `iter_matchers`; it does not yield a name paired with None.
- Built-in plugins in eager and lazy modes each yielded 139 unique names,
  with no None values.
- Registering a decorated custom plugin under the built-in name `twitch`
  yielded exactly one `twitch` entry, with the custom matcher, in both modes.
- Existing load_path override tests likewise describe replacement, not
  duplicate registration.

Thus ordinary registered plugins provide unique names and matcher collections.
No supported input has yet been found which exposes the conditional
algorithmic differences. Replacing iter_matchers, editing private caches,
or supplying synthetic project replacements would violate the test rules.

## CLI checks to perform

- Registered decorated plugin: main should print its matcher JSON.
- Repeated public registration under one name: main should print only the
  replacement plugin's matcher, checking the natural duplicate-name candidate.
- Undecorated registered plugin: main should report Plugin not found, checking
  the natural empty/None candidate.

These are diagnostic probes, not proposed distinguishing tests unless difftest
actually observes a patch-specific outcome. If both patches agree, do not
submit these common-behavior probes as purported distinguishing tests.

## Observed difftest results

All three diagnostic tests passed under both Patch 1 and Patch 2:

- `test_main_registered_matcher`: exit 0; JSON pattern `first-pattern`;
  empty stderr.
- `test_main_replaced_registration`: exit 0; JSON pattern
  `replacement-pattern`; empty stderr.
- `test_main_plugin_without_matchers`: exit 1; stdout
  `error: Plugin not found\n`; empty stderr.

The matcherless case failed only on the base version (which exited 0).
This confirms a shared behavior change relative to base, not a distinction
between the patches.

Conclusion: no distinguishing test found using the allowed public interfaces.
The conditional differences require iterator states or effects not obtained
through the supported registration inputs investigated. The diagnostic tests
were removed from the submission rather than misrepresented as differential
coverage.
