# Patch comparison

## Target and call relationship

The target is `src/streamlink_cli/main.py - main`. With `--show-matchers NAME`, its CLI dispatch reaches `show_matchers`, which looks up NAME with `session.plugins.iter_matchers()`. A missing entry (or an entry whose matchers value is None) produces `StreamlinkCLIError("Plugin not found", code=1)` in both patches. Otherwise the CLI chooses the text or JSON formatter according to `--json`.

## Changes compared

1. Patch 1 imports the priority constants directly from `streamlink.plugin.plugin`; Patch 2 imports the same exported constants through `streamlink.plugin`. This does not change their values or the CLI's behavior.
2. The generator variable in the matcher lookup is named `m` in Patch 1 and `matchers` in Patch 2. The variables are bound identically, with the same comparison and fallback.
3. Both formatters iterate over `matchers or []` in Patch 1 and `matchers` in Patch 2. For a nonempty ordinary Matchers collection these select the same object. For an empty Matchers collection, Patch 1 selects an empty list and Patch 2 iterates the empty collection: both perform zero iterations. Text output is empty and JSON output is an empty array in either case. A None value cannot reach these formatters through main because show_matchers rejects it first.

## Potential distinguishing inputs and their reachability

The fallback could distinguish a direct formatter call with None, or an unusual object that is falsey but yields elements or raises when iterated. The requested target is main, not the formatters, and None is rejected before formatting. The normal Matchers collection is list-like: its empty instance is falsey and iterates to an empty list. Manufacturing a replacement project collection or replacing the CLI lookup would not test the supported public CLI behavior under the stated rules.

Valid inputs to check are a missing plugin, a known plugin with one or more matchers, an empty matcher collection, and text versus JSON mode. None identifies a semantic difference between these patches. The existing CLI matcher tests will be run with difftest to corroborate the reachable behavior; if they show no distinguishing case, no differentiating tests will be submitted.

## Validation results

`difftest /testbed/tests/cli/main/test_show_matchers.py` passed all four existing tests under the base, Patch 1, and Patch 2: plugin-not-found and populated matcher output in both text and JSON modes. It reported zero differing outcomes.

Runtime checks also confirmed that all four priority constants have the same values through the two import paths. Empty Matchers instances are falsey and yield no elements. No reachable difference was identified for main. Consequently, test_diff.py contains no artificial distinguishing test, and the target report records the absence of a difference.

The final valid-Matcher runtime check confirmed identical iteration with and without the fallback for both an empty collection (length 0, falsey) and a populated collection (length 1, truthy).
