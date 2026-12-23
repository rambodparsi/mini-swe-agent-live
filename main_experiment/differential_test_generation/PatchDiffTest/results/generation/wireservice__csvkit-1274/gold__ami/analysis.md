# Behavioral differences

Patch 1 adds `--add-bom` to the common parser (except utilities explicitly opting out), and CSVKitUtility.run writes UTF-8 BOM bytes to output_file.buffer before main. Patch 2 adds the option and text BOM output only to In2CSV. These differ both in accepted arguments and in supported output stream interfaces.

## Target inputs

- CSVKitUtility.__init__: construct CSVCut with `--add-bom` and a valid CSV path. Its inherited public constructor accepts this in Patch 1; Patch 2 rejects it with argparse SystemExit(2).
- CSVKitUtility.run: construct In2CSV with `--add-bom`, `-f csv`, a CSV path, and io.StringIO output. Both patches accept the arguments. Patch 1 requires output.buffer and raises AttributeError; Patch 2 writes a text BOM followed by converted CSV successfully.
- csvclean.launch_new_instance: invoke with `--add-bom`, `--length-mismatch`, and a valid CSV path. Patch 1 accepts and emits BOM before cleaned CSV output; Patch 2 rejects the option.
- csvcut.launch_new_instance: invoke with `--add-bom` and a CSV path. Patch 1 emits BOM-prefixed CSV; Patch 2 rejects the option.
- csvformat.launch_new_instance: same input; Patch 1 emits BOM-prefixed formatted CSV; Patch 2 rejects the option.
- csvgrep.launch_new_instance: invoke with `--add-bom -c name -m Alice` and a CSV path. Patch 1 emits BOM-prefixed matching CSV; Patch 2 rejects the option.
- csvjoin.launch_new_instance: invoke with `--add-bom -c name` and two CSV paths. Patch 1 emits BOM-prefixed joined CSV; Patch 2 rejects the option.
- csvjson.launch_new_instance: invoke with `--add-bom` and a CSV path. Patch 1 prefixes JSON output with BOM; Patch 2 rejects the option.
- csvlook.launch_new_instance: invoke with `--add-bom` and a CSV path. Patch 1 prefixes table output with BOM; Patch 2 rejects the option.
- csvsort.launch_new_instance: invoke with `--add-bom -c name` and a CSV path. Patch 1 emits BOM-prefixed sorted CSV; Patch 2 rejects the option.

Each launcher constructs its utility using argv and calls the inherited run. Tests use real temporary CSV files and a real TextIOWrapper over BytesIO as stdout so both binary BOM output and normal text writes are supported. No project implementation is replaced or inspected.

Assertions below will be checked against difftest observations and revised if necessary.

## Observed validation

Difftest confirmed all ten tests distinguish the patches. The constructor and eight launcher tests pass on Patch 1 and raise SystemExit(2) on Patch 2. The run test passes on Patch 2, producing the asserted text BOM and CSV header, and raises AttributeError on Patch 1 because StringIO has no buffer. The initial csvclean dry-run input was rejected by both patches; public CLI help showed --length-mismatch is supported, and the corrected test passes on Patch 1. No project source inspection or project code replacement was used.
