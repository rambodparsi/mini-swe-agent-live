# Patch comparison

## Constructor and argument registration
`In2CSV` inherits `CSVKitUtility.__init__`, which calls `add_arguments` and
parses the supplied arguments. Both patches register the same boolean option,
`--add-bom`, with destination `add_bom`, default false and store_true action.
Patch 1 registers it before the format-specific arguments; Patch 2 registers it
last and supplies the otherwise identical destination explicitly. Help wording
and display ordering differ, but the accepted arguments and their parsed values
do not. There is no semantic constructor difference to test in isolation.

## Conversion through CSVKitUtility.run
`run()` calls `In2CSV.main()`. Both patches emit one BOM for successful primary
CSV conversion when requested, and neither emits one for the sheet-name listing
(which returns before either insertion point).

Patch 1 additionally opens the files created by `--write-sheets` using
`utf-8-sig` when `--add-bom` is set. Patch 2 leaves these files at the default
encoding without adding a BOM. A small XLSX workbook containing a header and a
data row, converted with `--add-bom --write-sheets -`, exposes this difference
in the bytes of the resulting `_0.csv` file. Test this through `In2CSV.run()`.

## Conversion through launch_new_instance
The public entry point constructs `In2CSV` from sys.argv and calls run(), so it
also exposes main's output timing. Patch 2 writes the BOM after format selection
and the sheet-name early return, but before opening the input or preparing the
reader. Patch 1 waits until after opening the input and reader preparation.
Consequently, an explicitly requested XLSX conversion of a nonexistent path
raises FileNotFoundError in both patches, but leaves stdout empty in Patch 1
and containing a BOM in Patch 2. Test this through launch_new_instance using
sys.argv and captured stdout. This is distinct from the extra-sheet encoding
difference and also checks a normal CLI error case.

Other early failures during reader preparation can expose the same timing
difference; they need not be repeated in separate tests. Errors during format
selection, sheet-name listing, or after conversion starts do not distinguish
the insertion points.
