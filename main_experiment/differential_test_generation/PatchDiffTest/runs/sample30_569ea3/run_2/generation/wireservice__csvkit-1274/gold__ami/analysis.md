# Behavioral analysis

Patch 1 adds `--add-bom` to CSVKitUtility's common parser (except when
`add-bom` is overridden). Its run method opens the input and then writes
`BOM_UTF8` directly to `output_file.buffer`, before running the utility's main
method. Patch 2 leaves the shared parser and run method unchanged. Instead,
In2CSV alone declares the option and writes the Unicode character U+FEFF in
its main method, after its early-return checks.

Consequences and revealing inputs:

1. CSVKitUtility.__init__ calls the common parser initializer. Constructing CSVCut through its inherited
   initializer with an empty argument list and asking its public argument
   parser for help exposes `--add-bom` with Patch 1, but not Patch 2. This tests
   registration through a concrete utility which does not itself add a BOM option.
2. CSVKitUtility.run is inherited by In2CSV. An In2CSV instance converting a
   small CSV file with `--add-bom --no-inference` and an io.StringIO output
   accepts the argument under both patches. Patch 1 attempts to use the
   nonexistent buffer attribute; Patch 2 can write the Unicode BOM and CSV
   into the text-only output. This isolates the output-stream compatibility
   difference from argument acceptance.
3. csvclean.launch_new_instance constructs CSVClean and calls inherited run.
   With `--add-bom --header-normalize-space`, an input CSV with spaced header
   names, and a buffered UTF-8 stdout, Patch 1 should emit BOM-prefixed cleaned
   CSV. Patch 2 rejects the BOM option before processing the CSV.
4. csvcut.launch_new_instance constructs CSVCut and calls inherited run.
   With `--add-bom --names`, Patch 1 should prefix even the textual column-name
   listing with a BOM. Patch 2 rejects this option. Unlike the cleaning test,
   this exercises non-CSV report output through the shared run method.

Additional semantic differences not needed for these target tests include
raw UTF-8 bytes versus output-encoding-dependent BOM bytes, and the timing of
BOM output relative to In2CSV's early-return operations. CSVPy and SQL2CSV are
explicitly excluded from Patch 1's common flag, and neither gains the flag
under Patch 2.

The tests will use only public constructors, run methods, argument-parser help,
and launchers. Temporary files and standard-library streams provide input and
capture output; only sys.argv and sys.stdout will be substituted for launchers.

## Validation

The first difftest run confirmed the expected exact outputs for both launchers
and In2CSV with text-only output. It also showed that the abstract base utility
cannot be constructed directly (its add_arguments raises NotImplementedError),
so the constructor test now uses the concrete CSVCut subclass to reach the same
inherited constructor and common parser.

The revised constructor test passes under Patch 1 and fails under Patch 2.
All four tests distinguish the patches; no validity warnings were reported.
