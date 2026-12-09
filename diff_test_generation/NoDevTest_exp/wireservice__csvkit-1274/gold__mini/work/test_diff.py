import codecs
import io

import openpyxl
import pytest

from csvkit.cli import CSVKitUtility
from csvkit.utilities.in2csv import In2CSV


def test_bom_is_not_a_common_parser_option():
    utility = CSVKitUtility.__new__(CSVKitUtility)
    utility._init_common_parser()
    assert '--add-bom' not in utility.argparser._option_string_actions


@pytest.mark.parametrize('filetype,content,extra', [
    ('csv', 'name\nalice\n', ['-I', '-y', '0']),
    ('json', '[{"name": "alice"}]', []),
    ('ndjson', '{"name": "alice"}\n', []),
])
def test_bom_supports_text_only_output(tmp_path, filetype, content, extra):
    source = tmp_path / ('input.' + filetype)
    source.write_text(content, encoding='utf-8')
    output = io.StringIO()
    utility = In2CSV(['--add-bom', '-f', filetype, str(source)] + extra,
                     output_file=output)
    error = None
    try:
        utility.run()
    except AttributeError as exc:
        error = exc
    assert error is None, 'BOM output must not require a binary .buffer attribute'
    assert output.getvalue().splitlines() == ['\ufeffname', 'alice']


def test_bom_obeys_output_text_encoding(tmp_path):
    source = tmp_path / 'input.csv'
    source.write_text('name\nalice\n', encoding='utf-8')
    raw = io.BytesIO()
    output = io.TextIOWrapper(raw, encoding='utf-16-le', newline='')
    utility = In2CSV(['--add-bom', '-f', 'csv', '-I', '-y', '0', str(source)],
                     output_file=output)
    utility.run()
    output.flush()
    assert raw.getvalue() == '\ufeffname\nalice\n'.encode('utf-16-le')


def make_workbook(path):
    workbook = openpyxl.Workbook()
    workbook.active.title = 'data'
    workbook.active.append(['name'])
    workbook.active.append(['alice'])
    workbook.save(path)
    workbook.close()


def test_sheet_names_do_not_get_a_bom(tmp_path):
    source = tmp_path / 'input.xlsx'
    make_workbook(source)
    raw = io.BytesIO()
    output = io.TextIOWrapper(raw, encoding='utf-8', newline='')
    In2CSV(['--add-bom', '--names', str(source)], output_file=output).run()
    output.flush()
    assert raw.getvalue() == b'data\n'


def test_invalid_format_does_not_emit_a_bom(tmp_path):
    raw = io.BytesIO()
    output = io.TextIOWrapper(raw, encoding='utf-8')
    utility = In2CSV(['--add-bom', str(tmp_path / 'input.unknown')], output_file=output)
    with pytest.raises(SystemExit) as exc:
        utility.run()
    assert exc.value.code == 2
    output.flush()
    assert raw.getvalue() == b''


@pytest.mark.parametrize('use_names', [False, True])
def test_exported_sheet_files_have_boms(tmp_path, use_names):
    source = tmp_path / 'input.xlsx'
    make_workbook(source)
    raw = io.BytesIO()
    output = io.TextIOWrapper(raw, encoding='utf-8', newline='')
    args = ['--add-bom', '--write-sheets', '-', str(source)]
    if use_names:
        args.append('--use-sheet-names')
    In2CSV(args, output_file=output).run()
    output.flush()
    exported = tmp_path / ('input_data.csv' if use_names else 'input_0.csv')
    assert exported.exists()
    assert exported.read_bytes().startswith(codecs.BOM_UTF8)
    assert exported.read_bytes().decode('utf-8-sig').splitlines() == ['name', 'alice']
