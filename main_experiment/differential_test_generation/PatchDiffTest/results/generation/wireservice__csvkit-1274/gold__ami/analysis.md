# Behavioral analysis

Patch 1 registers `--add-bom` in CSVKitUtility's common parser, unless a utility opts out. Its inherited run method writes BOM_UTF8 to output_file.buffer before calling main. Patch 2 leaves the common parser and run method unchanged; only In2CSV registers the option and its main method writes a Unicode BOM to output_file.

The resulting differences and revealing inputs are:

1. CSVKitUtility.run, reached through In2CSV.run: passing --add-bom with ordinary CSV input and an io.StringIO output is supported by Patch 2's text write. Patch 1 instead attempts to access the text-only stream's nonexistent buffer. The test will check the complete emitted text under Patch 2, including the BOM and CSV content.
2. CSVKitUtility.__init__, reached through CSVCut construction: the common parser built by construction advertises --add-bom in Patch 1 but not Patch 2. Construct CSVCut with an empty argument list and inspect its public argument parser's help. No run or input opening is necessary.
3. csvclean.launch_new_instance constructs CSVClean and calls inherited run. With --add-bom and a valid CSV input and --header-normalize-space, Patch 1 accepts the option and writes a BOM to standard output. Patch 2 rejects the unknown option during construction. Use a real text wrapper with a binary buffer so that Patch 1 can perform its write.
4. csvcut.launch_new_instance constructs CSVCut and calls inherited run. With --add-bom, a column selection and a valid CSV file, Patch 1 emits a BOM followed by the selected CSV column. Patch 2 rejects the option. Capture standard output using a text wrapper with a real binary buffer, then compare the complete bytes.

The launch tests cover different public utilities and their respective header normalization and column selection behaviors. All observations use public APIs, argument parsing and captured output. No repository implementation is replaced or inspected.

Validation: the public csvclean help shows that this version uses --header-normalize-space rather than the older -n dry-run option. The csvclean test therefore supplies a whitespace-padded header and requests normalization. Initial difftest observations confirm Patch 2 supports StringIO BOM output, while Patch 1 raises AttributeError; Patch 1 exposes the common flag and emits the expected selected-column bytes, while Patch 2 does neither.

Final difftest run: all four tests distinguish the patches, with no validity warnings. The In2CSV text-stream test passes only on Patch 2. The constructor help, csvclean BOM prefix, and csvcut complete selected-column output tests pass only on Patch 1. On Patch 2 both launch tests raise SystemExit(2) because the option is unknown. The csvclean assertion checks only the observed BOM prefix; header normalization supplies a documented cleaning operation without requiring additional assumptions about diagnostics or line endings.
