# Patch comparison

Patch 1 splits comma-separated `@merge` values, strips each fragment, then parses each fragment individually with TOML conversion enabled. Patch 2 splits the same value and passes the resulting list to `parse_conf_data`, without explicitly stripping the fragments. The likely semantic difference is therefore whitespace handling, rather than simply whether list elements undergo parsing. Public-interface experiments will determine which fragment classes preserve this difference.

## Targets and revealing inputs

- `dynaconf/base.py - Settings::set`: setting an existing list to `@merge alpha, beta` reaches `Merge` through configuration parsing. Plain string fragments with leading whitespace should reveal whether whitespace is stripped or retained.
- `dynaconf/loaders/env_loader.py - load_from_env`: loading a prefixed environment variable containing a comma-separated merge reaches the same parsing path before updating settings. A fragment such as ` @int 7` should reveal whether stripping allows an explicit converter to be recognized.
- `dynaconf/base.py - LazySettings::__getattr__`: first attribute access initializes lazy settings and parses constructor-supplied configuration values. A comma-separated merge containing a whitespace-prefixed string or conversion token should expose the difference during initialization. Inputs with quoted strings or mixed types will be checked to avoid assuming that recursive list parsing differs from per-fragment parsing in all cases.

The tests will use only public constructors, setting/access APIs, and the environment loader. No project source inspection, private-state access, or project-code replacement is needed. Expected outputs will be fixed only after running the candidate cases under both patches.

## Observed results

The diagnostic run under `difftest` confirmed three distinct observable consequences:

| Public entry point and input | Patch 1 result | Patch 2 result |
| --- | --- | --- |
| `Settings.set('ITEMS', '@merge alpha, beta')`, starting with `['seed']` | `['seed', 'alpha', 'beta']` | `['seed', 'alpha', ' beta']` |
| `load_from_env`, single key whose value is `@merge alpha, @int 7`, starting with `['seed']` | `['seed', 'alpha', 7]` | `['seed', 'alpha', ' @int 7']` |
| First lazy attribute access with constructor value `@merge alpha,   ,omega` | `['alpha', '', 'omega']` | `['alpha', '   ', 'omega']` |

Thus the difference affects plain string content, explicit converter recognition (and consequently element type), and whitespace-only fragment normalization. The final tests assert these observed Patch 1 outputs; they do not assume that either patch is universally correct. Each test exercises its target directly: `Settings.set`, `load_from_env`, or lazy attribute access that triggers initial configuration parsing. The existing-list tests also show that the merge retains the original list member.
