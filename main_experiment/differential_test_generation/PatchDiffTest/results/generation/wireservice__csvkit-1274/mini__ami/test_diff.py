import codecs
import io
import sys

import openpyxl
import pytest

from csvkit.utilities.in2csv import In2CSV, launch_new_instance


def test_run_add_bom_to_exported_sheet(tmp_path):
    """Patch 1 adds a BOM to exported sheets, whereas Patch 2 does not."""
    source = tmp_path / 'book.xlsx'
    workbook = openpyxl.Workbook()
    workbook.active.append(['label'])
    workbook.active.append(['hello'])
    workbook.save(source)
    workbook.close()

    utility = In2CSV(
        ['--add-bom', '--no-inference', '--write-sheets', '-', str(source)],
        output_file=io.StringIO(),
    )
    utility.run()

    assert (tmp_path / 'book_0.csv').read_bytes().startswith(codecs.BOM_UTF8)


def test_launch_new_instance_open_failure_has_no_output(tmp_path, monkeypatch, capsys):
    """Patch 1 leaves stdout empty on open failure; Patch 2 has written a BOM."""
    missing = tmp_path / 'missing.xlsx'
    monkeypatch.setattr(sys, 'argv', ['in2csv', '--add-bom', '-f', 'xlsx', str(missing)])

    with pytest.raises(FileNotFoundError):
        launch_new_instance()

    assert capsys.readouterr().out == ''
