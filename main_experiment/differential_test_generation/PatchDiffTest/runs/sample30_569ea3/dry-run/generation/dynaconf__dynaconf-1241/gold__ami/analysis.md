# Patch comparison

Both patches parse each comma-separated item in an explicit `@merge` value with `parse_conf_data(..., tomlfy=True)`. Patch 1 first calls `strip()` on each item; Patch 2 passes the original item. There is no difference when items have no surrounding whitespace, or when the parser itself ignores that whitespace (as it normally does for TOML numbers and booleans).

The likely observable difference is in items which fall back to ordinary strings: Patch 1 removes surrounding whitespace and Patch 2 may preserve it. Leading whitespace may also prevent an explicit converter token such as `@str` from being recognized in Patch 2. These cases need runtime confirmation before assertions are selected.

Public entry points:

* `Settings.set`: setting a list to an explicit comma-separated `@merge` value invokes Merge through configuration parsing. Ordinary unquoted words with surrounding spaces should reveal the string-fallback difference.
* `load_from_env`: loading a prefixed environment variable with an explicit `@merge` value invokes Merge before updating settings. Whitespace before an item containing a converter token should reveal whether trimming changes token recognition.
* `LazySettings.__getattr__`: the first public attribute read initializes lazy settings, including values supplied as constructor options or loaded from environment. An explicit merge value in that input reaches Merge during initialization. Whitespace-only items between commas should reveal whether empty items become empty strings or retain whitespace.

Tests will use isolated settings and environment prefixes, and will assert only runtime-observed outcomes. No private state or project code replacement is needed.

## Runtime confirmation

`difftest` confirmed these exact outcomes:

| Entry point and input | Patch 1 | Patch 2 |
| --- | --- | --- |
| `Settings.set('ITEMS', '@merge alpha, beta ')` | `['alpha', 'beta']` | `['alpha', ' beta ']` |
| `load_from_env` with `DIFFPROBE_ITEMS='@merge alpha, @str 42'` | `['alpha', '42']` | `['alpha', ' @str 42']` |
| First `LazySettings.ITEMS` read with constructor value `'@merge alpha,   ,omega'` | `['alpha', '', 'omega']` | `['alpha', '   ', 'omega']` |

The final suite selects Patch 1's observed results, without claiming they are more correct. The tests distinguish ordinary string trimming, converter activation, and whitespace-only items respectively. The lazy attribute test reaches parsing during first initialization, rather than relying on hooks or private internals.
