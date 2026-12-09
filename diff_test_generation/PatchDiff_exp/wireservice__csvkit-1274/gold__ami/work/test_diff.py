"""Constructor regressions distinguishing common from In2CSV-only BOM support.

These tests expect Patch 2. Patch 1 registers --add-bom only in
In2CSV.add_arguments, so other constructors reject it and omit its default.
No run() call is needed: CSVKitUtility.__init__ builds and parses the CLI.
"""
import io
import sys
from unittest.mock import patch

import pytest

from csvkit.utilities.csvcut import CSVCut
from csvkit.utilities.csvjson import CSVJSON


@pytest.fixture(autouse=True)
def preserve_process_hooks():
    # Construction normally changes process-wide exception and SIGPIPE hooks.
    with patch.object(sys, 'excepthook'), patch('signal.signal'):
        yield


@pytest.mark.parametrize('utility_class', [CSVCut, CSVJSON])
def test_constructor_accepts_common_bom_option(utility_class):
    output = io.StringIO()
    utility = utility_class(['--add-bom'], output_file=output)
    assert utility.args.add_bom is True
    assert utility.output_file is output
    assert output.getvalue() == ''


@pytest.mark.parametrize('utility_class', [CSVCut, CSVJSON])
def test_constructor_sets_common_bom_default(utility_class):
    utility = utility_class([], output_file=io.StringIO())
    assert vars(utility.args).get('add_bom', 'missing') is False


@pytest.mark.parametrize('utility_class', [CSVCut, CSVJSON])
def test_bom_option_can_follow_input_filename(utility_class):
    # A nonexistent filename is safe: initialization must not open the input.
    output = io.StringIO()
    utility = utility_class(
        ['not-opened-during-init.csv', '--add-bom', '--linenumbers'],
        output_file=output,
    )
    assert utility.args.add_bom is True
    assert utility.args.input_path == 'not-opened-during-init.csv'
    assert utility.writer_kwargs['line_numbers'] is True
    assert output.getvalue() == ''
