# Behavioral comparison

Patch 1 makes `--add-bom` a common option (except for utilities that explicitly
suppress it). `CSVKitUtility.__init__` reaches the common parser, so CSVKitUtility
and CSVCut accept the option under Patch 1, but reject it under Patch 2. Patch 2
adds the option only in In2CSV.add_arguments. With the option absent, these
changes do not affect normal output.

Patch 1's inherited `run` writes BOM_UTF8 to output_file.buffer before main and
outside the warning/exception-handling block. Patch 2 leaves inherited `run`
unchanged and has In2CSV.main write a Unicode BOM to output_file instead. A
normal CSV input passed to In2CSV with --add-bom and an io.StringIO output
therefore fails with AttributeError under Patch 1 and produces BOM-prefixed CSV
under Patch 2. StringIO is the output interface used by the supplied existing
tests. The run test will check the full text output under Patch 2.

The location of insertion also differs: Patch 1 inserts before main, whereas
Patch 2 inserts after In2CSV's initial filetype/names handling and before opening
the conversion input. Early-return and error cases can consequently differ;
these are not needed to distinguish the requested targets.

Planned target coverage:

* CSVKitUtility.run: invoke In2CSV.run with --add-bom, a CSV path, no inference,
  and StringIO. Observe Unicode output (Patch 2) versus missing buffer (Patch 1).
* CSVKitUtility.__init__: construct CSVCut through its inherited public initializer with
  --add-bom and an input path; observe the parsed public args.add_bom flag
  (Patch 1) versus argparse's rejection (Patch 2).
* csvclean.launch_new_instance: use sys.argv with --add-bom and
  --header-normalize-space, a file with padded headers, and a UTF-8 stdout
  TextIOWrapper over BytesIO. Patch 1 emits BOM and normalized CSV; Patch 2
  rejects the option during construction before run.
* csvcut.launch_new_instance: use sys.argv with --add-bom and -c 2 on a two-column
  CSV and the same kind of real buffered stdout. Patch 1 emits BOM and the
  selected column; Patch 2 rejects the option before run.

Only public constructors, public run/entry points, parsed public args, and
observable output are used. sys.argv/stdout are external process interfaces;
no project code is replaced. Each assertion will be checked with difftest.

## First execution and revision

Difftest confirmed the run difference and both launch differences exactly as
above. Direct base-class construction instead raised NotImplementedError in
all versions because subclasses must supply add_arguments. The initializer
test was therefore revised to use the concrete public CSVCut class; it still
exercises CSVKitUtility.__init__ and its common parser without replacing code.

## Final verification

The revised difftest run distinguished all four tests. The initializer and both
launch tests passed under Patch 1 and raised SystemExit(2) under Patch 2. The
In2CSV.run test passed under Patch 2 and raised AttributeError for StringIO's
missing buffer under Patch 1. All asserted parsed values and complete output
strings/bytes were therefore observed in successful patched executions.
Difftest reported no validity warnings.
