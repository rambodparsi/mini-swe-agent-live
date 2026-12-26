# Behavioral comparison

Patch 1 splits the comma form of `@merge`, strips each item, and parses each
item with TOML conversion enabled. Patch 2 sends the split list through
`parse_conf_data` without explicitly stripping the items. Both intend recursive
conversion; the potential semantic difference is whitespace retained on items
and whether leading whitespace prevents recognition of conversion tokens.
Inputs without commas, and comma items without surrounding whitespace, are not
the distinguishing cases.

Public-interface paths to check:

* `Settings.set`: pass `@merge alpha, beta ` as a value, optionally merging
  into an existing list. Plain string items should expose whitespace retention.
* `load_from_env`: supply an environment variable with a comma-form merge whose
  later items contain leading whitespace before conversion tokens. Environment
  loading parses the value and updates Settings, reaching Merge construction.
* `LazySettings.__getattr__`: construct a lazy configuration with a comma-form
  merge value and trigger initialization by reading its public setting
  attribute. This reaches Settings initialization/set and Merge construction.
  Quoted items with surrounding whitespace may reveal TOML recognition changes.

These are hypotheses to validate with difftest before recording final expected
values. No source inspection or private-state access is needed.

## Observed results and final coverage

Difftest confirmed that recursive parsing in Patch 2 does not itself strip plain
strings or recognize conversion tokens preceded by spaces. It does accept
surrounding whitespace for quoted TOML strings, so that candidate was discarded.
The final tests each assert results observed under Patch 1:

1. `Settings.set('ITEMS', '@merge alpha, beta ')` yields `['alpha', 'beta']`
   under Patch 1 and `['alpha', ' beta ']` under Patch 2. This checks trimming
   of ordinary string items through the direct setter.
2. `load_from_env` with `DIFFPROBE_ITEMS='@merge alpha, @int 2'` yields
   `['alpha', 2]` under Patch 1 and `['alpha', ' @int 2']` under Patch 2.
   This checks explicit converter recognition, not just string normalization.
3. First attribute access on a Dynaconf instance initialized with
   `ITEMS='@merge alpha,   ,beta'` yields `['alpha', '', 'beta']` under Patch 1
   and `['alpha', '   ', 'beta']` under Patch 2. LazySettings attribute access
   triggers initialization, which parses the supplied settings via Settings.set.
   This checks the whitespace-only/empty-element input class.

All results are checked through public setting access; environment input uses
pytest's environment-variable fixture support, with a dedicated prefix. No
project functions or private attributes are replaced or inspected.
