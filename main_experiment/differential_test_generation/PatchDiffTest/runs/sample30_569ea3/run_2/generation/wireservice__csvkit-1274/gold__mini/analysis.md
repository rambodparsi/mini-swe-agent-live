# Behavioral comparison

Patch 1 adds `--add-bom` only to In2CSV's argument registration and writes a
Unicode U+FEFF in In2CSV.main. It also opens exported workbook-sheet files with
utf-8-sig when requested. Patch 2 registers the flag in the shared parser
(except for explicit exclusions), writes BOM_UTF8 to output_file.buffer in
CSVKitUtility.run, and does not change the sheet-file writer.

## Targets and revealing inputs

* CSVKitUtility.run: construct In2CSV with a small CSV, --add-bom, --no-inference,
  and io.StringIO as output_file. Patch 1 supports this text-only output and
  writes a leading U+FEFF; Patch 2 attempts to access its nonexistent buffer.
  A separate input class is an XLSX workbook with --write-sheets: with a real
  buffered text stdout, both patches can write the main stream, but only Patch
  1 adds a BOM to each exported sheet file. The existing examples/sheets.xlsx
  fixture can be copied into a temporary directory to isolate output files.
* CSVKitUtility.__init__ reaching In2CSV.add_arguments: for ordinary In2CSV
  arguments both patches register the same store_true flag and default. There
  is no independent parsing difference for these inputs (help wording and
  registration order differ). The text-output test constructs In2CSV through
  this initializer, passes --add-bom there, and exercises the supplied stream
  with run, thus checking the constructor-to-run integration rather than
  asserting different parsed flag values.
* csvclean.launch_new_instance: invoke with an isolated CSV, --add-bom and
  --enable-all-checks, redirecting sys.stdout to a buffered UTF-8 text stream.
  Patch 1 rejects the new flag; Patch 2 accepts it and prefixes cleaned CSV
  output with the UTF-8 BOM through the shared runner.
* csvcut.launch_new_instance: invoke with --add-bom and a column selection on
  a two-column CSV. Patch 1 rejects the flag; Patch 2 emits a BOM followed by
  only the requested column through the shared runner.

Tests will assert actual public outputs after difftest observation. They will
not read implementation state or replace project functions. Only process
arguments and stdout (external CLI inputs/outputs) will be redirected.

## Observed difftest results

All four tests differentiate the patches, with no validity warnings:

* Text-only constructor/run integration: Patch 1 passes with exactly
  `\ufeffname,value\nAlice,7\n`; Patch 2 raises AttributeError because StringIO
  has no buffer attribute.
* Workbook exports: Patch 1 passes the check that exported CSV files exist and
  all start with UTF-8 BOM bytes; Patch 2 fails the BOM check.
* csvclean entry point: Patch 2 passes with exactly BOM +
  `name,value\nAlice,7\n`; Patch 1 raises SystemExit(2) during argument parsing.
* csvcut entry point: Patch 2 passes with exactly BOM + `name\nAlice\n`;
  Patch 1 raises SystemExit(2) during argument parsing.

The unpatched base rejects --add-bom in every test. The constructor target is
covered by the first test as an integration case; its assertion concerns the
observable use of the output stream supplied during construction, not an
independent difference in In2CSV argument parsing.
