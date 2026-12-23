# Behavioral analysis

Patch 1 adds `--add-bom` only to In2CSV. It writes U+FEFF through the text output stream during conversion, and selects utf-8-sig for saved sheets. Patch 2 adds the option to the shared parser (except for explicit opt-outs), and CSVKitUtility.run writes BOM_UTF8 through output_file.buffer before calling main.

## Targets and revealing inputs

- CSVKitUtility.__init__: constructing CSVCut with `--add-bom` and a valid CSV path should succeed under Patch 2, but argparse should reject the option under Patch 1. This exercises the shared constructor through a public concrete utility.
- CSVKitUtility.run: In2CSV with `--add-bom -f csv` and a valid CSV path accepts the option under both patches. With an io.StringIO output stream, Patch 1 can write the Unicode BOM, whereas Patch 2 tries to access a nonexistent buffer and raises AttributeError. This isolates runner behavior from option acceptance.
- csvclean.launch_new_instance: use `--add-bom --enable-all-checks` and a valid CSV path. The entry point constructs its utility and calls run. Patch 1 rejects the option; Patch 2 accepts it and writes a BOM to stdout before cleaned CSV output.
- csvcut.launch_new_instance: use `--add-bom` with a valid CSV path. Patch 2 accepts it and prefixes output with a BOM; Patch 1 rejects it.
- csvformat.launch_new_instance: same valid CSV input and option; common parser and runner produce the same distinction.
- csvgrep.launch_new_instance: supply `-c name -m Alice --add-bom` with a CSV containing Alice. This satisfies filtering requirements; Patch 2 writes BOM-prefixed matching CSV, while Patch 1 rejects the option.
- csvjoin.launch_new_instance: supply two CSV paths and `-c name --add-bom`. This satisfies join requirements; Patch 2 writes BOM-prefixed joined CSV, while Patch 1 rejects the option.
- csvjson.launch_new_instance: use `--add-bom` and a valid CSV path. Patch 2 prefixes even JSON output; Patch 1 rejects the option.
- csvlook.launch_new_instance: use `--add-bom` and a valid CSV path. Patch 2 prefixes the rendered table; Patch 1 rejects the option.
- csvsort.launch_new_instance: use `--add-bom` and a valid CSV path. Patch 2 prefixes sorted CSV; Patch 1 rejects the option.

Entry-point tests will replace only sys.argv and sys.stdout, not project code. Stdout will be a UTF-8 TextIOWrapper over BytesIO, so the binary write in Patch 2 is supported and the resulting bytes are observable. Each test will check one public outcome. Runtime probes and difftest will establish the asserted outcomes before final submission.

## Observed validation

`difftest /work/test_diff.py` confirmed all ten tests distinguish the patches. Constructor and all eight entry-point tests pass on Patch 2 and raise argparse SystemExit(2) on Patch 1. The text-only In2CSV runner test passes on Patch 1 (including the asserted BOM and CSV header) and raises AttributeError on Patch 2 because StringIO has no buffer. The entry-point tests observed UTF-8 BOM bytes in all eight successful Patch 2 outputs. No validity warnings were reported.
