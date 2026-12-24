import json

from datamodel_code_generator import InputFileType, generate
from datamodel_code_generator.__main__ import Exit, main
from datamodel_code_generator.parser.jsonschema import JsonSchemaParser


def schema(kind, values, names, default):
    return json.dumps({
        'title': 'Example',
        'type': 'object',
        'properties': {'choice': {
            'type': kind, 'enum': values,
            'x-enum-varnames': names, 'default': default,
        }},
    })


def test_parse_nonzero_integer_default():
    """Check native numeric enum matching versus string-only stripping."""
    parser = JsonSchemaParser(
        schema('integer', [1, 2], ['One', 'Two'], 1),
        set_default_enum_member=True,
    )
    assert '    choice: Optional[Choice] = Choice.One' in parser.parse().splitlines()


def test_generate_zero_default(tmp_path):
    """Check whether a zero default is converted to an enum member."""
    output = tmp_path / 'model.py'
    generate(
        schema('integer', [0, 1], ['Zero', 'One'], 0),
        input_file_type=InputFileType.JsonSchema,
        output=output,
        set_default_enum_member=True,
        disable_timestamp=True,
    )
    assert '    choice: Optional[Choice] = Choice.Zero' in output.read_text().splitlines()


def test_main_quote_distinct_default(tmp_path):
    """Check exact string matching versus conflating surrounding quotes."""
    source = tmp_path / 'schema.json'
    source.write_text(schema('string', ['"ready"', 'ready'], ['Quoted', 'Plain'], 'ready'))
    output = tmp_path / 'model.py'
    result = main([
        '--input', str(source), '--output', str(output),
        '--input-file-type', 'jsonschema', '--set-default-enum-member',
        '--disable-timestamp',
    ])
    assert result == Exit.OK
    assert '    choice: Optional[Choice] = Choice.Plain' in output.read_text().splitlines()
