# Analysis of the matcher-display patches

## Public call path

`streamlink_cli.main.main()` builds and sets up the CLI parser, then calls
`run()`. With `--show-matchers NAME`, `run()` calls `show_matchers()` with the
session, console, and plugin name. CLI errors from that call become an exit
status and either a text error or a JSON error. Successful matcher display uses
the text or JSON formatter according to `--json`.

## Changes and reachable inputs

Both patches switch from looking up a loaded plugin class to looking up its
matcher collection through `session.plugins.iter_matchers()`. Both format the
same matcher fields with the same formatting logic.

Patch 1 consumes the entire iterator into a dictionary and tests membership.
Patch 2 searches until the first matching name and uses `None` as its missing
sentinel. In a general iterator these approaches would differ for duplicate
names (last versus first), a matching entry containing `None` (empty display
versus not found), or an exception/side effect during iteration after the match.

These cases are not produced by the repository's session plugin interface:

* Loaded plugin entries come from a dictionary, so their names are unique.
* Lazy matcher entries are also dictionary entries, and are yielded only when
  their name is not present among the loaded plugins. Therefore overriding a
  built-in plugin does not yield duplicate entries.
* Both parts of `iter_matchers()` filter out false-valued matcher collections,
  including `None` and empty collections.
* For valid plugin classes and ordinary matcher collections, scanning the
  remaining entries has no observable side effects. The extra traversal affects
  work performed, not the CLI result.

Patch 1's formatters use `matchers or []`, whereas Patch 2 iterates `matchers`
directly. Collections reaching the formatters from `main()` are nonempty
`Matchers` collections, so this makes no difference. Even an empty ordinary
collection would produce identical output if passed directly, but direct helper
calls are not the requested target.

The priority constants imported through different modules refer to the same
public constants and do not change formatting.

## Input classes considered

* An unknown plugin name: both patches emit `Plugin not found` and exit 1.
* A loaded plugin with populated matchers: both emit the same text or JSON and
  exit 0.
* A lazy built-in plugin: both obtain the same stored matcher collection.
* A loaded plugin overriding a lazy built-in: both use the loaded matchers;
  the lazy duplicate is suppressed by `iter_matchers()` itself.
* A plugin with no matchers: neither iterator exposes it, so both report that
  the plugin was not found.

No supported input to `main()` was identified that distinguishes these patches.
Generating the general-iterator counterexamples would require replacing project
code/state or violating the plugin matchers contract. No such test is included.

## Validation

Ran `difftest /testbed/tests/cli/main/test_show_matchers.py`. All four existing
cases (missing/present plugin, each in text/JSON mode) passed on the base commit,
Patch 1, and Patch 2. No distinguishing tests are submitted because none was
found within the required input and public-interface constraints.
