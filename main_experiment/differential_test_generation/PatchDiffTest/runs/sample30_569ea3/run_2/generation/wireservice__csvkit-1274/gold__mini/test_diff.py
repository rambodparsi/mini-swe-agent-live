import io
import shutil
import sys
from pathlib import Path

from csvkit.utilities.in2csv import In2CSV
from csvkit.utilities.csvclean import launch_new_instance as launch_clean
from csvkit.utilities.csvcut import launch_new_instance as launch_cut


def test_CSVKitUtility___init___and_run_text_output(tmp_path):
    """Patch 1 supports --add-bom with a constructor-supplied text-only output."""
    source = tmp_path / 'input.csv'
    source.write_text('name,value\nAlice,7\n', encoding='utf-8')
    output = io.StringIO()
    utility = In2CSV(['--add-bom', '--no-inference', str(source)], output)
    utility.run()
    assert output.getvalue() == '\ufeffname,value\nAlice,7\n'


def test_CSVKitUtility_run_exported_sheet_bom(tmp_path):
    """Patch 1 also adds BOMs to workbook sheets written as separate files."""
    source = tmp_path / 'sheets.xlsx'
    shutil.copyfile(Path('examples') / 'sheets.xlsx', source)
    raw = io.BytesIO()
    output = io.TextIOWrapper(raw, encoding='utf-8', newline='')
    utility = In2CSV(['--add-bom', '--write-sheets', '-', str(source)], output)
    utility.run()
    output.flush()
    exported = sorted(tmp_path.glob('*.csv'))
    assert exported
    assert all(path.read_bytes().startswith(b'\xef\xbb\xbf') for path in exported)


def test_csvclean_launch_new_instance_add_bom(tmp_path, monkeypatch):
    """Patch 2 accepts --add-bom in csvclean and prefixes cleaned output."""
    source = tmp_path / 'input.csv'
    source.write_text('name,value\nAlice,7\n', encoding='utf-8')
    raw = io.BytesIO()
    output = io.TextIOWrapper(raw, encoding='utf-8', newline='')
    monkeypatch.setattr(sys, 'stdout', output)
    monkeypatch.setattr(sys, 'argv', ['csvclean', '--add-bom', '--enable-all-checks', str(source)])
    launch_clean()
    output.flush()
    assert raw.getvalue() == b'\xef\xbb\xbfname,value\nAlice,7\n'


def test_csvcut_launch_new_instance_add_bom(tmp_path, monkeypatch):
    """Patch 2 accepts --add-bom in csvcut and prefixes selected-column output."""
    source = tmp_path / 'input.csv'
    source.write_text('name,value\nAlice,7\n', encoding='utf-8')
    raw = io.BytesIO()
    output = io.TextIOWrapper(raw, encoding='utf-8', newline='')
    monkeypatch.setattr(sys, 'stdout', output)
    monkeypatch.setattr(sys, 'argv', ['csvcut', '--add-bom', '-c', 'name', str(source)])
    launch_cut()
    output.flush()
    assert raw.getvalue() == b'\xef\xbb\xbfname\nAlice\n'
