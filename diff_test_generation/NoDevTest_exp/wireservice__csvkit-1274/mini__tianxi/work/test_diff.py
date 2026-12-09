import io
import shutil
from codecs import BOM_UTF8
from contextlib import redirect_stderr
from pathlib import Path

import pytest

from csvkit.cli import CSVKitUtility
from csvkit.utilities.in2csv import In2CSV


@pytest.mark.parametrize('filetype,content,extra', [
    ('csv', 'name,value\nalice,7\n', ['-I', '-y', '0']),
    ('csv', 'name,value\nalice,7\n', []),
    ('json', '[{"name":"alice","value":7}]', []),
    ('ndjson', '{"name":"alice","value":7}\n', []),
])
def test_bom_works_with_text_only_output(tmp_path, filetype, content, extra):
    source = tmp_path / ('input.' + filetype)
    source.write_text(content, encoding='utf-8')
    output = io.StringIO()
    utility = In2CSV(['--add-bom', '-f', filetype, str(source)] + extra,
                     output_file=output)
    error = None
    try:
        utility.run()
    except Exception as exc:
        error = exc
    assert error is None
    assert output.getvalue().startswith('\ufeffname,value\n')
    assert output.getvalue().count('\ufeff') == 1


def test_sheet_names_do_not_get_csv_bom():
    binary = io.BytesIO()
    output = io.TextIOWrapper(binary, encoding='utf-8')
    source = Path('examples/sheets.xlsx')
    utility = In2CSV(['--add-bom', '--names', str(source)], output_file=output)
    expected = ''.join(name + '\n' for name in utility.sheet_names(str(source), 'xlsx'))
    utility.run()
    output.flush()
    assert binary.getvalue() == expected.encode('utf-8')


@pytest.mark.parametrize('args', [[], ['-f', 'csv', '--names']])
def test_validation_failure_does_not_emit_bom(args):
    binary = io.BytesIO()
    output = io.TextIOWrapper(binary, encoding='utf-8')
    utility = In2CSV(['--add-bom'] + args, output_file=output)
    error = None
    try:
        with redirect_stderr(io.StringIO()):
            utility.run()
    except (SystemExit, ValueError) as exc:
        error = exc
    assert error is not None
    output.flush()
    assert binary.getvalue() == b''


@pytest.mark.parametrize('extension', ['xls', 'xlsx'])
@pytest.mark.parametrize('use_names', [False, True])
def test_each_exported_sheet_gets_bom(tmp_path, extension, use_names):
    source = tmp_path / ('sheets.' + extension)
    shutil.copyfile(Path('examples') / source.name, source)
    binary = io.BytesIO()
    output = io.TextIOWrapper(binary, encoding='utf-8')
    args = ['--add-bom', '--write-sheets', '-', str(source)]
    if use_names:
        args.append('--use-sheet-names')
    utility = In2CSV(args, output_file=output)
    utility.run()
    exports = sorted(tmp_path.glob('sheets_*.csv'))
    assert exports
    for exported in exports:
        contents = exported.read_bytes()
        assert contents.startswith(BOM_UTF8)
        assert not contents.startswith(BOM_UTF8 * 2)


def test_bom_is_written_through_selected_text_encoding(tmp_path):
    source = tmp_path / 'input.csv'
    source.write_text('name\nalice\n', encoding='utf-8')
    binary = io.BytesIO()
    output = io.TextIOWrapper(binary, encoding='utf-16-le')
    utility = In2CSV(['--add-bom', '-I', '-y', '0', str(source)], output_file=output)
    utility.run()
    output.flush()
    assert binary.getvalue() == '\ufeffname\nalice\n'.encode('utf-16-le')


def test_common_parser_does_not_offer_in2csv_specific_flag():
    utility = CSVKitUtility.__new__(CSVKitUtility)
    utility._init_common_parser()
    options = {option for action in utility.argparser._actions for option in action.option_strings}
    assert '--add-bom' not in options
