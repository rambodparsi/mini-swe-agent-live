import io
import sys

from csvkit.utilities.in2csv import In2CSV
from csvkit.utilities.csvclean import launch_new_instance as launch_csvclean
from csvkit.utilities.csvcut import CSVCut, launch_new_instance as launch_csvcut


def test_run_in2csv_bom_with_text_only_output(tmp_path):
    """Only Patch 2 can emit a BOM to a StringIO conversion output."""
    source = tmp_path / 'input.csv'
    source.write_text('name,count\nAlice,2\n', encoding='utf-8')
    output = io.StringIO()
    utility = In2CSV(['--add-bom', '--no-inference', '-f', 'csv', str(source)], output)
    utility.run()
    assert output.getvalue() == '\ufeffname,count\nAlice,2\n'


def test___init___common_bom_option(tmp_path):
    """Only Patch 1 exposes --add-bom on the common utility parser."""
    source = tmp_path / 'input.csv'
    source.write_text('name\nAlice\n', encoding='utf-8')
    utility = CSVCut(['--add-bom', str(source)], io.StringIO())
    assert utility.args.add_bom is True


def test_csvclean_launch_new_instance_bom_normalized_header(tmp_path, monkeypatch):
    """Only Patch 1 accepts BOM output when launching csvclean."""
    source = tmp_path / 'input.csv'
    source.write_text(' first , second \nAlice,2\n', encoding='utf-8')
    raw = io.BytesIO()
    output = io.TextIOWrapper(raw, encoding='utf-8', newline='')
    monkeypatch.setattr(sys, 'stdout', output)
    monkeypatch.setattr(sys, 'argv', [
        'csvclean', '--add-bom', '--header-normalize-space', str(source),
    ])
    launch_csvclean()
    output.flush()
    assert raw.getvalue() == b'\xef\xbb\xbffirst,second\nAlice,2\n'


def test_csvcut_launch_new_instance_bom_selected_column(tmp_path, monkeypatch):
    """Only Patch 1 accepts BOM output when launching csvcut."""
    source = tmp_path / 'input.csv'
    source.write_text('name,count\nAlice,2\n', encoding='utf-8')
    raw = io.BytesIO()
    output = io.TextIOWrapper(raw, encoding='utf-8', newline='')
    monkeypatch.setattr(sys, 'stdout', output)
    monkeypatch.setattr(sys, 'argv', ['csvcut', '--add-bom', '-c', '2', str(source)])
    launch_csvcut()
    output.flush()
    assert raw.getvalue() == b'\xef\xbb\xbfcount\n2\n'
