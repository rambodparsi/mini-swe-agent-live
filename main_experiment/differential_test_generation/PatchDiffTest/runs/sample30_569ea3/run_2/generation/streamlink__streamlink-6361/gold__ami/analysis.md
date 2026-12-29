# Patch comparison

## Relationship between the targets

`show_matchers` obtains matcher collections from `session.plugins.iter_matchers()` and sends the selected collection to either `show_matchers_text` or `show_matchers_json`, according to `console.json`. The two formatting functions do not call back into `show_matchers` or the plugin registry.

Both patches make exactly the same changes to the formatter functions: they accept a `Matchers` collection instead of a plugin class and iterate over `matchers or []`. There is no semantic difference between those functions in the two patches, for any common input.

## Potential differences in show_matchers

Patch 1 uses a short-circuiting search with a default of None. Patch 2 consumes the entire iterator into a dictionary and checks membership. These algorithms could differ if:

1. The iterator yielded duplicate plugin names with different matcher collections: Patch 1 would select the first, Patch 2 the last.
2. An entry had a None matcher collection: Patch 1 would raise `StreamlinkCLIError`, whereas Patch 2 would format an empty collection.
3. Consuming entries after the selected entry had observable side effects or raised an exception: only Patch 2 would necessarily consume those entries.

These are conditional differences, not observed supported inputs. A fabricated session or replacement registry iterator would not respect the test constraints.

## Public-interface exploration before writing tests

Using real `Streamlink` sessions and public plugin registration:

- Registering an undecorated `Plugin` subclass gives it an empty matcher collection, and `iter_matchers()` omits that plugin. It does not yield None.
- A decorated plugin is yielded with its actual matcher collection.
- Adding a plugin through `session.plugins.update()` produces one entry for that name.
- Loading lazy JSON matcher metadata (with only external filesystem and package-metadata dependencies replaced) and then registering an override replaces the matcher collection for the existing name. It does not produce duplicate names.
- The ordinary built-in registry also yields one entry per plugin name.

Thus no supported distinguishing input has been found. Missing names should raise the same error in both patches; existing matcher entries should produce identical text or JSON; empty matcher plugins are omitted in both. Empty and nonempty `Matchers` arguments to either formatter have identical implementations under the patches.

## Validation plan

Run comparison probes through `difftest` for real registered plugins in text and JSON modes, missing and matcherless plugins, a lazy metadata override, and direct formatter calls with empty and nonempty collections. These probes are diagnostic only: if they pass under both patches they will not be submitted as differentiating tests. Final target reporting will explain the absence of distinguishing tests rather than fabricate unsupported registry states.

## Validation results

Ran `/work/probe_matchers.py` with `difftest` twice, strengthening output checks in the second run using values first observed through the public CLI output interface. All nine probe cases passed under both Patch 1 and Patch 2, with zero differing outcomes. The probes covered registered text/JSON output, missing and matcherless names, a lazy metadata override, and direct empty/nonempty formatter calls. Some probes differed from the base revision, which is expected because both patches change the formatter argument contract and the handling of matcherless plugins.

No distinguishing tests are submitted. `/work/test_diff.py` contains only a module docstring. The diagnostic probes remain separate and are not listed as target coverage because they do not distinguish the two patches.
