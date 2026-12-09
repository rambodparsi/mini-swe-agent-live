import io
import shutil
from pathlib import Path

import pytest

from csvkit.utilities.in2csv import In2CSV


@pytest.mark.parametrize('extension', ['xls', 'xlsx'])
@pytest.mark.parametrize('use_names', [False, True])
@pytest.mark.parametrize('selection', ['-', '0'])
def test_exported_sheets_include_bom(tmp_path, extension, use_names, selection):
    source = Path(__file__).resolve().parents[1] / 'examples' / ('sheets.' + extension)
    workbook = tmp_path / ('book.' + extension)
    shutil.copyfile(source, workbook)
    output = io.StringIO()
    args = ['--add-bom', '--write-sheets', selection, str(workbook)]
    if use_names:
        args.append('--use-sheet-names')
    In2CSV(args, output_file=output).run()
    assert output.getvalue().startswith('\ufeff')
    exported = list(tmp_path.glob('book_*.csv'))
    assert exported
    for path in exported:
        content = path.read_bytes()
        assert content.startswith(b'\xef\xbb\xbf')
        assert not content.startswith(b'\xef\xbb\xbf' * 2)


@pytest.mark.parametrize('extension', ['xls', 'xlsx'])
def test_missing_excel_file_does_not_emit_bom(tmp_path, extension):
    output = io.StringIO()
    utility = In2CSV(['--add-bom', str(tmp_path / ('missing.' + extension))], output_file=output)
    with pytest.raises(FileNotFoundError):
        utility.run()
    assert output.getvalue() == ''


def test_missing_fixed_schema_does_not_emit_bom(tmp_path):
    source = tmp_path / 'fixed.txt'
    source.write_text('abc123\n', encoding='utf-8')
    output = io.StringIO()
    utility = In2CSV(['--add-bom', '-f', 'fixed', str(source)], output_file=output)
    with pytest.raises(ValueError, match='schema must not be null'):
        utility.run()
    assert output.getvalue() == ''
