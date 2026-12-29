import json

from datamodel_code_generator import InputFileType, generate
from datamodel_code_generator.__main__ import main
from datamodel_code_generator.parser.jsonschema import JsonSchemaParser


def schema(kind, values, default):
    return json.dumps({
        'title': 'Example', 'type': 'object',
        'properties': {'choice': {'type': kind, 'enum': values, 'default': default}},
    })


def test_parse_zero():
    """Check conversion of a falsy integer enum default."""
    result = JsonSchemaParser(
        schema('integer', [0, 1], 0), set_default_enum_member=True
    ).parse()
    assert result.rstrip().endswith('= Choice.integer_0')


def test_parse_quoted():
    """Check selection when a string value equals another member's representation."""
    result = JsonSchemaParser(
        schema('string', ['x', "'x'"], "'x'"), set_default_enum_member=True
    ).parse()
    assert result.rstrip().endswith("= Choice.x")


def test_generate_empty(tmp_path):
    """Check conversion of an empty string enum default."""
    output = tmp_path / 'models.py'
    generate(schema('string', ['', 'x'], ''), input_file_type=InputFileType.JsonSchema,
             output=output, set_default_enum_member=True, disable_timestamp=True)
    assert output.read_text().rstrip().endswith('= Choice.field_')


def test_generate_quoted(tmp_path):
    """Check generated selection for representation-colliding string values."""
    output = tmp_path / 'models.py'
    generate(schema('string', ['x', "'x'"], "'x'"), input_file_type=InputFileType.JsonSchema,
             output=output, set_default_enum_member=True, disable_timestamp=True)
    assert output.read_text().rstrip().endswith('= Choice.x')


def test_main_false(tmp_path):
    """Check CLI conversion of a false boolean enum default."""
    source = tmp_path / 'schema.json'
    output = tmp_path / 'models.py'
    source.write_text(schema('boolean', [False, True], False))
    main(['--input', str(source), '--output', str(output), '--input-file-type',
                'jsonschema', '--set-default-enum-member', '--disable-timestamp'])
    assert output.read_text().rstrip().endswith('= Choice.boolean_False')


def test_main_quoted(tmp_path):
    """Check CLI selection for representation-colliding string values."""
    source = tmp_path / 'schema.json'
    output = tmp_path / 'models.py'
    source.write_text(schema('string', ['x', "'x'"], "'x'"))
    main(['--input', str(source), '--output', str(output), '--input-file-type',
                'jsonschema', '--set-default-enum-member', '--disable-timestamp'])
    assert output.read_text().rstrip().endswith('= Choice.x')
