import io
import shutil
import sys

import pytest

from csvkit.utilities.in2csv import In2CSV, launch_new_instance


def test_CSVKitUtility__init__add_bom_help(capsys):
    """Check the differing --add-bom help exposed by the constructor."""
    with pytest.raises(SystemExit) as exc:
        In2CSV(['--help'])
    assert exc.value.code == 0
    text = ' '.join(capsys.readouterr().out.split())
    assert '--add-bom Add a UTF-8 byte order mark (BOM) to the output for Excel compatibility.' in text


def test_CSVKitUtility_run_add_bom_sheet_files(tmp_path):
    """Check whether run adds a BOM to auxiliary Excel sheet CSV files."""
    source = tmp_path / 'sheets.xlsx'
    shutil.copyfile('examples/sheets.xlsx', source)
    utility = In2CSV(
        ['--add-bom', '--write-sheets', '-', str(source)], io.StringIO()
    )
    utility.run()
    assert (tmp_path / 'sheets_1.csv').read_bytes()[:3] == b'\xef\xbb\xbf'


def test_launch_new_instance_add_bom_missing_input(tmp_path, monkeypatch, capsys):
    """Check whether the launcher emits a BOM before Excel input opening fails."""
    monkeypatch.setattr(sys, 'argv', [
        'in2csv', '--add-bom', '-f', 'xlsx', str(tmp_path / 'missing.xlsx')
    ])
    with pytest.raises(FileNotFoundError):
        launch_new_instance()
    assert capsys.readouterr().out == ''
