# Patch comparison and test plan

## Call relationships

`CSVKitUtility.__init__` builds the common parser and calls the concrete
utility's `add_arguments`. `In2CSV` inherits this constructor. Its `run` method
is the base `CSVKitUtility.run`, which calls its conversion `main`.
The `csvclean` and `csvcut` launchers construct their respective utilities and
call the same base `run` method.

## Behavioral differences

1. **Text-only output streams during conversion.** Patch 1 registers
   `--add-bom` in `In2CSV.add_arguments` and writes the Unicode BOM through
   `output_file.write` inside conversion. Patch 2 registers the flag in the
   common parser and writes bytes through `output_file.buffer` in `run`.
   Converting a simple CSV using `In2CSV(args, io.StringIO()).run()` with
   `--add-bom` should succeed in Patch 1 but raise AttributeError in Patch 2.
   A StringIO output is the repository's demonstrated public testing interface.

2. **Additional worksheet files.** For an XLSX conversion with
   `--write-sheets - --add-bom`, Patch 1 opens each worksheet output with
   utf-8-sig, while Patch 2 only prefixes the main output stream. A generated
   two-sheet workbook and a binary-backed text output stream should reveal
   BOM-prefixed worksheet files only in Patch 1.

3. **csvclean launcher flag availability.** Patch 1 does not add the flag to
   CSVClean. Patch 2 accepts it and prefixes stdout with the BOM. Invoke
   `launch_new_instance` through sys.argv, giving a small well-formed CSV,
   `--length-mismatch`, and `--add-bom`; observe stdout as bytes. Patch 1
   should reject the argument, while Patch 2 should emit BOM-prefixed CSV.

4. **csvcut launcher flag availability.** Similarly, invoke the csvcut
   launcher with `--add-bom -c name` and a small CSV. Patch 1 should reject
   the argument; Patch 2 should emit the selected column with a BOM.
   This exercises the separate public launcher, though the underlying flag
   availability difference is shared with csvclean.

## Constructor target

For ordinary In2CSV construction, both patches accept --add-bom, default it to
false, and store true when present. The option moves from utility-specific to
common registration, and its help wording/placement changes, but no semantic
constructor difference is identified. Conversion differences must not be
misrepresented as constructor differences. The report will state this rather
than asserting incidental help text.

## Observation and assertions

The planned outputs will be checked using difftest. Assertions will be kept
only after the corresponding patch has demonstrated the asserted result.
No project implementation will be mocked or inspected by the tests.

## Observed difftest results

All four tests distinguish the patches, with no validity warnings:

- `test_run_add_bom_with_text_only_output`: Patch 1 produces exactly
  `\ufeffname,value\nAda,7\n`; Patch 2 raises AttributeError because StringIO
  has no `buffer` attribute.
- `test_run_add_bom_on_exported_worksheets`: Patch 1 exports both expected
  UTF-8 BOM-prefixed worksheet CSVs; Patch 2 exports the same contents without
  BOMs, failing the byte-content assertion.
- `test_csvclean_launch_new_instance_add_bom`: Patch 2 emits exactly
  BOM + `name,value\nAda,7\n`; Patch 1 exits with argparse status 2.
- `test_csvcut_launch_new_instance_add_bom`: Patch 2 emits exactly
  BOM + `name\nAda\n`; Patch 1 exits with argparse status 2.

The unpatched baseline rejects --add-bom in all four cases (SystemExit 2).
