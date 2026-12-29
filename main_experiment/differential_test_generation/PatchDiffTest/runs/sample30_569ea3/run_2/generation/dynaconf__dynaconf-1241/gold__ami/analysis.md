# Patch comparison

The only supplied code difference is in the comma-separated fallback in
Merge.__init__: Patch 1 strips each field before parse_conf_data, while Patch 2
passes the field unchanged. Both request TOML parsing. Inputs handled as complete
TOML values, dictionaries, or single non-comma values do not exercise this change.
TOML parsing may already ignore whitespace for valid TOML literals, so those
inputs are not sufficient on their own to distinguish the patches.

Candidate observable differences and public entry points:

1. Settings.set parses explicit @merge strings. A comma-separated list of bare,
   non-TOML words with surrounding spaces should retain those spaces in Patch 2
   but lose them in Patch 1. Merge into an existing list to check the result.
2. env_loader.load_from_env parses environment values before installing them in
   settings. A comma field containing a converter token preceded by whitespace
   (for example ` @str 42`) may only be recognized as a converter after Patch 1
   strips the field. Load a single explicitly prefixed environment variable.
3. LazySettings.__getattr__ initializes settings on first attribute access,
   including environment loading. An @merge list containing an interior
   whitespace-only field should produce an empty string in Patch 1 and a
   whitespace string in Patch 2. Read that setting by attribute without prior
   initialization.

These are candidate consequences of the supplied code, not assumed test results.
I will use difftest to observe actual values and retain assertions only when
confirmed under one patch. Tests will use separate settings instances and unique
environment prefixes, with no source inspection or project monkeypatching.

## Observed results

The preliminary difftest probes confirmed all three candidate differences:

- Settings.set: Patch 1 produced `['seed', 'alpha', 'beta', 'gamma']`;
  Patch 2 produced `['seed', 'alpha ', ' beta', 'gamma']`.
- load_from_env: Patch 1 produced `['seed', 'alpha', '42', 'omega']`;
  Patch 2 produced `['seed', 'alpha', ' @str 42', 'omega']`.
- LazySettings.__getattr__: Patch 1 produced `['alpha', '', 'omega']`;
  Patch 2 produced `['alpha', '   ', 'omega']`.

The final tests assert the observed Patch 1 values, without treating either
patch as the correct specification. They cover separate input classes: bare
string padding, converter recognition, and whitespace-only fields.
