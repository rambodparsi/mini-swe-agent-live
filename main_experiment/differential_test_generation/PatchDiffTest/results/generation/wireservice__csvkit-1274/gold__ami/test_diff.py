import importlib
import io
import sys

import pytest

from csvkit.utilities.csvcut import CSVCut
from csvkit.utilities.in2csv import In2CSV


@pytest.fixture
def csv_path(tmp_path):
    path = tmp_path / 'input.csv'
    path.write_text('name,value\nAlice,1\n', encoding='utf-8')
    return str(path)


def test_CSVKitUtility__init__accepts_add_bom(csv_path):
    """The inherited __init__ accepts --add-bom outside in2csv only in Patch 1."""
    utility = CSVCut(['--add-bom', csv_path], io.StringIO())
    assert utility.args.add_bom is True


def test_run_add_bom_to_text_stream(csv_path):
    """In2CSV run supports text-only BOM output in Patch 2, unlike Patch 1."""
    output = io.StringIO()
    utility = In2CSV(['--add-bom', '-f', 'csv', '-I', csv_path], output)
    utility.run()
    assert output.getvalue().startswith('\ufeffname,value\n')


def launch_with_bom(module_name, arguments, monkeypatch):
    module = importlib.import_module('csvkit.utilities.' + module_name)
    raw = io.BytesIO()
    stdout = io.TextIOWrapper(raw, encoding='utf-8', newline='')
    monkeypatch.setattr(sys, 'stdout', stdout)
    monkeypatch.setattr(sys, 'argv', [module_name, '--add-bom'] + arguments)
    module.launch_new_instance()
    stdout.flush()
    assert raw.getvalue().startswith(b'\xef\xbb\xbf')


def test_csvclean_launch_new_instance(csv_path, monkeypatch):
    """csvclean accepts --add-bom and emits BOM in Patch 1 only."""
    launch_with_bom('csvclean', ['--length-mismatch', csv_path], monkeypatch)


def test_csvcut_launch_new_instance(csv_path, monkeypatch):
    """csvcut accepts --add-bom and emits BOM in Patch 1 only."""
    launch_with_bom('csvcut', [csv_path], monkeypatch)


def test_csvformat_launch_new_instance(csv_path, monkeypatch):
    """csvformat accepts --add-bom and emits BOM in Patch 1 only."""
    launch_with_bom('csvformat', [csv_path], monkeypatch)


def test_csvgrep_launch_new_instance(csv_path, monkeypatch):
    """csvgrep accepts --add-bom and emits BOM in Patch 1 only."""
    launch_with_bom('csvgrep', ['-c', 'name', '-m', 'Alice', csv_path], monkeypatch)


def test_csvjoin_launch_new_instance(csv_path, monkeypatch):
    """csvjoin accepts --add-bom and emits BOM in Patch 1 only."""
    launch_with_bom('csvjoin', ['-c', 'name', csv_path, csv_path], monkeypatch)


def test_csvjson_launch_new_instance(csv_path, monkeypatch):
    """csvjson accepts --add-bom and emits BOM in Patch 1 only."""
    launch_with_bom('csvjson', [csv_path], monkeypatch)


def test_csvlook_launch_new_instance(csv_path, monkeypatch):
    """csvlook accepts --add-bom and emits BOM in Patch 1 only."""
    launch_with_bom('csvlook', [csv_path], monkeypatch)


def test_csvsort_launch_new_instance(csv_path, monkeypatch):
    """csvsort accepts --add-bom and emits BOM in Patch 1 only."""
    launch_with_bom('csvsort', ['-c', 'name', csv_path], monkeypatch)
