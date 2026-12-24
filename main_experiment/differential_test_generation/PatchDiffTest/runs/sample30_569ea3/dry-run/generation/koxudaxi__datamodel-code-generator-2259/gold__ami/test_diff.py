import json

from datamodel_code_generator.__main__ import main


def test_main_numeric_enum_default(tmp_path):
    """Check numeric enum matching instead of failure on a numeric default."""
    schema = {
        "title": "Example",
        "type": "object",
        "properties": {"value": {"$ref": "#/definitions/Choice", "default": 2}},
        "definitions": {"Choice": {"type": "integer", "enum": [1, 2]}},
    }
    input_path = tmp_path / "schema.json"
    output_path = tmp_path / "model.py"
    input_path.write_text(json.dumps(schema))
    result = main(["--input", str(input_path), "--input-file-type", "jsonschema",
                   "--output", str(output_path), "--disable-timestamp",
                   "--set-default-enum-member"])
    assert result == 0
    assert "    value: Optional[Choice] = Choice.integer_2" in output_path.read_text().splitlines()


def test_main_quoted_enum_default(tmp_path):
    """Check exact string matching instead of matching an earlier quoted value."""
    schema = {
        "title": "Example",
        "type": "object",
        "properties": {"value": {"$ref": "#/definitions/Choice", "default": "red"}},
        "definitions": {"Choice": {"type": "string", "enum": ['"red"', "red"]}},
    }
    input_path = tmp_path / "schema.json"
    output_path = tmp_path / "model.py"
    input_path.write_text(json.dumps(schema))
    result = main(["--input", str(input_path), "--input-file-type", "jsonschema",
                   "--output", str(output_path), "--disable-timestamp",
                   "--set-default-enum-member"])
    assert result == 0
    assert "    value: Optional[Choice] = Choice.red" in output_path.read_text().splitlines()
