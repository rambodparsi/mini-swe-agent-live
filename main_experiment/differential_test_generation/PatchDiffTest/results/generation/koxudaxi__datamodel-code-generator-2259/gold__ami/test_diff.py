import json

from datamodel_code_generator.__main__ import main


def test_main_numeric_enum_default(tmp_path):
    """Check whether integer enum defaults can be resolved without a string-method error."""
    schema = {
        "title": "Record", "type": "object",
        "definitions": {"Level": {"type": "integer", "enum": [1, 2]}},
        "properties": {"level": {"$ref": "#/definitions/Level", "default": 2}},
    }
    source = tmp_path / "schema.json"
    output = tmp_path / "model.py"
    source.write_text(json.dumps(schema))
    result = main(["--input", str(source), "--input-file-type", "jsonschema",
                   "--output", str(output), "--set-default-enum-member",
                   "--disable-timestamp"])
    assert result == 0
    assert "    level: Optional[Level] = Level.integer_2" in output.read_text().splitlines()


def test_main_quoted_string_enum_default(tmp_path):
    """Check whether boundary quotes cause a distinct enum member to be selected."""
    schema = {
        "title": "Record", "type": "object",
        "definitions": {"Choice": {"type": "string", "enum": ["plain", '"plain"']}},
        "properties": {"choice": {"$ref": "#/definitions/Choice", "default": '"plain"'}},
    }
    source = tmp_path / "schema.json"
    output = tmp_path / "model.py"
    source.write_text(json.dumps(schema))
    result = main(["--input", str(source), "--input-file-type", "jsonschema",
                   "--output", str(output), "--set-default-enum-member",
                   "--disable-timestamp"])
    assert result == 0
    assert "    choice: Optional[Choice] = Choice.field_plain_" in output.read_text().splitlines()
