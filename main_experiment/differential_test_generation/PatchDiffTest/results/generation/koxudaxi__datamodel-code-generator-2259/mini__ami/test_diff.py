import json

from datamodel_code_generator import InputFileType, generate
from datamodel_code_generator.__main__ import Exit, main
from datamodel_code_generator.parser.jsonschema import JsonSchemaParser


def schema(kind, values, default):
    return {
        'title': 'Record',
        'type': 'object',
        'definitions': {'Choice': {'type': kind, 'enum': values}},
        'properties': {'choice': {'$ref': '#/definitions/Choice', 'default': default}},
    }


def test_parse_zero_enum_default():
    """Parser.parse converts zero enum defaults only with Patch 1."""
    result = JsonSchemaParser(
        json.dumps(schema('integer', [0, 1], 0)),
        set_default_enum_member=True,
    ).parse()
    assert [line.strip() for line in result.splitlines() if 'choice:' in line] == ['choice: Optional[Choice] = Choice.integer_0']


def test_generate_empty_string_enum_default(tmp_path):
    """generate converts empty-string enum defaults only with Patch 1."""
    output = tmp_path / 'model.py'
    generate(
        json.dumps(schema('string', ['', 'active'], '')),
        input_file_type=InputFileType.JsonSchema,
        output=output,
        set_default_enum_member=True,
        disable_timestamp=True,
    )
    assert [line.strip() for line in output.read_text().splitlines() if 'choice:' in line] == ['choice: Optional[Choice] = Choice.field_']


def test_main_false_enum_default(tmp_path):
    """main converts false enum defaults only with Patch 1."""
    source = tmp_path / 'schema.json'
    output = tmp_path / 'model.py'
    source.write_text(json.dumps(schema('boolean', [False, True], False)))
    status = main([
        '--input', str(source), '--output', str(output),
        '--input-file-type', 'jsonschema', '--set-default-enum-member',
        '--disable-timestamp',
    ])
    assert status == Exit.OK
    assert [line.strip() for line in output.read_text().splitlines() if 'choice:' in line] == ['choice: Optional[Choice] = Choice.boolean_False']
