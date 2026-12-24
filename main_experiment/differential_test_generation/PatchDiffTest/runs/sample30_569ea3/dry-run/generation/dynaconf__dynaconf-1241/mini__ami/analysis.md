# Patch comparison

Both patches change only the comma-separated string branch of Merge initialization. Patch 1 strips whitespace from every split item and parses each item with TOML conversion enabled. Patch 2 passes the split list to parse_conf_data with TOML conversion enabled, without explicitly stripping its elements. Recursive list parsing may otherwise make these equivalent; whitespace-sensitive string values are the primary candidate difference. Numeric and boolean conversion alone is not necessarily a difference, because list parsing can recurse.

## Target paths and revealing inputs

* Settings.set: setting an existing list to `@merge alpha, beta ` invokes Merge through the setting parser. Bare string items with leading/trailing spaces should reveal whether whitespace is retained. Empty/whitespace-only items and quoted strings with surrounding whitespace are additional input classes worth probing.
* env_loader.load_from_env: loading an environment variable containing a comma-separated merge token invokes the same parser before updating settings. A dedicated prefix and existing list let the result be observed through ordinary attribute access. Whitespace-bearing bare items should reveal the same parsing distinction.
* LazySettings.__getattr__: first attribute access initializes lazy settings and loads configuration, including environment-provided merge tokens. A uniquely prefixed environment variable containing a merge token can expose the difference on first public attribute access, without inspecting lazy internals. Alternatively documented public hooks can trigger merges during attribute access.

All assertions will be based on actual difftest observations. Tests will use public configuration and loader interfaces only, with environment changes isolated by pytest monkeypatch.

## Observed results and final coverage

Difftest confirmed that Patch 2 recursively parses list elements but preserves whitespace on bare string elements. Patch 1's explicit strip introduces the following observable differences:

1. `Settings.set('ITEMS', '@merge alpha, beta ,   ')`, starting with `['seed']`: Patch 1 produces `['seed', 'alpha', 'beta', '']`; Patch 2 produces `['seed', 'alpha', ' beta ', '   ']`. The final test isolates the whitespace-only item by asserting its final value.
2. `load_from_env` with an existing `['seed']` list and environment value `@merge alpha, beta `: Patch 1 yields `['seed', 'alpha', 'beta']`; Patch 2 yields `['seed', 'alpha', ' beta ']`. This checks padded nonempty bare strings.
3. First lazy attribute access with an environment value `@merge alpha, @int 7`: Patch 1 yields `['alpha', 7]`; Patch 2 yields `['alpha', ' @int 7']`. Stripping enables recognition of the explicit converter, so this distinction affects types as well as whitespace. LazySettings attribute access triggers initial environment loading and thereby Merge initialization.

All three final tests assert observed Patch 1 behavior. No claim that Patch 1 is the intended behavior is required. Settings files and dotenv loading are disabled, and environment inputs use test-specific prefixes restored by monkeypatch.
