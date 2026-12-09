"""Constructor-level regression tests for the scope of --add-bom.

Patch 2 registers the option in CSVKitUtility's common parser. Patch 1
registers it only in In2CSV, so these other utilities do not expose it.
No conversion is run: all observations come from CSVKitUtility.__init__.
"""
import io
import signal
import sys

import pytest

from csvkit.utilities.csvcut import CSVCut
from csvkit.utilities.csvjson import CSVJSON


@pytest.fixture(autouse=True)
def isolate_constructor_side_effects(monkeypatch):
    # __init__ installs process-wide handlers; keep those changes local.
    monkeypatch.setattr(sys, 'excepthook', sys.excepthook)
    monkeypatch.setattr(signal, 'signal', lambda *args: None)


@pytest.mark.parametrize('utility_class', [CSVJSON, CSVCut])
def test_constructor_has_common_bom_default(utility_class):
    utility = utility_class([], output_file=io.StringIO(), error_file=io.StringIO())
    assert hasattr(utility.args, 'add_bom')
    assert utility.args.add_bom is False


@pytest.mark.parametrize('utility_class', [CSVJSON, CSVCut])
def test_constructor_accepts_common_bom_flag(utility_class):
    output = io.StringIO()
    utility = utility_class(
        ['--add-bom', 'input.csv'], output_file=output, error_file=io.StringIO()
    )
    assert utility.args.add_bom is True
    assert utility.args.input_path == 'input.csv'
    # Parsing alone must not write a BOM (or open the nonexistent input).
    assert output.getvalue() == ''
    assert utility.output_file is output


@pytest.mark.parametrize('utility_class', [CSVJSON, CSVCut])
def test_constructor_documents_common_bom_option(utility_class):
    utility = utility_class([], output_file=io.StringIO(), error_file=io.StringIO())
    assert '--add-bom' in utility.argparser.format_help()
