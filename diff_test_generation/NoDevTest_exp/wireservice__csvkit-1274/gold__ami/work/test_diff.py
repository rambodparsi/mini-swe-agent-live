"""Regression tests for the scope, stream support, and timing of --add-bom."""
import io

import pytest

from csvkit.cli import CSVKitUtility
from csvkit.utilities.in2csv import In2CSV


def invoke(call):
    """Return exceptions so behavioral differences are reported by assertions."""
    try:
        call()
    except (Exception, SystemExit) as exc:
        return exc
    return None


@pytest.mark.parametrize('filetype,contents,options', [
    ('csv', 'name,count\nAlice,2\n', ['-I', '-y', '0']),
    ('csv', 'name,count\nAlice,2\n', []),
    ('json', '[{"name": "Alice", "count": 2}]', []),
    ('ndjson', '{"name": "Alice", "count": 2}\n', []),
])
def test_bom_supports_text_only_output(tmp_path, filetype, contents, options):
    source = tmp_path / ('input.' + filetype)
    source.write_text(contents, encoding='utf-8')
    output = io.StringIO()
    utility = In2CSV(['--add-bom', '-f', filetype, str(source)] + options,
                     output_file=output)
    error = invoke(utility.run)
    assert error is None
    assert output.getvalue().replace('\r\n', '\n') == '\ufeffname,count\nAlice,2\n'


def test_sheet_names_are_not_csv_and_get_no_bom(monkeypatch):
    raw = io.BytesIO()
    output = io.TextIOWrapper(raw, encoding='utf-8')
    utility = In2CSV(['--add-bom', '-f', 'xlsx', '--names', 'unused.xlsx'],
                     output_file=output)
    monkeypatch.setattr(utility, 'sheet_names', lambda *args: ['First', 'Second'])
    assert invoke(utility.run) is None
    output.flush()
    assert raw.getvalue() == b'First\nSecond\n'


@pytest.mark.parametrize('args', [
    ['--add-bom'],
    ['--add-bom', '-f', 'csv', '--names', 'unused.csv'],
    ['--add-bom', 'input.unknown'],
])
def test_validation_error_does_not_write_bom(args):
    raw = io.BytesIO()
    output = io.TextIOWrapper(raw, encoding='utf-8')
    utility = In2CSV(args, output_file=output)
    error = invoke(utility.run)
    assert isinstance(error, SystemExit)
    assert error.code == 2
    output.flush()
    assert raw.getvalue() == b''


def test_bom_is_written_by_main_itself(tmp_path):
    source = tmp_path / 'input.csv'
    source.write_text('name\nAlice\n', encoding='utf-8')
    output = io.StringIO()
    utility = In2CSV(['--add-bom', '-f', 'csv', '-I', '-y', '0', str(source)],
                     output_file=output)
    assert invoke(utility.main) is None
    assert output.getvalue().replace('\r\n', '\n') == '\ufeffname\nAlice\n'


def test_common_parser_does_not_advertise_in2csv_specific_option():
    utility = CSVKitUtility.__new__(CSVKitUtility)
    utility._init_common_parser()
    assert '--add-bom' not in utility.argparser.format_help()
