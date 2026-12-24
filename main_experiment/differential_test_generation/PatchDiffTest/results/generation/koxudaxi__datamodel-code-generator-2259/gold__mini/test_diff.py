import json

from datamodel_code_generator import InputFileType, generate
from datamodel_code_generator.__main__ import main
from datamodel_code_generator.parser.jsonschema import JsonSchemaParser


def schema(kind, values, default):
    return json.dumps({
        'title': 'Model', 'type': 'object',
        'definitions': {'Choice': {'type': kind, 'enum': values}},
        'properties': {'value': {'$ref': '#/definitions/Choice', 'default': default}},
    })


def test_parse_quoted_default():
    """Check that quote stripping does not select a different string member."""
    parser = JsonSchemaParser(schema('string', ['plain', "'plain'"], "'plain'"), set_default_enum_member=True)
    result = parser.parse()
    assert '    value: Optional[Choice] = "\'plain\'"' in result


def test_generate_numeric_default(tmp_path):
    """Check that native numeric enum defaults generate without a strip error."""
    output = tmp_path / 'model.py'
    generate(schema('integer', [1, 2], 2), input_file_type=InputFileType.JsonSchema,
             output=output, set_default_enum_member=True)
    assert '    value: Optional[Choice] = Choice.integer_2' in output.read_text()


def test_main_empty_default(tmp_path):
    """Check that an empty-string default is converted to an enum member."""
    source = tmp_path / 'schema.json'
    source.write_text(schema('string', ['', 'other'], ''))
    output = tmp_path / 'model.py'
    code = main(['--input', str(source), '--output', str(output),
                 '--input-file-type', 'jsonschema', '--set-default-enum-member'])
    assert code == 0
    assert '    value: Optional[Choice] = Choice.field_' in output.read_text()
