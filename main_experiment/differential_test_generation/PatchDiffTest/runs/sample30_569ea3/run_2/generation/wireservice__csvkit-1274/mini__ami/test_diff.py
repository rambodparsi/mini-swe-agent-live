import shutil
import sys
from pathlib import Path

import pytest

from csvkit.utilities.in2csv import In2CSV, launch_new_instance


def test_init_add_bom_help(capsys):
    """Patch 1 describes Excel compatibility in the constructor's public help."""
    with pytest.raises(SystemExit) as error:
        In2CSV(['--help'])
    assert error.value.code == 0
    help_text = ' '.join(capsys.readouterr().out.split())
    assert 'output for Excel compatibility.' in help_text


def test_launch_new_instance_run_saved_sheets_bom(tmp_path, monkeypatch):
    """Only Patch 1 writes a UTF-8 BOM to separately saved Excel sheet CSVs."""
    source = Path('examples/sheets.xlsx').resolve()
    workbook = tmp_path / 'book.xlsx'
    shutil.copyfile(source, workbook)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, 'argv', [
        'in2csv', '--add-bom', '--write-sheets', '-', str(workbook),
    ])
    launch_new_instance()
    saved_sheets = sorted(tmp_path.glob('*.csv'))
    assert saved_sheets
    assert all(path.read_bytes().startswith(b'\xef\xbb\xbf') for path in saved_sheets)
