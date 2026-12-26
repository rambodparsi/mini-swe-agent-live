import json

from datamodel_code_generator import InputFileType, generate
from datamodel_code_generator.__main__ import Exit, main
from datamodel_code_generator.parser.jsonschema import JsonSchemaParser


def schema(kind, values, default):
    return json.dumps({
        'title': 'Settings', 'type': 'object',
        'properties': {'choice': {'type': kind, 'enum': values, 'default': default}},
    })


def test_parse_zero_integer_enum_default():
    """Check whether parse converts an integer zero default into an enum member."""
    parser = JsonSchemaParser(schema('integer', [0, 1], 0), set_default_enum_member=True)
    result = parser.parse()
    assert 'choice: Optional[Choice] = Choice.integer_0' in result


def test_generate_empty_string_enum_default(tmp_path):
    """Check whether generate converts an empty string default into an enum member."""
    output = tmp_path / 'generated.py'
    generate(schema('string', ['', 'ready'], ''), input_file_type=InputFileType.JsonSchema,
             output=output, set_default_enum_member=True, disable_timestamp=True)
    assert 'choice: Optional[Choice] = Choice.field_' in output.read_text()


def test_main_false_boolean_enum_default(tmp_path):
    """Check whether main converts a false boolean default into an enum member."""
    source = tmp_path / 'schema.json'
    source.write_text(schema('boolean', [False, True], False))
    output = tmp_path / 'generated.py'
    result = main(['--input', str(source), '--output', str(output),
                  '--input-file-type', 'jsonschema', '--set-default-enum-member',
                  '--disable-timestamp'])
    assert result == Exit.OK
    assert 'choice: Optional[Choice] = Choice.boolean_False' in output.read_text()
