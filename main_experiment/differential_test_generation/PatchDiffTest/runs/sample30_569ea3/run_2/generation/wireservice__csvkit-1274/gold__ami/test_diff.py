import io
import sys

from csvkit.utilities.in2csv import In2CSV
from csvkit.utilities.csvclean import launch_new_instance as clean_launch
from csvkit.utilities.csvcut import CSVCut, launch_new_instance as cut_launch


def test_CSVKitUtility__init__registers_common_bom_option():
    """Only Patch 1 advertises the BOM option in the shared utility parser."""
    utility = CSVCut([], io.StringIO())
    assert '--add-bom' in utility.argparser.format_help()


def test_CSVKitUtility_run_bom_to_text_only_output(tmp_path):
    """Only Patch 2 can write In2CSV's BOM to a text stream without a buffer."""
    source = tmp_path / 'input.csv'
    source.write_text('name,value\nAlice,7\n', encoding='utf-8')
    output = io.StringIO()
    utility = In2CSV(['--add-bom', '--no-inference', str(source)], output)
    utility.run()
    assert output.getvalue() == '\ufeffname,value\nAlice,7\n'


def test_csvclean_launch_new_instance_bom_cleaned_csv(tmp_path, monkeypatch):
    """Only Patch 1 accepts BOM output for csvclean's header normalization."""
    source = tmp_path / 'input.csv'
    source.write_text('  name  , value \nAlice,7\n', encoding='utf-8')
    raw = io.BytesIO()
    output = io.TextIOWrapper(raw, encoding='utf-8', newline='')
    monkeypatch.setattr(sys, 'stdout', output)
    monkeypatch.setattr(sys, 'argv', [
        'csvclean', '--add-bom', '--header-normalize-space', str(source),
    ])
    clean_launch()
    output.flush()
    assert raw.getvalue() == b'\xef\xbb\xbfname,value\nAlice,7\n'


def test_csvcut_launch_new_instance_bom_column_name_report(tmp_path, monkeypatch):
    """Only Patch 1 adds a BOM even to csvcut's non-CSV column-name report."""
    source = tmp_path / 'input.csv'
    source.write_text('name,value\nAlice,7\n', encoding='utf-8')
    raw = io.BytesIO()
    output = io.TextIOWrapper(raw, encoding='utf-8', newline='')
    monkeypatch.setattr(sys, 'stdout', output)
    monkeypatch.setattr(sys, 'argv', ['csvcut', '--add-bom', '--names', str(source)])
    cut_launch()
    output.flush()
    assert raw.getvalue() == b'\xef\xbb\xbf  1: name\n  2: value\n'
