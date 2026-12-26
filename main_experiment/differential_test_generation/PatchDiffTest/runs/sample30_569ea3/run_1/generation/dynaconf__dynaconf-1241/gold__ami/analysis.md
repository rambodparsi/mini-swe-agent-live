# Patch comparison

Patch 1 strips each comma-separated item before calling `parse_conf_data`;
Patch 2 passes each item unchanged. Both parse the complete merge payload
first, so valid TOML lists and dictionaries are not useful distinguishing
inputs. The difference is confined to payloads reaching the comma fallback.

Potential observable differences include preservation of whitespace in bare
string items, recognition of conversion tokens preceded by whitespace, and
whether a whitespace-only item becomes an empty string. Numeric TOML items
may already tolerate whitespace, so they are not sufficient evidence.

## Target paths and proposed inputs

* `Settings.set`: setting an existing list to `@merge alpha, beta ` reaches
  the merge converter through configuration parsing. The bare second item
  should expose whether leading/trailing whitespace is retained.
* `env_loader.load_from_env`: an environment variable containing
  `@merge alpha,   ,omega` reaches the converter during environment parsing.
  Its whitespace-only middle item should distinguish an empty string from
  retained spaces.
* `LazySettings.__getattr__`: first attribute access initializes a lazy
  configuration and loads prefixed environment variables. A value containing
  `@merge alpha, @str beta` should expose whether whitespace before a
  conversion token prevents its recognition.

These are hypotheses to be checked with difftest before finalizing assertions.
Each target will have one small public-interface test; environment changes
will be isolated with pytest's monkeypatch fixture and unique prefixes.

## Verified results

`difftest /work/test_diff.py` ran all three tests under the base revision and
both patches. All three passed under Patch 1 and failed under Patch 2 (and
under the base revision). No validity warnings were reported.

Observed outcomes:

* `Settings.set`: Patch 1 produced `["seed", "alpha", "beta"]`;
  Patch 2 retained the second item's surrounding spaces as `" beta "`.
* `load_from_env`: Patch 1 produced `["seed", "alpha", "", "omega"]`;
  Patch 2 retained the middle item's three spaces.
* `LazySettings.__getattr__`: Patch 1 produced `["alpha", "beta"]`;
  Patch 2 retained `" @str beta"` rather than recognizing its converter.

The tests assert only the values observed under Patch 1. They exercise
separate input classes, use public configuration operations, and neither
inspect nor replace project code. The lazy-access test deliberately leaves
initialization until the asserted attribute read, so parsing is reached
through the target lazy getter rather than an earlier explicit set.
