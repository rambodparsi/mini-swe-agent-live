import io
import sys

import pytest

from csvkit.utilities.in2csv import In2CSV
from csvkit.utilities.csvclean import launch_new_instance as csvclean_launch
from csvkit.utilities.csvcut import launch_new_instance as csvcut_launch


def test_run_in2csv_bom_with_text_output(tmp_path):
    """Patch 1 supports BOM output to StringIO; Patch 2 requires a buffer."""
    source = tmp_path / 'input.csv'
    source.write_text('name,value\nAlice,7\n', encoding='utf-8')
    output = io.StringIO()
    utility = In2CSV(['--add-bom', '--no-inference', str(source)], output)
    utility.run()
    assert output.getvalue() == '\ufeffname,value\nAlice,7\n'


def test_init_in2csv_help_bom_description(capsys):
    """The In2CSV constructor advertises different BOM descriptions in help."""
    with pytest.raises(SystemExit) as exc:
        In2CSV(['--help'], io.StringIO())
    assert exc.value.code == 0
    help_text = ' '.join(capsys.readouterr().out.split())
    assert 'Add a UTF-8 byte order mark (BOM) to the output' in help_text


def test_csvclean_launch_new_instance_bom(tmp_path, monkeypatch, capsysbinary):
    """Only Patch 2 accepts --add-bom at the csvclean command entry point."""
    source = tmp_path / 'input.csv'
    source.write_text('name,value\nAlice,7\n', encoding='utf-8')
    monkeypatch.setattr(sys, 'argv', [
        'csvclean', '--add-bom', '--length-mismatch', str(source),
    ])
    csvclean_launch()
    assert capsysbinary.readouterr().out == b'\xef\xbb\xbfname,value\nAlice,7\n'


def test_csvcut_launch_new_instance_bom_selection(tmp_path, monkeypatch, capsysbinary):
    """Only Patch 2 accepts --add-bom when csvcut selects a named column."""
    source = tmp_path / 'input.csv'
    source.write_text('name,value\nAlice,7\n', encoding='utf-8')
    monkeypatch.setattr(sys, 'argv', [
        'csvcut', '--add-bom', '-c', 'name', str(source),
    ])
    csvcut_launch()
    assert capsysbinary.readouterr().out == b'\xef\xbb\xbfname\nAlice\n'
