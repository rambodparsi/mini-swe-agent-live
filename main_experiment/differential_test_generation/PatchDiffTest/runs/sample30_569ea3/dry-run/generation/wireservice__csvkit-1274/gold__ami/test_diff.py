import io
import sys

from csvkit.utilities.csvclean import launch_new_instance as launch_clean
from csvkit.utilities.csvcut import CSVCut, launch_new_instance as launch_cut
from csvkit.utilities.in2csv import In2CSV


def test_run_in2csv_bom_to_text_stream(tmp_path):
    """Only Patch 2 can write the BOM to a text-only output stream."""
    source = tmp_path / 'input.csv'
    source.write_text('name,value\nalice,7\n', encoding='utf-8')
    output = io.StringIO()
    utility = In2CSV(['--add-bom', '--no-inference', '-f', 'csv', str(source)], output)
    utility.run()
    assert output.getvalue() == '\ufeffname,value\nalice,7\n'


def test_init_common_parser_advertises_bom():
    """Only Patch 1 advertises the common BOM option on CSVCut construction."""
    utility = CSVCut([], io.StringIO())
    assert '--add-bom' in utility.argparser.format_help()


def test_csvclean_launch_new_instance_bom_normalized_header(tmp_path, monkeypatch):
    """Only Patch 1 accepts BOM output while csvclean normalizes headers."""
    source = tmp_path / 'input.csv'
    source.write_text(' name ,value\nalice,7\n', encoding='utf-8')
    binary = io.BytesIO()
    output = io.TextIOWrapper(binary, encoding='utf-8', newline='')
    monkeypatch.setattr(sys, 'stdout', output)
    monkeypatch.setattr(sys, 'argv', ['csvclean', '--add-bom', '--header-normalize-space', str(source)])
    launch_clean()
    output.flush()
    assert binary.getvalue().startswith(b'\xef\xbb\xbf')


def test_csvcut_launch_new_instance_bom_selected_column(tmp_path, monkeypatch):
    """Only Patch 1 emits BOM-prefixed selected CSV through the csvcut entry point."""
    source = tmp_path / 'input.csv'
    source.write_text('name,value\nalice,7\n', encoding='utf-8')
    binary = io.BytesIO()
    output = io.TextIOWrapper(binary, encoding='utf-8', newline='')
    monkeypatch.setattr(sys, 'stdout', output)
    monkeypatch.setattr(sys, 'argv', ['csvcut', '--add-bom', '-c', 'name', str(source)])
    launch_cut()
    output.flush()
    assert binary.getvalue() == b'\xef\xbb\xbfname\nalice\n'
