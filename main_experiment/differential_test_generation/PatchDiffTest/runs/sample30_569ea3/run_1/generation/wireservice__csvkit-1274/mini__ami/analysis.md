# Observed behavioral differences

## Constructor: CLI help
`CSVKitUtility.__init__` calls the overridden `In2CSV.add_arguments`.
Both patches accept `--add-bom`, but their public help descriptions and option
ordering differ. `In2CSV(['--help'])` exits with status 0 in both versions.
Patch 1's help contains “Excel compatibility.”; Patch 2 instead describes a BOM
at the beginning of output and opening CSV files in Excel. The constructor test
checks the distinct wording after normalizing argparse's line wrapping.

## Run: saved Excel sheets
`CSVKitUtility.run` dispatches to `In2CSV.main`. With `--add-bom`, Patch 1
opens saved sheet files using `utf-8-sig`; Patch 2 does not change their encoding.
Copying `examples/sheets.xls` to a temporary directory and running with
`--write-sheets - --add-bom` produces `sheets_0.csv` in both versions. Its bytes
start with EF BB BF only in Patch 1. This is separate from the stdout BOM,
which both patches produce on successful conversion.

## Launcher: stdout on early conversion failure
`launch_new_instance` constructs and runs `In2CSV` using process arguments.
Patch 2 writes the stdout BOM before input/column-type setup, whereas Patch 1
writes it afterward. A valid small CSV with `--add-bom --locale xx_YY` raises
Babel's `UnknownLocaleError` in both patches. Patch 1 leaves stdout empty;
Patch 2 leaves a single U+FEFF. The test checks this observable output through
the public launcher and replaces only the external process argument list.

Malformed Excel and missing fixed-width schema probes did not distinguish the
patches: both wrote the BOM before those failures, so those probes were removed.
All retained assertions use values or exceptions observed under difftest.
