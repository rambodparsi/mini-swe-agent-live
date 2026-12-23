# Patch comparison and test plan

Patch 1 registers `--add-bom` only in In2CSV.add_arguments, writes U+FEFF
through output_file.write in In2CSV.main, and uses utf-8-sig for additional
sheet files. Patch 2 registers the option in the common parser (except for
explicitly excluded utilities), and CSVKitUtility.run writes BOM_UTF8 to
output_file.buffer before calling main. The latter requires a binary buffer,
whereas the former works with the StringIO output streams used by the existing
tests. Neither patch is assumed correct.

## Targets and revealing inputs

1. CSVKitUtility.run: construct In2CSV with a small CSV input, --add-bom,
   --no-inference, and an io.StringIO output_file. Both constructors accept
   this input. Patch 1 can write the BOM and CSV as text; Patch 2 attempts to
   access the absent buffer attribute before conversion. This directly tests
   the inherited run method through In2CSV.
2. CSVKitUtility.__init__ reaching In2CSV.add_arguments: ordinary argument
   parsing has the same meaning in both patches (the same boolean flag and
   default). The public --help output does differ: Patch 1 calls it a
   "UTF-8 byte order mark (BOM)", while Patch 2 uses "UTF-8 byte-order mark
   (BOM)". Construct In2CSV with --help and capture its argparse output and
   successful help exit. This checks the user-visible description, not private
   parser internals. It is a narrower documentation difference, not a claim
   that the accepted In2CSV argument sets differ.
3. csvclean.launch_new_instance: sys.argv containing --add-bom,
   --length-mismatch, and a valid CSV path. Patch 1 rejects the new option;
   Patch 2 accepts it and writes BOM-prefixed cleaned CSV to stdout via run.
   Use a binary-capable captured stdout so the new byte write is supported.
4. csvcut.launch_new_instance: sys.argv containing --add-bom, -c name, and a
   two-column CSV path. Patch 1 rejects the option; Patch 2 writes the selected
   column with a BOM. This exercises a different public command and selection
   operation, rather than invoking csvclean again.

Additional differences outside these targets include BOMs in saved workbook
sheets (Patch 1 only) and BOM emission on In2CSV early-return paths (Patch 2
writes before main). They are not needed for the small targeted suite.

Tests use only public constructors, run, command entry points, normal file
inputs, and stdout/help output. Only sys.argv is replaced; project code is
not replaced or inspected. Exact assertions will be retained only after
observing them under difftest.

## Observed difftest results

All four tests distinguish the patches, with no validity warnings:

- test_run_in2csv_bom_with_text_output: Patch 1 passes with exactly
  `\ufeffname,value\nAlice,7\n`; Patch 2 raises AttributeError because StringIO
  has no buffer attribute.
- test_init_in2csv_help_bom_description: Patch 1 passes the normalized help
  substring assertion and exits with status 0; Patch 2 fails that assertion.
- test_csvclean_launch_new_instance_bom: Patch 2 passes with exactly the UTF-8
  BOM followed by `name,value\nAlice,7\n`; Patch 1 exits with argparse status 2.
- test_csvcut_launch_new_instance_bom_selection: Patch 2 passes with exactly
  the UTF-8 BOM followed by `name\nAlice\n`; Patch 1 exits with argparse status 2.

The unpatched base rejects --add-bom and lacks the asserted help description.
All exact expected values in the suite were observed in this run.
