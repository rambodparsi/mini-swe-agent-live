import argparse
import io
from codecs import BOM_UTF8

import pytest

from csvkit.cli import CSVKitUtility
from csvkit.utilities.in2csv import In2CSV


@pytest.mark.parametrize('filetype,content,options', [
    ('csv', 'name\nAlice\n', ['-I', '-y', '0']),
    ('json', '[{"name": "Alice"}]', []),
])
def test_bom_supports_text_only_output(tmp_path, filetype, content, options):
    source = tmp_path / ('input.' + filetype)
    source.write_text(content, encoding='utf-8')
    output = io.StringIO()
    utility = In2CSV(['--add-bom', '-f', filetype, str(source)] + options,
                     output_file=output)
    utility.run()
    assert output.getvalue().splitlines() == ['\ufeffname', 'Alice']


def test_sheet_names_do_not_get_bom(monkeypatch):
    raw = io.BytesIO()
    output = io.TextIOWrapper(raw, encoding='utf-8')
    utility = In2CSV(['--add-bom', '-f', 'xlsx', '--names', 'unused.xlsx'],
                     output_file=output)
    monkeypatch.setattr(utility, 'sheet_names', lambda *args: ['First', 'Second'])
    utility.run()
    output.flush()
    assert raw.getvalue() == b'First\nSecond\n'


def test_invalid_format_does_not_write_bom():
    raw = io.BytesIO()
    output = io.TextIOWrapper(raw, encoding='utf-8')
    utility = In2CSV(['--add-bom', 'unknown.extension'], output_file=output)
    with pytest.raises(SystemExit) as exc:
        utility.run()
    assert exc.value.code == 2
    output.flush()
    assert raw.getvalue() == b''


def test_bom_is_encoded_using_output_encoding(tmp_path):
    source = tmp_path / 'input.csv'
    source.write_text('name\nAlice\n', encoding='utf-8')
    raw = io.BytesIO()
    output = io.TextIOWrapper(raw, encoding='utf-16-le')
    utility = In2CSV(['--add-bom', '-f', 'csv', '-I', '-y', '0', str(source)],
                     output_file=output)
    utility.run()
    output.flush()
    data = raw.getvalue()
    assert not data.startswith(BOM_UTF8)
    assert data.decode('utf-16-le').splitlines() == ['\ufeffname', 'Alice']


def test_add_bom_is_not_a_common_parser_option():
    utility = CSVKitUtility.__new__(CSVKitUtility)
    utility._init_common_parser()
    _, unknown = utility.argparser.parse_known_args(['--add-bom'])
    assert unknown == ['--add-bom']


def test_base_run_does_not_inject_bom():
    utility = CSVKitUtility.__new__(CSVKitUtility)
    utility.override_flags = ['f']
    utility.args = argparse.Namespace(add_bom=True)
    raw = io.BytesIO()
    output = io.TextIOWrapper(raw, encoding='utf-8')
    utility.output_file = output
    utility.main = lambda: output.write('result\n')
    utility.run()
    output.flush()
    assert raw.getvalue() == b'result\n'
