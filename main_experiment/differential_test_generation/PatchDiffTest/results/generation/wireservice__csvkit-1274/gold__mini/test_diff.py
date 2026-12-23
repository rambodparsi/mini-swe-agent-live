"""Public-interface tests distinguishing the scopes of BOM support."""
import importlib
import io
import sys

import pytest

from csvkit.utilities.csvcut import CSVCut
from csvkit.utilities.in2csv import In2CSV


@pytest.fixture
def csv_path(tmp_path):
    path = tmp_path / 'input.csv'
    path.write_text('name,value\nAlice,2\nBob,1\n', encoding='utf-8')
    return str(path)


def launch_output(monkeypatch, utility, args):
    module = importlib.import_module('csvkit.utilities.' + utility)
    raw = io.BytesIO()
    with io.TextIOWrapper(raw, encoding='utf-8', newline='') as stdout:
        monkeypatch.setattr(sys, 'argv', [utility] + args)
        monkeypatch.setattr(sys, 'stdout', stdout)
        module.launch_new_instance()
        stdout.flush()
        return raw.getvalue()


def test_CSVKitUtility__init__accepts_common_add_bom(csv_path):
    """Only Patch 2 accepts the BOM option in the shared constructor for CSVCut."""
    utility = CSVCut(['--add-bom', csv_path], output_file=io.StringIO())
    assert utility.args.add_bom is True


def test_CSVKitUtility_run_supports_text_only_bom_output(csv_path):
    """Only Patch 1 can emit In2CSV's BOM through a text-only output stream."""
    output = io.StringIO()
    utility = In2CSV(['--add-bom', '-f', 'csv', csv_path], output_file=output)
    utility.run()
    assert output.getvalue().startswith('\ufeffname,value')


def test_csvclean_launch_new_instance_add_bom(monkeypatch, csv_path):
    """Only Patch 2 accepts the common BOM flag and prefixes cleaned output."""
    result = launch_output(monkeypatch, 'csvclean', ['--add-bom', '--enable-all-checks', csv_path])
    assert result.startswith(b'\xef\xbb\xbf')


def test_csvcut_launch_new_instance_add_bom(monkeypatch, csv_path):
    """Only Patch 2 accepts the common BOM flag and prefixes cut output."""
    result = launch_output(monkeypatch, 'csvcut', ['--add-bom', csv_path])
    assert result.startswith(b'\xef\xbb\xbf')


def test_csvformat_launch_new_instance_add_bom(monkeypatch, csv_path):
    """Only Patch 2 accepts the common BOM flag and prefixes formatted output."""
    result = launch_output(monkeypatch, 'csvformat', ['--add-bom', csv_path])
    assert result.startswith(b'\xef\xbb\xbf')


def test_csvgrep_launch_new_instance_add_bom(monkeypatch, csv_path):
    """Only Patch 2 accepts the common BOM flag and prefixes filtered output."""
    result = launch_output(monkeypatch, 'csvgrep', ['--add-bom', '-c', 'name', '-m', 'Alice', csv_path])
    assert result.startswith(b'\xef\xbb\xbf')


def test_csvjoin_launch_new_instance_add_bom(monkeypatch, csv_path, tmp_path):
    """Only Patch 2 accepts the common BOM flag and prefixes joined output."""
    other = tmp_path / 'other.csv'
    other.write_text('name,extra\nAlice,x\nBob,y\n', encoding='utf-8')
    result = launch_output(monkeypatch, 'csvjoin', ['--add-bom', '-c', 'name', csv_path, str(other)])
    assert result.startswith(b'\xef\xbb\xbf')


def test_csvjson_launch_new_instance_add_bom(monkeypatch, csv_path):
    """Only Patch 2 accepts the common BOM flag and prefixes JSON output."""
    result = launch_output(monkeypatch, 'csvjson', ['--add-bom', csv_path])
    assert result.startswith(b'\xef\xbb\xbf')


def test_csvlook_launch_new_instance_add_bom(monkeypatch, csv_path):
    """Only Patch 2 accepts the common BOM flag and prefixes table output."""
    result = launch_output(monkeypatch, 'csvlook', ['--add-bom', csv_path])
    assert result.startswith(b'\xef\xbb\xbf')


def test_csvsort_launch_new_instance_add_bom(monkeypatch, csv_path):
    """Only Patch 2 accepts the common BOM flag and prefixes sorted output."""
    result = launch_output(monkeypatch, 'csvsort', ['--add-bom', csv_path])
    assert result.startswith(b'\xef\xbb\xbf')
