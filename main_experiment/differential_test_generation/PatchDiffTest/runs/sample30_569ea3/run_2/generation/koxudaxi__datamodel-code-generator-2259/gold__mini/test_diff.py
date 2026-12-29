import json

import pytest

from datamodel_code_generator import InputFileType, generate
from datamodel_code_generator.__main__ import main
from datamodel_code_generator.parser.jsonschema import JsonSchemaParser


def schema_for(case):
    kind, values, default = {
        'empty': ('string', ['', 'alpha'], ''),
        'quotes': ('string', ['"alpha"', 'alpha'], 'alpha'),
        'number': ('integer', [1, 2], 1),
    }[case]
    return json.dumps({
        'title': 'Container',
        'type': 'object',
        'definitions': {'Choice': {'type': kind, 'enum': values}},
        'properties': {'choice': {'$ref': '#/definitions/Choice', 'default': default}},
    })


@pytest.mark.parametrize(('case', 'member'), [
    ('empty', 'field_'),
    ('quotes', 'alpha'),
    ('number', 'integer_1'),
])
def test_parse_enum_defaults(case, member):
    """Check falsy handling, quote matching, or numeric default resolution through parse."""
    output = JsonSchemaParser(schema_for(case), set_default_enum_member=True).parse()
    assert output.strip().splitlines()[-1] == f'    choice: Optional[Choice] = Choice.{member}'


@pytest.mark.parametrize(('case', 'member'), [
    ('empty', 'field_'),
    ('quotes', 'alpha'),
    ('number', 'integer_1'),
])
def test_generate_enum_defaults(case, member, tmp_path):
    """Check falsy handling, quote matching, or numeric default resolution through generate."""
    output = tmp_path / 'models.py'
    generate(schema_for(case), input_file_type=InputFileType.JsonSchema,
             output=output, set_default_enum_member=True, disable_timestamp=True)
    assert output.read_text().strip().splitlines()[-1] == f'    choice: Optional[Choice] = Choice.{member}'


@pytest.mark.parametrize(('case', 'member'), [
    ('empty', 'field_'),
    ('quotes', 'alpha'),
    ('number', 'integer_1'),
])
def test_main_enum_defaults(case, member, tmp_path):
    """Check falsy handling, quote matching, or numeric default resolution through main."""
    source = tmp_path / 'schema.json'
    source.write_text(schema_for(case))
    output = tmp_path / 'models.py'
    result = main(['--input', str(source), '--input-file-type', 'jsonschema',
                   '--output', str(output), '--set-default-enum-member',
                   '--disable-timestamp'])
    assert result == 0
    assert output.read_text().strip().splitlines()[-1] == f'    choice: Optional[Choice] = Choice.{member}'
