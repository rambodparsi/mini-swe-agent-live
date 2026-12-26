# Behavioral comparison

The CLI `main()` dispatches `--show-matchers NAME` to `show_matchers` and renders its errors as text or JSON, with the corresponding exit status.

Patch 1 selects the first matching iterator entry with `next(..., None)` and treats a selected value of `None` as an absent plugin. Patch 2 collects all entries into a dictionary and checks key membership, so a present name with a `None` matcher collection is accepted. Both output helpers accept empty/falsy collections through `matchers or []`.

A plugin subclass registered through `session.plugins.update`, without any `pluginmatcher` decorators, is the input to investigate: if its matcher collection is `None` and is included by `iter_matchers`, Patch 1 reports “Plugin not found” while Patch 2 succeeds with empty output (or an empty JSON array).

Other algorithmic differences are first-entry versus last-entry selection for duplicate names, and early termination versus full iterator consumption. The public plugin registry uses unique names; no valid input producing duplicate entries or iteration side effects has been established. These differences will not be simulated by replacing project code.

The test will exercise `main()` using the repository's CLI fixtures, public plugin registration, and `--show-matchers`. Initial execution will establish the actual CLI output before final assertions are added. Text and JSON are alternate renderings of the same semantic difference, so only one will be retained.

## Initial observation

An undecorated plugin is omitted by `iter_matchers()` (observed iterator result: `[]`). Both patched CLIs therefore report the plugin missing. This candidate does not distinguish the patches. The iterator's public return annotation is `Iterator[tuple[str, Matchers]]`, not optional matcher collections.

The remaining check is whether public overrides of lazy built-in plugins leave duplicate iterator entries. This can be tested with the supported `plugins-builtin` / `plugins-lazy` session fixture options and `session.plugins.update`.

## Lazy override observation

With built-ins and lazy loading enabled, overriding `twitch` through `session.plugins.update` produced exactly one `twitch` entry, containing the new matcher. Both patches exited with status 0 and produced identical JSON containing pattern `override-only`, priority 20, flags 0, and name null. The public override did not produce duplicate iterator entries.

## Existing CLI coverage

Running `difftest /testbed/tests/cli/main/test_show_matchers.py` produced four passing tests under each patch: missing plugin in text and JSON modes, and a decorated plugin in text and JSON modes. No distinguishing outcome was observed.

## Conclusion

No semantic difference was found for the allowed public inputs examined. The patches have abstract differences when supplied duplicate names, a present `None` value, or an iterator whose unconsumed tail has observable effects. No supported public registry input establishing those conditions was found. The observed registry filters plugins without matchers and produces only one matcher entry after a public lazy-plugin override. For unique names with actual matcher collections and side-effect-free iteration, both algorithms select the same collection or raise the same missing-plugin error; their rendering helpers are identical.

No differentiating tests are submitted. The exploratory probes were removed rather than retained as always-failing tests or tests that pass equally under both patches.
