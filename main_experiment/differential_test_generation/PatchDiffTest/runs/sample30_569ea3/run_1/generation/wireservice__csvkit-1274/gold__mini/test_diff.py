import io
import sys

from openpyxl import Workbook

from csvkit.utilities.in2csv import In2CSV
from csvkit.utilities.csvclean import launch_new_instance as launch_csvclean
from csvkit.utilities.csvcut import launch_new_instance as launch_csvcut


def test_run_add_bom_with_text_only_output(tmp_path):
    """Patch 1 supports BOM conversion to StringIO; Patch 2 requires .buffer."""
    source = tmp_path / 'input.csv'
    source.write_text('name,value\nAda,7\n', encoding='utf-8')
    output = io.StringIO()
    utility = In2CSV(['--add-bom', '--no-inference', str(source)], output)

    utility.run()

    assert output.getvalue() == '\ufeffname,value\nAda,7\n'


def test_run_add_bom_on_exported_worksheets(tmp_path, monkeypatch):
    """Patch 1 prefixes worksheet files too; Patch 2 only prefixes stdout."""
    monkeypatch.chdir(tmp_path)
    book = Workbook()
    book.active.title = 'Alpha'
    book.active.append(['name'])
    book.active.append(['Ada'])
    second = book.create_sheet('Beta')
    second.append(['name'])
    second.append(['Grace'])
    book.save('book.xlsx')
    book.close()
    raw = io.BytesIO()
    output = io.TextIOWrapper(raw, encoding='utf-8', newline='')
    utility = In2CSV(
        ['--add-bom', '--write-sheets', '-', 'book.xlsx'], output
    )

    utility.run()
    output.flush()

    exported = sorted(path.read_bytes() for path in tmp_path.glob('*.csv'))
    assert exported == [b'\xef\xbb\xbfname\nAda\n', b'\xef\xbb\xbfname\nGrace\n']


def test_csvclean_launch_new_instance_add_bom(tmp_path, monkeypatch):
    """Only Patch 2's csvclean launcher accepts --add-bom and emits it."""
    source = tmp_path / 'input.csv'
    source.write_text('name,value\nAda,7\n', encoding='utf-8')
    raw = io.BytesIO()
    output = io.TextIOWrapper(raw, encoding='utf-8', newline='')
    monkeypatch.setattr(sys, 'stdout', output)
    monkeypatch.setattr(sys, 'argv', [
        'csvclean', '--add-bom', '--length-mismatch', str(source)
    ])

    launch_csvclean()
    output.flush()

    assert raw.getvalue() == b'\xef\xbb\xbfname,value\nAda,7\n'


def test_csvcut_launch_new_instance_add_bom(tmp_path, monkeypatch):
    """Only Patch 2's csvcut launcher accepts BOM output while selecting a column."""
    source = tmp_path / 'input.csv'
    source.write_text('name,value\nAda,7\n', encoding='utf-8')
    raw = io.BytesIO()
    output = io.TextIOWrapper(raw, encoding='utf-8', newline='')
    monkeypatch.setattr(sys, 'stdout', output)
    monkeypatch.setattr(sys, 'argv', [
        'csvcut', '--add-bom', '-c', 'name', str(source)
    ])

    launch_csvcut()
    output.flush()

    assert raw.getvalue() == b'\xef\xbb\xbfname\nAda\n'
