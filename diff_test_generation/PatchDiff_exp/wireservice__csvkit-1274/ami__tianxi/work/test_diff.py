"""Constructor-only checks: common BOM option exists only under Patch 2.

Patch 1 registers the option in In2CSV.add_arguments, not in the common
parser used by CSVJSON. Patch 2 therefore changes both accepted arguments
and the default parsed namespace for CSVJSON's inherited constructor.
"""
import io
import signal
import sys
from unittest.mock import patch

import pytest

from csvkit.utilities.csvjson import CSVJSON


@pytest.fixture(autouse=True)
def preserve_process_state():
    # Initialization installs a process-wide exception hook and SIGPIPE handler.
    with patch.object(sys, 'excepthook', sys.excepthook), patch.object(signal, 'signal'):
        yield


def test_common_bom_default_is_false():
    output = io.StringIO()
    errors = io.StringIO()
    utility = CSVJSON([], output_file=output, error_file=errors)

    assert getattr(utility.args, 'add_bom', None) is False
    assert output.getvalue() == ''
    assert errors.getvalue() == ''


@pytest.mark.parametrize('args', [
    ['--add-bom'],
    ['--add-bom', 'input.csv'],
    ['input.csv', '--add-bom'],
    ['--indent', '2', '--add-bom', 'input.csv'],
])
def test_common_bom_option_accepted_during_initialization(args):
    output = io.StringIO()
    errors = io.StringIO()
    utility = CSVJSON(args, output_file=output, error_file=errors)

    assert utility.args.add_bom is True
    assert utility.args.input_path == ('input.csv' if 'input.csv' in args else None)
    assert utility.output_file is output
    assert utility.error_file is errors
    # File opening and BOM emission belong to run(), not __init__().
    assert output.getvalue() == ''
    assert errors.getvalue() == ''
