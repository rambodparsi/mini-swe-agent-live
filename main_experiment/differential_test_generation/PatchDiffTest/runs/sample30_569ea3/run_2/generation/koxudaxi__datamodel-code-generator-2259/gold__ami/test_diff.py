import json

from datamodel_code_generator.__main__ import main


def test_main_integer_enum_default(tmp_path):
    """Check whether numeric enum defaults survive enum-member conversion."""
    schema = {
        "title": "Model",
        "type": "object",
        "properties": {
            "choice": {"type": "integer", "enum": [1, 2], "default": 2}
        },
    }
    source = tmp_path / "schema.json"
    output = tmp_path / "model.py"
    source.write_text(json.dumps(schema))
    result = main([
        "--input", str(source), "--input-file-type", "jsonschema",
        "--output", str(output), "--set-default-enum-member",
        "--disable-timestamp",
    ])
    assert result == 0
    assert "choice: Optional[Choice] = Choice.integer_2" in output.read_text()


def test_main_distinct_quoted_enum_defaults(tmp_path):
    """Check whether quote stripping selects an earlier, distinct string member."""
    schema = {
        "title": "Model",
        "type": "object",
        "properties": {
            "choice": {
                "type": "string",
                "enum": ['"ready"', "ready"],
                "x-enum-varnames": ["QUOTED", "PLAIN"],
                "default": "ready",
            }
        },
    }
    source = tmp_path / "schema.json"
    output = tmp_path / "model.py"
    source.write_text(json.dumps(schema))
    result = main([
        "--input", str(source), "--input-file-type", "jsonschema",
        "--output", str(output), "--set-default-enum-member",
        "--disable-timestamp",
    ])
    assert result == 0
    assert "choice: Optional[Choice] = Choice.PLAIN" in output.read_text()
