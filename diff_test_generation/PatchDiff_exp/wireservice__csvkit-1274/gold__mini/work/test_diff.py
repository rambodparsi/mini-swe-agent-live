"""Constructor regressions distinguishing a common flag from an in2csv-only flag.

These assertions specify Patch 1's behavior. Patch 2 registers --add-bom only
in In2CSV.add_arguments, so other utilities lack the default attribute and
help entry, and reject the explicit option during CSVKitUtility.__init__.
No conversion or input-file access is required to observe the difference.
"""
import io
import signal
import sys

import pytest

from csvkit.utilities.csvcut import CSVCut
from csvkit.utilities.csvjson import CSVJSON


@pytest.fixture(autouse=True)
def isolate_constructor_globals(monkeypatch):
    # Initialization replaces excepthook and changes SIGPIPE handling.
    monkeypatch.setattr(sys, 'excepthook', sys.excepthook)
    monkeypatch.setattr(signal, 'signal', lambda *args: None)


@pytest.mark.parametrize('utility_class', [CSVCut, CSVJSON])
def test_constructor_populates_common_bom_default(utility_class):
    output = io.StringIO()
    utility = utility_class([], output_file=output, error_file=io.StringIO())
    assert hasattr(utility.args, 'add_bom')
    assert utility.args.add_bom is False
    assert utility.output_file is output
    assert output.getvalue() == ''


@pytest.mark.parametrize('utility_class', [CSVCut, CSVJSON])
def test_constructor_accepts_explicit_common_bom_option(utility_class):
    output = io.StringIO()
    utility = utility_class(
        ['--add-bom', 'not-opened.csv'],
        output_file=output,
        error_file=io.StringIO(),
    )
    assert utility.args.add_bom is True
    assert utility.args.input_path == 'not-opened.csv'
    # BOM emission belongs to execution, not construction.
    assert output.getvalue() == ''


@pytest.mark.parametrize('utility_class', [CSVCut, CSVJSON])
def test_constructor_exposes_common_bom_in_help(utility_class):
    utility = utility_class([], output_file=io.StringIO(), error_file=io.StringIO())
    assert '--add-bom' in utility.argparser.format_help()
