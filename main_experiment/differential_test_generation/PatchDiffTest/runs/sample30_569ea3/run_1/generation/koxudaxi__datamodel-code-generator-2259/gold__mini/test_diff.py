import json

from datamodel_code_generator import InputFileType, generate
from datamodel_code_generator.__main__ import main
from datamodel_code_generator.parser.jsonschema import JsonSchemaParser


def schema(values, default):
    return json.dumps({
        'title': 'Example', 'type': 'object',
        'properties': {'choice': {'title': 'Choice', 'type': 'integer' if isinstance(default, int) else 'string', 'enum': values, 'default': default}},
    })


def test_parse_numeric_enum_default():
    """Distinguish numeric enum matching from string-only stripping."""
    result = JsonSchemaParser(schema([1, 2], 1), set_default_enum_member=True).parse()
    assert 'Field(Choice.integer_1,' in result


def test_generate_empty_string_enum_default(tmp_path):
    """Distinguish processing an empty-string default from skipping it."""
    output = tmp_path / 'models.py'
    generate(schema(['', 'other'], ''), input_file_type=InputFileType.JsonSchema,
             output=output, set_default_enum_member=True, disable_timestamp=True)
    assert 'Field(Choice.field_,' in output.read_text()


def test_main_quote_distinct_enum_default(tmp_path):
    """Distinguish exact string matching from boundary-quote stripping."""
    source = tmp_path / 'schema.json'
    source.write_text(schema(['"alpha"', 'alpha'], 'alpha'))
    output = tmp_path / 'models.py'
    main(['--input', str(source), '--output', str(output),
                   '--input-file-type', 'jsonschema', '--set-default-enum-member',
                   '--disable-timestamp'])
    assert 'Field(Choice.alpha,' in output.read_text()
