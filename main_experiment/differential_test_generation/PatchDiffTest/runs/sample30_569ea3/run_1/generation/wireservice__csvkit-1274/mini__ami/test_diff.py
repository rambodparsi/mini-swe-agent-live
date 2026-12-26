import io
import shutil
import sys

import pytest
from babel.core import UnknownLocaleError

from csvkit.utilities.in2csv import In2CSV, launch_new_instance


def test_init_add_bom_help(capsys):
    """Constructor help exposes Patch 1's distinct --add-bom description."""
    with pytest.raises(SystemExit) as exc:
        In2CSV(['--help'])
    captured = capsys.readouterr()
    assert exc.value.code == 0
    assert 'Excel compatibility.' in ' '.join(captured.out.split())


def test_run_saved_sheet_bom(tmp_path):
    """Saved Excel sheets receive a BOM only in Patch 1."""
    workbook = tmp_path / 'sheets.xls'
    shutil.copyfile('examples/sheets.xls', workbook)
    output = io.StringIO()
    utility = In2CSV(['--add-bom', '--write-sheets', '-', str(workbook)], output)
    utility.run()
    assert (tmp_path / 'sheets_0.csv').read_bytes().startswith(b'\xef\xbb\xbf')


def test_launch_new_instance_invalid_locale_bom(tmp_path, monkeypatch, capsys):
    """Invalid locale setup leaves stdout empty only in Patch 1."""
    input_path = tmp_path / 'data.csv'
    input_path.write_bytes(b'value\n123\n')
    monkeypatch.setattr(sys, 'argv', [
        'in2csv', '--add-bom', '--locale', 'xx_YY', str(input_path),
    ])
    with pytest.raises(UnknownLocaleError, match='unknown locale'):
        launch_new_instance()
    assert capsys.readouterr().out == ''
