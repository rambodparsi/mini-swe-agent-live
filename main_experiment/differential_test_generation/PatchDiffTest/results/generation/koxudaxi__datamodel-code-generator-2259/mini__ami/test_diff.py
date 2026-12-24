import json

from datamodel_code_generator import InputFileType, generate
from datamodel_code_generator.__main__ import Exit, main
from datamodel_code_generator.parser.jsonschema import JsonSchemaParser


def schema(kind, values, default):
    return json.dumps({
        'title': 'Example',
        'type': 'object',
        'properties': {'choice': {'type': kind, 'enum': values, 'default': default}},
    })


def test_parse_zero_enum_default():
    """Check whether a zero default is emitted as an enum member."""
    result = JsonSchemaParser(
        schema('integer', [0, 1], 0), set_default_enum_member=True
    ).parse()
    assert [line.strip() for line in result.splitlines() if 'choice:' in line] == [
        'choice: Optional[Choice] = Choice.integer_0'
    ]


def test_generate_empty_string_enum_default(tmp_path):
    """Check whether an empty-string default is emitted as an enum member."""
    output = tmp_path / 'model.py'
    generate(
        schema('string', ['', 'other'], ''),
        input_file_type=InputFileType.JsonSchema,
        output=output,
        set_default_enum_member=True,
        disable_timestamp=True,
    )
    assert [
        line.strip() for line in output.read_text().splitlines() if 'choice:' in line
    ] == ['choice: Optional[Choice] = Choice.field_']


def test_main_false_enum_default(tmp_path):
    """Check whether a false default is emitted as an enum member by the CLI."""
    source = tmp_path / 'schema.json'
    source.write_text(schema('boolean', [False, True], False))
    output = tmp_path / 'model.py'
    result = main([
        '--input', str(source), '--output', str(output),
        '--input-file-type', 'jsonschema', '--set-default-enum-member',
        '--disable-timestamp',
    ])
    assert result == Exit.OK
    assert [
        line.strip() for line in output.read_text().splitlines() if 'choice:' in line
    ] == ['choice: Optional[Choice] = Choice.boolean_False']
