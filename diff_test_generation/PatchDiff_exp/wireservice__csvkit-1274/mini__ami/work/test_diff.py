"""Regression tests expecting Patch 1's BOM behavior.

In2CSV inherits CSVKitUtility.__init__, which calls its add_arguments method.
Both patches accept the flag, but place it differently in constructor-generated
help. Runtime tests also exercise the configuration produced by that initializer:
Patch 1 delays the output BOM until input setup succeeds and applies the flag to
sheet exports; Patch 2 emits the BOM earlier and ignores it for sheet files.
"""
import io

import openpyxl
import pytest

from csvkit.cli import CSVKitUtility
from csvkit.utilities.in2csv import In2CSV


def test_constructor_help_lists_bom_before_format(capsys):
    # --help is handled inside CSVKitUtility.__init__, before it returns.
    assert In2CSV.__init__ is CSVKitUtility.__init__
    with pytest.raises(SystemExit) as exc:
        In2CSV(['--help'])
    assert exc.value.code == 0
    help_text = capsys.readouterr().out
    # Inspect the options section rather than the wrapped usage synopsis.
    assert help_text.index('  --add-bom') < help_text.index('  -f ')


def test_missing_fixed_schema_does_not_write_bom(tmp_path):
    source = tmp_path / 'source.txt'
    source.write_text('abcdef\n', encoding='utf-8')
    output = io.StringIO()
    utility = In2CSV(['--add-bom', '-f', 'fixed', str(source)], output)
    try:
        with pytest.raises(ValueError, match='schema must not be null'):
            utility.main()
        assert output.getvalue() == ''
    finally:
        utility.input_file.close()


@pytest.mark.parametrize('selection', ['-', 'First,Second'])
@pytest.mark.parametrize('use_names', [False, True])
def test_constructor_bom_flag_applies_to_exported_sheets(tmp_path, selection, use_names):
    source = tmp_path / 'book.xlsx'
    workbook = openpyxl.Workbook()
    first = workbook.active
    first.title = 'First'
    first.append(['label'])
    first.append(['alpha'])
    second = workbook.create_sheet('Second')
    second.append(['label'])
    second.append(['beta'])
    workbook.save(source)
    workbook.close()

    output = io.StringIO()
    args = ['--add-bom', '--write-sheets', selection, str(source)]
    if use_names:
        args.append('--use-sheet-names')
    utility = In2CSV(args, output)
    assert utility.args.add_bom is True
    utility.run()

    assert output.getvalue().startswith('\ufefflabel')
    for index, (sheet, value) in enumerate([('First', 'alpha'), ('Second', 'beta')]):
        suffix = sheet if use_names else str(index)
        data = (tmp_path / ('book_' + suffix + '.csv')).read_bytes()
        # Patch 2's plain open(..., 'w') omits this BOM.
        assert data.startswith(b'\xef\xbb\xbf')
        assert data.count(b'\xef\xbb\xbf') == 1
        assert data.decode('utf-8-sig').splitlines() == ['label', value]
