# Behavioral analysis

Neither patch changes CSVKitUtility directly. Its constructor calls the subclass's
add_arguments, and its run method calls the subclass's main method. The launcher
constructs In2CSV and runs it, so both changes are exposed through those public
entry points.

1. Constructor / argument parser: both patches accept --add-bom with the same
   boolean meaning, but register it at different positions and give it different
   help text. Calling In2CSV(['--help']) exposes the changed description through
   the inherited constructor (and exits normally). Patch 1 describes "Excel
   compatibility"; Patch 2 describes the "beginning of the output".
2. Output timing: Patch 2 writes the main output BOM after format/name validation
   but before opening the input. Patch 1 opens the input and prepares conversion
   options before writing it. A missing input path with an explicit supported
   format and --add-bom should therefore leave an empty output in Patch 1 but a
   BOM in Patch 2, even though both fail to open the input. This is observable
   through run and through launch_new_instance with captured stdout.
3. Excel auxiliary outputs: Patch 1 uses utf-8-sig for files created with
   --write-sheets when --add-bom is set. Patch 2 writes only the main output BOM;
   auxiliary sheet files retain the default encoding. Converting a copied
   examples/sheets.xlsx with --write-sheets and --add-bom should expose this
   difference in the generated files. Test the run entry point this way.

Ordinary successful single-output conversion, conversion without --add-bom,
and --names output do not appear to differ except for help presentation.
All tests will use public entry points and output streams/files, without
replacing project code or inspecting implementation state.

## Observations and final test choices

The differential probes confirmed the help text difference and the auxiliary
sheet BOM difference. For sheets.xlsx, sheets_1.csv begins with EF BB BF in
Patch 1 and with the bytes for "text" in Patch 2.

The proposed missing-CSV example did NOT distinguish the patches: both emitted
a BOM before FileNotFoundError, consistent with deferred CSV input opening.
Using a missing XLSX file with explicit -f xlsx did distinguish them: both
raised FileNotFoundError, but Patch 1 left stdout empty and Patch 2 emitted
U+FEFF. The final launcher test uses this observed Excel case.

The constructor test checks the observed Patch 1 help wording; the run test
checks the observed Patch 1 auxiliary BOM bytes; the launcher test checks the
observed Patch 1 empty stdout on Excel opening failure. The help difference is
a CLI presentation difference, whereas the other two change emitted data.
